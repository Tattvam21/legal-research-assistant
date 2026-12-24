import re
from array import array
from itertools import zip_longest

from app.database import connect
from app.llm import embed


def make_query(question):
    words = re.findall(r"\w+", question.lower())
    return " OR ".join(f'"{word}"' for word in words)


def keyword_search(conn, question, limit=20):
    query = make_query(question)
    if not query:
        return []
    cursor = conn.execute(
        """
        SELECT rowid FROM chunks_fts
        WHERE chunks_fts MATCH ?
        ORDER BY bm25(chunks_fts)
        LIMIT ?
        """,
        (query, limit),
    )
    return [row["rowid"] for row in cursor]


def meaning_search(conn, question, limit=20):
    question_vector = embed([question])[0]
    scores = []
    for row in conn.execute("SELECT id, embedding FROM chunks"):
        chunk_vector = array("f", row["embedding"])
        score = sum(a * b for a, b in zip(question_vector, chunk_vector))
        scores.append((score, row["id"]))
    scores.sort(reverse=True)
    return [chunk_id for score, chunk_id in scores[:limit]]


def take_turns(first, second, limit):
    joined = []
    for pair in zip_longest(first, second):
        for chunk_id in pair:
            if chunk_id is not None and chunk_id not in joined:
                joined.append(chunk_id)
    return joined[:limit]


def get_chunk(conn, chunk_id):
    cursor = conn.execute(
        """
        SELECT documents.short_name, documents.unit, sections.document_id,
               sections.number, chunks.place, sections.heading, chunks.text,
               sections.status
        FROM chunks
        JOIN sections ON sections.id = chunks.section_id
        JOIN documents ON documents.id = sections.document_id
        WHERE chunks.id = ?
        """,
        (chunk_id,),
    )
    return cursor.fetchone()


def search(conn, question, limit=8):
    by_keyword = keyword_search(conn, question)
    by_meaning = meaning_search(conn, question)
    chunk_ids = take_turns(by_keyword, by_meaning, limit)
    return [get_chunk(conn, chunk_id) for chunk_id in chunk_ids]


if __name__ == "__main__":
    conn = connect()
    question = input("Your question: ")
    for chunk in search(conn, question):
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