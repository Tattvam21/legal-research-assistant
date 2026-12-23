from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.templating import Jinja2Templates

from app.answer import answer
from app.database import connect, find_section

app = FastAPI()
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


@app.get("/sections/{document_id}/{number}")
def show_section(request: Request, document_id: int, number: str):
    conn = connect()
    section = find_section(conn, document_id, number)
    conn.close()
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found")
    return templates.TemplateResponse(request, "section.html", {"section": section})