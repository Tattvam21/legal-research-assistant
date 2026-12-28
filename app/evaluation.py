import threading
import time

import httpx

from app.answer import answer, find_citations
from app.database import connect
from app.llm import CHAT_MODEL
from app.questions import load_questions

run_lock = threading.Lock()


def start_run(conn, total):
    cursor = conn.execute(
        "INSERT INTO evaluation_runs (model, total) VALUES (?, ?)", (CHAT_MODEL, total)
    )
    conn.commit()
    return cursor.lastrowid


def save_result(conn, run_id, item, text, seconds):
    conn.execute(
        """
        INSERT INTO evaluation_results (run_id, question, expected, fact, text, seconds)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (run_id, item["question"], " | ".join(item["expected"]), item["fact"], text, seconds),
    )
    conn.commit()


def run_questions(conn):
    questions = load_questions()
    run_id = start_run(conn, len(questions))
    for item in questions:
        started = time.perf_counter()
        text, chunks = answer(conn, item["question"])
        save_result(conn, run_id, item, text, time.perf_counter() - started)


def run_in_background():
    conn = connect()
    try:
        run_questions(conn)
    except httpx.HTTPError:
        # The run stays unfinished, and the page tells the user to check Ollama.
        pass
    finally:
        conn.close()
        run_lock.release()


def list_cited(text):
    cited = []
    for citation in find_citations(text or ""):
        if citation:
            name = f"{citation[0]}, {citation[1]}"
            if name not in cited:
                cited.append(name)
    return cited


def mark_result(row):
    expected = [name for name in row["expected"].split(" | ") if name]
    cited = list_cited(row["text"])
    if expected:
        correct = any(name in cited for name in expected)
    else:
        correct = row["text"] is None
    return {
        "question": row["question"],
        "expected": expected,
        "fact": row["fact"],
        "text": row["text"],
        "cited": cited,
        "correct": correct,
        "seconds": row["seconds"],
    }


def count_correct(results):
    correct = sum(result["correct"] for result in results)
    percent = round(100 * correct / len(results)) if results else 0
    return {"correct": correct, "total": len(results), "percent": percent}


def latest_run(conn):
    run = conn.execute(
        """
        SELECT id, model, total, datetime(started_at, 'localtime') AS started
        FROM evaluation_runs ORDER BY id DESC LIMIT 1
        """
    ).fetchone()
    if run is None:
        return None
    rows = conn.execute(
        "SELECT * FROM evaluation_results WHERE run_id = ? ORDER BY id", (run["id"],)
    ).fetchall()
    results = [mark_result(row) for row in rows]
    return {
        "model": run["model"],
        "started": run["started"],
        "total": run["total"],
        "results": results,
        "citations": count_correct([result for result in results if result["expected"]]),
        "refusals": count_correct([result for result in results if not result["expected"]]),
        "finished": len(results) == run["total"],
    }


if __name__ == "__main__":
    conn = connect()
    run_questions(conn)
    run = latest_run(conn)
    for name in ["citations", "refusals"]:
        score = run[name]
        print(f"Correct {name}: {score['correct']} of {score['total']} ({score['percent']}%)")
    for result in run["results"]:
        if not result["correct"]:
            print("WRONG:", result["question"], "| expected:", result["expected"], "| cited:", result["cited"])
    conn.close()