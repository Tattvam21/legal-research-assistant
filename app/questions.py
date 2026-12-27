import csv

from app.database import connect
from app.search import search

QUESTIONS_PATH = "evaluation/questions.csv"


def load_questions():
    questions = []
    with open(QUESTIONS_PATH, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            expected = [name.strip() for name in row["expected"].split("|") if name.strip()]
            questions.append({
                "question": row["question"],
                "expected": expected,
                "fact": row["fact"],
            })
    return questions


def list_section_names(conn):
    cursor = conn.execute(
        """
        SELECT documents.short_name, sections.name
        FROM sections
        JOIN documents ON documents.id = sections.document_id
        """
    )
    return {f"{row['short_name']}, {row['name']}" for row in cursor}


def is_found(conn, item):
    names = {f"{chunk['short_name']}, {chunk['name']}" for chunk in search(conn, item["question"])}
    return any(name in names for name in item["expected"])


if __name__ == "__main__":
    conn = connect()
    questions = load_questions()
    with_section = [item for item in questions if item["expected"]]
    print("Questions with an expected section:", len(with_section))
    print("Questions the app should refuse:", len(questions) - len(with_section))

    known = list_section_names(conn)
    for item in with_section:
        for name in item["expected"]:
            if name not in known:
                print("NOT IN THE LIBRARY:", name, "|", item["question"])

    missed = [item for item in with_section if not is_found(conn, item)]
    print("Search found the expected section:", len(with_section) - len(missed), "of", len(with_section))
    for item in missed:
        print("SEARCH MISSED:", " | ".join(item["expected"]), "|", item["question"])
    conn.close()