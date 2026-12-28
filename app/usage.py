import time

from app.answer import answer
from app.llm import CHAT_MODEL


def save_usage(conn, result, seconds):
    # The question itself is left out, because it can name a client.
    conn.execute(
        "INSERT INTO usage_log (model, result, seconds) VALUES (?, ?, ?)",
        (CHAT_MODEL, result, seconds),
    )
    conn.commit()


def answer_and_log(conn, question):
    started = time.perf_counter()
    result = "error"
    try:
        text, chunks = answer(conn, question)
        result = "answered" if text else "refused"
        return text, chunks
    finally:
        # This also runs when the model fails, so errors are logged too.
        save_usage(conn, result, time.perf_counter() - started)


def usage_totals(conn):
    return conn.execute(
        """
        SELECT COUNT(*) AS questions,
               COALESCE(SUM(result = 'answered'), 0) AS answered,
               COALESCE(SUM(result = 'refused'), 0) AS refused,
               COALESCE(SUM(result = 'error'), 0) AS errors,
               AVG(CASE WHEN result != 'error' THEN seconds END) AS average,
               MAX(CASE WHEN result != 'error' THEN seconds END) AS slowest
        FROM usage_log
        """
    ).fetchone()


def latest_usage(conn, limit=20):
    cursor = conn.execute(
        """
        SELECT datetime(asked_at, 'localtime') AS asked, model, result, seconds
        FROM usage_log ORDER BY id DESC LIMIT ?
        """,
        (limit,),
    )
    return cursor.fetchall()