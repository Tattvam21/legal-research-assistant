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


def remove_answer(conn, thread_id, answer_id):
    conn.execute(
        """
        DELETE FROM answer_places WHERE answer_id IN (
            SELECT id FROM answers WHERE id = ? AND thread_id = ?
        )
        """,
        (answer_id, thread_id),
    )
    conn.execute("DELETE FROM answers WHERE id = ? AND thread_id = ?", (answer_id, thread_id))
    conn.commit()


def list_places(conn, answer_id):
    cursor = conn.execute(
        """
        SELECT answer_places.id, answer_places.short_name, answer_places.number,
               answer_places.name, answer_places.place, answer_places.heading,
               sections.document_id, pins.id AS pin_id
        FROM answer_places
        JOIN answers ON answers.id = answer_places.answer_id
        LEFT JOIN documents ON documents.short_name = answer_places.short_name
        LEFT JOIN sections ON sections.document_id = documents.id
                          AND sections.number = answer_places.number
        LEFT JOIN pins ON pins.thread_id = answers.thread_id
                      AND pins.short_name = answer_places.short_name
                      AND pins.number = answer_places.number
                      AND pins.place = answer_places.place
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


def add_pin(conn, thread_id, place_id):
    conn.execute(
        """
        INSERT OR IGNORE INTO pins (thread_id, short_name, number, name, place, heading)
        SELECT answers.thread_id, answer_places.short_name, answer_places.number,
               answer_places.name, answer_places.place, answer_places.heading
        FROM answer_places
        JOIN answers ON answers.id = answer_places.answer_id
        WHERE answer_places.id = ? AND answers.thread_id = ?
        """,
        (place_id, thread_id),
    )
    conn.commit()


def remove_pin(conn, thread_id, pin_id):
    conn.execute("DELETE FROM pins WHERE id = ? AND thread_id = ?", (pin_id, thread_id))
    conn.commit()


def list_pins(conn, thread_id):
    cursor = conn.execute(
        """
        SELECT pins.id, pins.short_name, pins.number, pins.name, pins.place, pins.heading,
               sections.document_id, sections.status, chunks.text
        FROM pins
        LEFT JOIN documents ON documents.short_name = pins.short_name
        LEFT JOIN sections ON sections.document_id = documents.id
                          AND sections.number = pins.number
        LEFT JOIN chunks ON chunks.section_id = sections.id AND chunks.place = pins.place
        WHERE pins.thread_id = ?
        ORDER BY pins.id
        """,
        (thread_id,),
    )
    return cursor.fetchall()