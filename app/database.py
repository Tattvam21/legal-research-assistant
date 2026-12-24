import os
import sqlite3

from app.chunker import split_chunks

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

CREATE VIRTUAL TABLE IF NOT EXISTS sections_fts USING fts5(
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


def save_chunks(conn, section_id, text):
    for chunk in split_chunks(text):
        conn.execute(
            "INSERT INTO chunks (section_id, place, text) VALUES (?, ?, ?)",
            (section_id, chunk["place"], chunk["text"]),
        )


def save_law(conn, title, short_name, unit, source_url, sections):
    cursor = conn.execute(
        "INSERT INTO documents (title, short_name, unit, source_url) VALUES (?, ?, ?, ?)",
        (title, short_name, unit, source_url),
    )
    document_id = cursor.lastrowid
    for section in sections:
        cursor = conn.execute(
            "INSERT INTO sections (document_id, number, heading, text, status) VALUES (?, ?, ?, ?, ?)",
            (document_id, section["number"], section["heading"], section["text"], section["status"]),
        )
        section_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO sections_fts (rowid, number, heading, text) VALUES (?, ?, ?, ?)",
            (section_id, section["number"], section["heading"], section["text"]),
        )
        save_chunks(conn, section_id, section["text"])
    conn.commit()


def find_section(conn, document_id, number):
    cursor = conn.execute(
        """
        SELECT documents.short_name, documents.unit, sections.number,
               sections.heading, sections.text, sections.status
        FROM sections
        JOIN documents ON documents.id = sections.document_id
        WHERE sections.document_id = ? AND sections.number = ?
        """,
        (document_id, number),
    )
    return cursor.fetchone()


if __name__ == "__main__":
    conn = connect()
    for table in ["documents", "sections", "chunks", "threads", "answers"]:
        total = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(table, "|", total)
    rows = conn.execute(
        """
        SELECT documents.short_name, documents.unit, sections.number,
               chunks.place, chunks.text
        FROM chunks
        JOIN sections ON sections.id = chunks.section_id
        JOIN documents ON documents.id = sections.document_id
        WHERE chunks.text LIKE '%three hours%'
        """
    )
    for row in rows:
        print(row["short_name"], row["unit"], row["number"] + row["place"])
    conn.close()