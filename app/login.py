import hashlib
import hmac
import secrets

from fastapi import HTTPException, Request

from app.database import connect

COOKIE = "session"
SESSION_DAYS = 7
MIN_PASSWORD = 8
OPEN_PAGES = {"/login", "/setup"}


def hash_password(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def find_account(conn):
    return conn.execute("SELECT username, salt, password_hash FROM account").fetchone()


def check_new_account(username, password, repeat):
    if not username:
        return "Type a username."
    if len(password) < MIN_PASSWORD:
        return f"Use at least {MIN_PASSWORD} characters for the password."
    if password != repeat:
        return "The two passwords are not the same."
    return ""


def create_account(conn, username, password):
    salt = secrets.token_bytes(16)
    # The table holds one account only, so a second one is ignored.
    cursor = conn.execute(
        "INSERT OR IGNORE INTO account (id, username, salt, password_hash) VALUES (1, ?, ?, ?)",
        (username, salt, hash_password(password, salt)),
    )
    conn.commit()
    return cursor.rowcount == 1


def password_is_right(conn, username, password):
    account = find_account(conn)
    if account is None:
        return False
    same_password = hmac.compare_digest(
        hash_password(password, account["salt"]), account["password_hash"]
    )
    return same_password and username == account["username"]


def start_session(conn):
    token = secrets.token_urlsafe(32)
    conn.execute("DELETE FROM sessions WHERE expires_at <= datetime('now')")
    conn.execute(
        "INSERT INTO sessions (token, expires_at) VALUES (?, datetime('now', ?))",
        (token, f"+{SESSION_DAYS} days"),
    )
    conn.commit()
    return token


def session_exists(conn, token):
    cursor = conn.execute(
        "SELECT 1 FROM sessions WHERE token = ? AND expires_at > datetime('now')", (token,)
    )
    return cursor.fetchone() is not None


def end_session(conn, token):
    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()


def require_login(request: Request):
    # FastAPI runs this before every page, so a new page is locked unless it is listed in OPEN_PAGES.
    if request.url.path in OPEN_PAGES:
        return
    conn = connect()
    logged_in = session_exists(conn, request.cookies.get(COOKIE, ""))
    conn.close()
    if not logged_in:
        raise HTTPException(status_code=303, headers={"Location": "/login"})


if __name__ == "__main__":
    conn = connect()
    conn.execute("DELETE FROM sessions")
    conn.execute("DELETE FROM account")
    conn.commit()
    conn.close()
    print("The account is removed. Open the app to create a new one. Your threads are kept.")