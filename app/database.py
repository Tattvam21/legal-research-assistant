import os
import sqlite3
from array import array

from app.chunker import split_chunks
from app.llm import embed

DB_PATH = "data/library.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL UNIQUE,
    short_name TEXT NOT NULL UNIQUE,
    unit TEXT NOT NULL,
    source_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sections (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    number TEXT NOT NULL,
    name TEXT NOT NULL,
    heading TEXT NOT NULL,
    text TEXT NOT NULL,
    status TEXT NOT NULL,
    UNIQUE (document_id, number)
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY,
    section_id INTEGER NOT NULL REFERENCES sections(id),
    place TEXT NOT NULL,
    text TEXT NOT NULL,
    embedding BLOB NOT NULL,
    UNIQUE (section_id, place)
);

CREATE TABLE IF NOT EXISTS threads (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY,
    thread_id INTEGER NOT NULL REFERENCES threads(id),
    question TEXT NOT NULL,
    text TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS answer_places (
    id INTEGER PRIMARY KEY,
    answer_id INTEGER NOT NULL REFERENCES answers(id),
    short_name TEXT NOT NULL,
    number TEXT NOT NULL,
    name TEXT NOT NULL,
    place TEXT NOT NULL,
    heading TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pins (
    id INTEGER PRIMARY KEY,
    thread_id INTEGER NOT NULL REFERENCES threads(id),
    short_name TEXT NOT NULL,
    number TEXT NOT NULL,
    name TEXT NOT NULL,
    place TEXT NOT NULL,
    heading TEXT NOT NULL,
    UNIQUE (thread_id, short_name, number, place)
);

CREATE TABLE IF NOT EXISTS evaluation_runs (
    id INTEGER PRIMARY KEY,
    model TEXT NOT NULL,
    total INTEGER NOT NULL,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS evaluation_results (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES evaluation_runs(id),
    question TEXT NOT NULL,
    expected TEXT NOT NULL,
    fact TEXT NOT NULL,
    text TEXT,
    seconds REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS account (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    username TEXT NOT NULL,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS usage_log (
    id INTEGER PRIMARY KEY,
    model TEXT NOT NULL,
    result TEXT NOT NULL,
    seconds REAL NOT NULL,
    asked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    number, heading, text, tokenize = 'porter'
);
"""


def connect():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def make_name(unit, number):
    if "Schedule" in number:
        return number
    return f"{unit} {number}"


def save_chunks(conn, section_id, section):
    if "Schedule" in section["number"]:
        chunks = [{"place": "", "text": section["text"]}]
    else:
        chunks = split_chunks(section["text"])
    vectors = embed([f"{section['heading']}\n{chunk['text']}" for chunk in chunks])
    for chunk, vector in zip(chunks, vectors):
        cursor = conn.execute(
            "INSERT INTO chunks (section_id, place, text, embedding) VALUES (?, ?, ?, ?)",
            (section_id, chunk["place"], chunk["text"], array("f", vector).tobytes()),
        )
        conn.execute(
            "INSERT INTO chunks_fts (rowid, number, heading, text) VALUES (?, ?, ?, ?)",
            (cursor.lastrowid, section["number"], section["heading"], chunk["text"]),
        )


def save_document(conn, title, short_name, unit, source_url):
    conn.execute(
        """
        INSERT INTO documents (title, short_name, unit, source_url) VALUES (?, ?, ?, ?)
        ON CONFLICT (short_name) DO UPDATE SET
            title = excluded.title, unit = excluded.unit, source_url = excluded.source_url
        """,
        (title, short_name, unit, source_url),
    )
    cursor = conn.execute("SELECT id FROM documents WHERE short_name = ?", (short_name,))
    return cursor.fetchone()["id"]


def delete_sections(conn, document_id):
    conn.execute(
        """
        DELETE FROM chunks_fts WHERE rowid IN (
            SELECT chunks.id FROM chunks
            JOIN sections ON sections.id = chunks.section_id
            WHERE sections.document_id = ?
        )
        """,
        (document_id,),
    )
    conn.execute(
        "DELETE FROM chunks WHERE section_id IN (SELECT id FROM sections WHERE document_id = ?)",
        (document_id,),
    )
    conn.execute("DELETE FROM sections WHERE document_id = ?", (document_id,))


def save_law(conn, title, short_name, unit, source_url, sections):
    document_id = save_document(conn, title, short_name, unit, source_url)
    delete_sections(conn, document_id)
    for section in sections:
        cursor = conn.execute(
            "INSERT INTO sections (document_id, number, name, heading, text, status) VALUES (?, ?, ?, ?, ?, ?)",
            (
                document_id,
                section["number"],
                make_name(unit, section["number"]),
                section["heading"],
                section["text"],
                section["status"],
            ),
        )
        save_chunks(conn, cursor.lastrowid, section)
    conn.commit()


def remove_law(conn, document_id):
    cursor = conn.execute(
        "SELECT id FROM documents WHERE id = ? AND source_url = ''", (document_id,)
    )
    if cursor.fetchone() is None:
        return False
    delete_sections(conn, document_id)
    conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    conn.commit()
    return True


def find_section(conn, document_id, number):
    cursor = conn.execute(
        """
        SELECT documents.short_name, sections.name, sections.heading,
               sections.text, sections.status
        FROM sections
        JOIN documents ON documents.id = sections.document_id
        WHERE sections.document_id = ? AND sections.number = ?
        """,
        (document_id, number),
    )
    return cursor.fetchone()


def list_laws(conn):
    laws = []
    for document in conn.execute("SELECT id, title, short_name, source_url FROM documents ORDER BY id"):
        cursor = conn.execute(
            "SELECT number, name, heading, status FROM sections WHERE document_id = ? ORDER BY id",
            (document["id"],),
        )
        laws.append({"document": document, "sections": cursor.fetchall()})
    return laws


if __name__ == "__main__":
    conn = connect()
    for table in ["documents", "sections", "chunks", "threads", "answers"]:
        total = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(table, "|", total)
    conn.close()