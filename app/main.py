from datetime import date

import httpx
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.answer import answer
from app.database import connect, find_section, list_laws, remove_law
from app.evaluation import latest_run, run_in_background, run_lock
from app.questions import load_questions
from app.search import search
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
from app.upload import MAX_BYTES, UploadError, add_law, missing_numbers

app = FastAPI()
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

OLLAMA_ERROR = "Ollama did not answer. Open Ollama and try again."


def remove_empty_lines(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


templates.env.filters["remove_empty_lines"] = remove_empty_lines


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {})


@app.post("/")
def ask(request: Request, question: str = Form(...)):
    page = {"question": question}
    conn = connect()
    try:
        page["text"], page["places"] = answer(conn, question)
    except httpx.HTTPError:
        page["error"] = OLLAMA_ERROR
    finally:
        conn.close()
    return templates.TemplateResponse(request, "home.html", page)


@app.get("/threads")
def show_threads(request: Request):
    conn = connect()
    threads = list_threads(conn)
    conn.close()
    return templates.TemplateResponse(request, "threads.html", {"threads": threads})


@app.post("/threads")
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
        raise HTTPException(status_code=404, detail="Thread not found")
    page = {
        "thread": thread,
        "answers": list_answers(conn, thread_id),
        "pins": list_pins(conn, thread_id),
        "question": question,
        "error": error,
    }
    return templates.TemplateResponse(request, "thread.html", page)


@app.get("/threads/{thread_id}")
def show_thread(request: Request, thread_id: int):
    conn = connect()
    try:
        return thread_page(request, conn, thread_id)
    finally:
        conn.close()


@app.post("/threads/{thread_id}")
def ask_in_thread(request: Request, thread_id: int, question: str = Form(...)):
    question = question.strip()
    conn = connect()
    try:
        if find_thread(conn, thread_id) is None or not question:
            return thread_page(request, conn, thread_id)
        text, chunks = answer(conn, question)
        save_answer(conn, thread_id, question, text, chunks)
    except httpx.HTTPError:
        return thread_page(request, conn, thread_id, question, OLLAMA_ERROR)
    finally:
        conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@app.post("/threads/{thread_id}/answers/{answer_id}/remove")
def remove_saved_answer(thread_id: int, answer_id: int):
    conn = connect()
    remove_answer(conn, thread_id, answer_id)
    conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@app.post("/threads/{thread_id}/pins")
def pin_place(thread_id: int, place_id: int = Form(...)):
    conn = connect()
    add_pin(conn, thread_id, place_id)
    conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@app.post("/threads/{thread_id}/pins/{pin_id}/remove")
def unpin_place(thread_id: int, pin_id: int):
    conn = connect()
    remove_pin(conn, thread_id, pin_id)
    conn.close()
    return RedirectResponse(f"/threads/{thread_id}", status_code=303)


@app.get("/threads/{thread_id}/note")
def show_note(request: Request, thread_id: int):
    conn = connect()
    thread = find_thread(conn, thread_id)
    answers = list_answers(conn, thread_id)
    pins = list_pins(conn, thread_id)
    conn.close()
    if thread is None:
        raise HTTPException(status_code=404, detail="Thread not found")
    page = {
        "thread": thread,
        "answers": answers[::-1],
        "pins": pins,
        "today": date.today().strftime("%d %B %Y"),
    }
    return templates.TemplateResponse(request, "note.html", page)


@app.get("/library")
def library(request: Request, words: str = ""):
    words = words.strip()
    conn = connect()
    laws = list_laws(conn)
    results = search(conn, words) if words else []
    conn.close()
    return templates.TemplateResponse(
        request,
        "library.html",
        {"laws": laws, "words": words, "results": results},
    )


@app.get("/upload")
def upload_form(request: Request):
    return templates.TemplateResponse(request, "upload.html", {})


@app.post("/upload")
def upload_law(
    request: Request,
    title: str = Form(""),
    short_name: str = Form(""),
    unit: str = Form("Section"),
    file: UploadFile = File(...),
):
    page = {"title": title, "short_name": short_name, "unit": unit}
    data = file.file.read(MAX_BYTES + 1)
    conn = connect()
    try:
        page["sections"] = add_law(conn, title, short_name, unit, file.filename, data)
        page["missing"] = missing_numbers(page["sections"])
    except UploadError as error:
        page["error"] = str(error)
    finally:
        conn.close()
    return templates.TemplateResponse(
        request, "upload.html", page, status_code=400 if "error" in page else 200
    )


@app.get("/evaluation")
def show_evaluation(request: Request):
    # Read the lock first. If the run ends in between, the page refreshes once more and shows it all.
    running = run_lock.locked()
    conn = connect()
    run = latest_run(conn)
    conn.close()
    page = {"run": run, "running": running, "questions": load_questions()}
    return templates.TemplateResponse(request, "evaluation.html", page)


@app.post("/evaluation")
def start_evaluation(background: BackgroundTasks):
    # Only one run at a time. A second click finds the lock taken and starts nothing.
    if run_lock.acquire(blocking=False):
        background.add_task(run_in_background)
    return RedirectResponse("/evaluation", status_code=303)


@app.post("/laws/{document_id}/remove")
def remove(document_id: int):
    conn = connect()
    removed = remove_law(conn, document_id)
    conn.close()
    if not removed:
        raise HTTPException(status_code=404, detail="Only laws you added can be removed")
    return RedirectResponse("/library", status_code=303)


@app.get("/sections/{document_id}/{number}")
def show_section(request: Request, document_id: int, number: str):
    conn = connect()
    section = find_section(conn, document_id, number)
    conn.close()
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found")
    return templates.TemplateResponse(request, "section.html", {"section": section})