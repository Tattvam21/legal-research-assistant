def create_thread(conn, title):
    cursor = conn.execute("INSERT INTO threads (title) VALUES (?)", (title,))
    conn.commit()
    return cursor.lastrowid


def list_threads(conn):
    cursor = conn.execute(
        """
        SELECT threads.id, threads.title, COUNT(answers.id) AS total,
               datetime(threads.created_at, 'localtime') AS created
        FROM threads
        LEFT JOIN answers ON answers.thread_id = threads.id
        GROUP BY threads.id
        ORDER BY threads.id DESC
        """
    )
    return cursor.fetchall()


def find_thread(conn, thread_id):
    cursor = conn.execute("SELECT id, title FROM threads WHERE id = ?", (thread_id,))
    return cursor.fetchone()


def save_answer(conn, thread_id, question, text, chunks):
    cursor = conn.execute(
        "INSERT INTO answers (thread_id, question, text) VALUES (?, ?, ?)",
        (thread_id, question, text),
    )
    answer_id = cursor.lastrowid
    for chunk in chunks:
        conn.execute(
            """
            INSERT INTO answer_places (answer_id, short_name, number, name, place, heading)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                answer_id,
                chunk["short_name"],
                chunk["number"],
                chunk["name"],
                chunk["place"],
                chunk["heading"],
            ),
        )
    conn.commit()


def list_places(conn, answer_id):
    cursor = conn.execute(
        """
        SELECT answer_places.short_name, answer_places.number, answer_places.name,
               answer_places.place, answer_places.heading, sections.document_id
        FROM answer_places
        LEFT JOIN documents ON documents.short_name = answer_places.short_name
        LEFT JOIN sections ON sections.document_id = documents.id
                          AND sections.number = answer_places.number
        WHERE answer_places.answer_id = ?
        ORDER BY answer_places.id
        """,
        (answer_id,),
    )
    return cursor.fetchall()


def list_answers(conn, thread_id):
    cursor = conn.execute(
        """
        SELECT id, question, text, datetime(created_at, 'localtime') AS created
        FROM answers WHERE thread_id = ? ORDER BY id DESC
        """,
        (thread_id,),
    )
    return [{"answer": row, "places": list_places(conn, row["id"])} for row in cursor.fetchall()]