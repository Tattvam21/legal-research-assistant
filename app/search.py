import re

from app.database import connect


def make_query(question):
    words = re.findall(r"\w+", question.lower())
    return " OR ".join(f'"{word}"' for word in words)


def keyword_search(conn, question, limit=5):
    query = make_query(question)
    if not query:
        return []
    cursor = conn.execute(
        """
        SELECT documents.short_name, documents.unit, sections.document_id,
               sections.number, sections.heading, sections.text, sections.status
        FROM sections_fts
        JOIN sections ON sections.id = sections_fts.rowid
        JOIN documents ON documents.id = sections.document_id
        WHERE sections_fts MATCH ?
        ORDER BY bm25(sections_fts)
        LIMIT ?
        """,
        (query, limit),
    )
    return cursor.fetchall()


if __name__ == "__main__":
    conn = connect()
    question = input("Your question: ")
    for section in keyword_search(conn, question):
        print(
            section["short_name"],
            section["unit"],
            section["number"],
            "|",
            section["heading"],
            "|",
            section["status"],
        )
    conn.close()