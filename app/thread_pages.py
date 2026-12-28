from datetime import date

import httpx
from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.database import connect
from app.pages import MAX_QUESTION, OLLAMA_ERROR, QUESTION_ERROR, templates
from app.threads import (
    add_pin,
    create_thread,
    find_thread,
    list_answers,
    list_pins,
    list_threads,
    remove_answer,
    remove_pin,
    save_answer,
)
from app.usage import answer_and_log

router = APIRouter()


@router.get("/threads")
def show_threads(request: Request):
    conn = connect()
    threads = list_threads(conn)
    conn.close()
    return templates.TemplateResponse(request, "threads.html", {"threads": threads})


@router.post("/threads")
def start_thread(title: str = Form(...)):
    title = title.strip()[:200]
    if not title:
        return RedirectResponse("/threads", status_code=303)
    conn = connect()
    thread_id = create_thread(conn, title)
    conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


def thread_page(request, conn, thread_id, question="", error=""):
    thread = find_thread(conn, thread_id)
    if thread is None:
        raise HTTPException(status_code=404, detail="This thread was not found.")
    page = {
        "thread": thread,
        "answers": list_answers(conn, thread_id),
        "pins": list_pins(conn, thread_id),
        "question": question,
        "error": error,
    }
    return templates.TemplateResponse(request, "thread.html", page)


@router.get("/threads/{thread_id}")
def show_thread(request: Request, thread_id: int):
    conn = connect()
    try:
        return thread_page(request, conn, thread_id)
    finally:
        conn.close()


@router.post("/threads/{thread_id}")
def ask_in_thread(request: Request, thread_id: int, question: str = Form("")):
    question = question.strip()
    conn = connect()
    try:
        if find_thread(conn, thread_id) is None:
            return thread_page(request, conn, thread_id)
        if not 0 < len(question) <= MAX_QUESTION:
            return thread_page(request, conn, thread_id, question, QUESTION_ERROR)
        text, chunks = answer_and_log(conn, question)
        save_answer(conn, thread_id, question, text, chunks)
    except httpx.HTTPError:
        return thread_page(request, conn, thread_id, question, OLLAMA_ERROR)
    finally:
        conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@router.post("/threads/{thread_id}/answers/{answer_id}/remove")
def remove_saved_answer(thread_id: int, answer_id: int):
    conn = connect()
    remove_answer(conn, thread_id, answer_id)
    conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@router.post("/threads/{thread_id}/pins")
def pin_place(thread_id: int, place_id: int = Form(...)):
    conn = connect()
    add_pin(conn, thread_id, place_id)
    conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@router.post("/threads/{thread_id}/pins/{pin_id}/remove")
def unpin_place(thread_id: int, pin_id: int):
    conn = connect()
    remove_pin(conn, thread_id, pin_id)
    conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@router.get("/threads/{thread_id}/note")
def show_note(request: Request, thread_id: int):
    conn = connect()
    thread = find_thread(conn, thread_id)
    answers = list_answers(conn, thread_id)
    pins = list_pins(conn, thread_id)
    conn.close()
    if thread is None:
        raise HTTPException(status_code=404, detail="This thread was not found.")
    page = {
        "thread": thread,
        "answers": answers[::-1],
        "pins": pins,
        "today": date.today().strftime("%d %B %Y"),
    }
    return templates.TemplateResponse(request, "note.html", page)