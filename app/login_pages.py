from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.database import connect
from app.login import (
    COOKIE,
    MIN_PASSWORD,
    SESSION_DAYS,
    check_new_account,
    create_account,
    end_session,
    find_account,
    password_is_right,
    start_session,
)
from app.pages import templates

router = APIRouter()


def log_in(conn):
    response = RedirectResponse("/", status_code=303)
    # httponly hides the cookie from scripts. samesite stops other websites from sending forms with it.
    response.set_cookie(
        COOKIE, start_session(conn), max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax"
    )
    return response


@router.get("/setup")
def setup_form(request: Request):
    conn = connect()
    account = find_account(conn)
    conn.close()
    if account:
        return RedirectResponse("/login", status_code=303)
    page = {"setup": True, "min_password": MIN_PASSWORD}
    return templates.TemplateResponse(request, "login.html", page)


@router.post("/setup")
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


@router.get("/login")
def login_form(request: Request):
    conn = connect()
    account = find_account(conn)
    conn.close()
    if account is None:
        return RedirectResponse("/setup", status_code=303)
    return templates.TemplateResponse(request, "login.html", {})


@router.post("/login")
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


@router.post("/logout")
def log_out(request: Request):
    conn = connect()
    end_session(conn, request.cookies.get(COOKIE, ""))
    conn.close()
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(COOKIE)
    return response