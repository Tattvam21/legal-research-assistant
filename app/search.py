import re

from app.database import connect


def make_query(question):
    words = re.findall(r"\w+", question.lower())
    return " OR ".join(f'"{word}"' for word in words)


def keyword_search(conn, question, limit=8):
    query = make_query(question)
    if not query:
        return []
    cursor = conn.execute(
        """
        SELECT documents.short_name, documents.unit, sections.document_id,
               sections.number, chunks.place, sections.heading, chunks.text,
               sections.status
        FROM chunks_fts
        JOIN chunks ON chunks.id = chunks_fts.rowid
        JOIN sections ON sections.id = chunks.section_id
        JOIN documents ON documents.id = sections.document_id
        WHERE chunks_fts MATCH ?
        ORDER BY bm25(chunks_fts)
        LIMIT ?
        """,
        (query, limit),
    )
    return cursor.fetchall()


if __name__ == "__main__":
    conn = connect()
    question = input("Your question: ")
    for chunk in keyword_search(conn, question):
        print(
            chunk["short_name"],
            chunk["unit"],
            chunk["number"] + chunk["place"],
            "|",
            chunk["heading"],
            "|",
            chunk["status"],
        )
    conn.close()