from datetime import date

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import connect, find_section, list_laws, remove_law
from app.evaluation import latest_run, run_in_background, run_lock
from app.health import run_checks
from app.links import link_citations
from app.login import (
    COOKIE,
    MIN_PASSWORD,
    SESSION_DAYS,
    check_new_account,
    create_account,
    end_session,
    find_account,
    password_is_right,
    require_login,
    start_session,
)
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
from app.usage import answer_and_log, latest_usage, usage_totals

# FastAPI's own /docs pages are off because the login check does not cover them.
app = FastAPI(
    dependencies=[Depends(require_login)], docs_url=None, redoc_url=None, openapi_url=None
)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

OLLAMA_ERROR = (
    "The AI model did not answer. Check that Ollama is open and that the models named in "
    "settings.toml are downloaded, then try again."
)

MAX_QUESTION = 1000
QUESTION_ERROR = f"Type a question of up to {MAX_QUESTION} characters."


def remove_empty_lines(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


templates.env.filters["remove_empty_lines"] = remove_empty_lines
templates.env.filters["link_citations"] = link_citations


def log_in(conn):
    response = RedirectResponse("/", status_code=303)
    # httponly hides the cookie from scripts. samesite stops other websites from sending forms with it.
    response.set_cookie(
        COOKIE, start_session(conn), max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax"
    )
    return response


@app.get("/setup")
def setup_form(request: Request):
    conn = connect()
    account = find_account(conn)
    conn.close()
    if account:
        return RedirectResponse("/login", status_code=303)
    page = {"setup": True, "min_password": MIN_PASSWORD}
    return templates.TemplateResponse(request, "login.html", page)


@app.post("/setup")
def setup_account(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    repeat: str = Form(""),
):
    username = username.strip()
    error = check_new_account(username, password, repeat)
    if error:
        page = {"setup": True, "min_password": MIN_PASSWORD, "username": username, "error": error}
        return templates.TemplateResponse(request, "login.html", page, status_code=400)
    conn = connect()
    try:
        if not create_account(conn, username, password):
            return RedirectResponse("/login", status_code=303)
        return log_in(conn)
    finally:
        conn.close()


@app.get("/login")
def login_form(request: Request):
    conn = connect()
    account = find_account(conn)
    conn.close()
    if account is None:
        return RedirectResponse("/setup", status_code=303)
    return templates.TemplateResponse(request, "login.html", {})


@app.post("/login")
def check_login(request: Request, username: str = Form(""), password: str = Form("")):
    username = username.strip()
    conn = connect()
    try:
        if password_is_right(conn, username, password):
            return log_in(conn)
    finally:
        conn.close()
    page = {"username": username, "error": "The username or password is wrong."}
    return templates.TemplateResponse(request, "login.html", page, status_code=401)


@app.post("/logout")
def log_out(request: Request):
    conn = connect()
    end_session(conn, request.cookies.get(COOKIE, ""))
    conn.close()
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(COOKIE)
    return response


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {})


@app.post("/")
def ask(request: Request, question: str = Form("")):
    question = question.strip()
    page = {"question": question}
    if not 0 < len(question) <= MAX_QUESTION:
        page["error"] = QUESTION_ERROR
        return templates.TemplateResponse(request, "home.html", page, status_code=400)
    conn = connect()
    try:
        page["text"], page["places"] = answer_and_log(conn, question)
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
    page = {"words": words}
    conn = connect()
    try:
        page["laws"] = list_laws(conn)
        page["results"] = search(conn, words) if words else []
    except httpx.HTTPError:
        page["error"] = OLLAMA_ERROR
    finally:
        conn.close()
    return templates.TemplateResponse(request, "library.html", page)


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


@app.get("/health")
def show_health(request: Request):
    conn = connect()
    page = {
        "checks": run_checks(conn),
        "totals": usage_totals(conn),
        "entries": latest_usage(conn),
    }
    conn.close()
    return templates.TemplateResponse(request, "health.html", page)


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