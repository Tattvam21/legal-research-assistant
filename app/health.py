import httpx

from app.llm import CHAT_MODEL, EMBED_MODEL, OLLAMA_URL


def list_models():
    response = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=5)
    response.raise_for_status()
    return {model["name"] for model in response.json()["models"]}


def model_check(label, name, models):
    # Ollama adds ":latest" to a model name that has no tag.
    full_name = name if ":" in name else f"{name}:latest"
    if full_name in models:
        return {"name": label, "ok": True, "detail": f"{name} is downloaded."}
    return {"name": label, "ok": False, "detail": f"Run this in a terminal: ollama pull {name}"}


def check_ollama():
    try:
        models = list_models()
    except httpx.HTTPError:
        detail = f"No answer from {OLLAMA_URL}. Open Ollama, then reload this page."
        return [{"name": "Ollama", "ok": False, "detail": detail}]
    return [
        {"name": "Ollama", "ok": True, "detail": f"Running at {OLLAMA_URL}."},
        model_check("Answer model", CHAT_MODEL, models),
        model_check("Search model", EMBED_MODEL, models),
    ]


def check_library(conn):
    laws = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    sections = conn.execute("SELECT COUNT(*) FROM sections").fetchone()[0]
    if sections:
        detail = f"{laws} laws with {sections} sections, rules and schedules are loaded."
    else:
        detail = "No laws are loaded. Run this in a terminal: python -m app.load_laws"
    return {"name": "Library", "ok": sections > 0, "detail": detail}


def run_checks(conn):
    return check_ollama() + [check_library(conn)]