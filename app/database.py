import os
import sqlite3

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
        conn.execute(
            "INSERT INTO sections_fts (rowid, number, heading, text) VALUES (?, ?, ?, ?)",
            (cursor.lastrowid, section["number"], section["heading"], section["text"]),
        )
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
    for number in ["43A", "66A", "99Z"]:
        section = find_section(conn, 1, number)
        if section:
            print(number, "|", section["heading"], "|", section["status"])
        else:
            print(number, "| NOT FOUND")
    conn.close()