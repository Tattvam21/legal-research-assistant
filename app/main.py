import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as PageError

from app import login_pages, thread_pages
from app.database import connect, find_section, list_laws, remove_law
from app.evaluation import latest_run, run_in_background, run_lock
from app.health import run_checks
from app.login import require_login
from app.pages import MAX_QUESTION, OLLAMA_ERROR, QUESTION_ERROR, templates
from app.questions import load_questions
from app.search import search
from app.upload import MAX_BYTES, UploadError, add_law, missing_numbers
from app.usage import answer_and_log, latest_usage, usage_totals

# FastAPI's own /docs pages are off because the login check does not cover them.
app = FastAPI(
    dependencies=[Depends(require_login)], docs_url=None, redoc_url=None, openapi_url=None
)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(login_pages.router)
app.include_router(thread_pages.router)


def error_page(request, message, status_code):
    return templates.TemplateResponse(
        request, "error.html", {"message": message}, status_code=status_code
    )


@app.exception_handler(PageError)
def show_page_error(request: Request, error: PageError):
    # The login check raises a 303 to send the visitor to the login page.
    if error.status_code == 303:
        return RedirectResponse(error.headers["Location"], status_code=303)
    message = error.detail
    if message == "Not Found":
        message = "There is no page at this address."
    return error_page(request, message, error.status_code)


@app.exception_handler(RequestValidationError)
def show_input_error(request: Request, error: RequestValidationError):
    return error_page(request, "The address or the form is not complete.", 422)


@app.exception_handler(Exception)
def show_app_error(request: Request, error: Exception):
    return error_page(request, "The app had a problem. The terminal shows the details.", 500)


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
        raise HTTPException(status_code=404, detail="Only laws you added can be removed.")
    return RedirectResponse("/library", status_code=303)


@app.get("/sections/{document_id}/{number}")
def show_section(request: Request, document_id: int, number: str):
    conn = connect()
    section = find_section(conn, document_id, number)
    conn.close()
    if section is None:
        raise HTTPException(
            status_code=404, detail="This section was not found. Its law may have been removed."
        )
    return templates.TemplateResponse(request, "section.html", {"section": section})