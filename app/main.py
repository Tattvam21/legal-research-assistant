from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.answer import answer
from app.database import connect, find_section, list_laws, remove_law
from app.search import search
from app.upload import MAX_BYTES, UploadError, add_law, missing_numbers

app = FastAPI()
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {})


@app.post("/")
def ask(request: Request, question: str = Form(...)):
    conn = connect()
    text, sections = answer(conn, question)
    conn.close()
    return templates.TemplateResponse(
        request,
        "home.html",
        {"question": question, "answer": text, "sections": sections},
    )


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