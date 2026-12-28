import json
import os
import time

import httpx
import uvicorn

from app.database import connect
from app.health import list_models, model_check
from app.llm import CHAT_MODEL, EMBED_MODEL, OLLAMA_URL
from app.load_laws import load_all_laws

OFFICIAL_LAWS = 4
BIG_FILE = 100_000_000


def wait_for_ollama():
    while True:
        try:
            return list_models()
        except httpx.HTTPError:
            print(f"Ollama does not answer at {OLLAMA_URL}. Open Ollama. Trying again in 5 seconds.")
            time.sleep(5)


def pull_model(name):
    print(f"Downloading {name}. This can take several minutes.")
    shown = 0
    # A big download has long pauses, so there is no time limit on reading.
    timeout = httpx.Timeout(10, read=None)
    with httpx.stream(
        "POST", f"{OLLAMA_URL}/api/pull", json={"model": name}, timeout=timeout
    ) as response:
        for line in response.iter_lines():
            step = json.loads(line)
            if "error" in step:
                raise SystemExit(f"Could not download {name}: {step['error']}")
            # A model is one big file and a few tiny ones. Show progress for the big one.
            if step.get("total", 0) > BIG_FILE:
                percent = 100 * step.get("completed", 0) // step["total"]
                if percent >= shown + 10:
                    shown = percent
                    print(f"  {percent}%")
    print(f"{name} is ready.")


def download_missing_models():
    models = wait_for_ollama()
    for name in [CHAT_MODEL, EMBED_MODEL]:
        if not model_check("", name, models)["ok"]:
            pull_model(name)


def load_missing_laws():
    conn = connect()
    loaded = conn.execute("SELECT COUNT(*) FROM documents WHERE source_url != ''").fetchone()[0]
    if loaded < OFFICIAL_LAWS:
        print("Loading the four laws. This can take several minutes.")
        load_all_laws(conn)
    conn.close()


if __name__ == "__main__":
    download_missing_models()
    load_missing_laws()
    port = int(os.environ.get("APP_PORT", "8000"))
    print(f"Ready. Open http://127.0.0.1:{port} in your browser. Press Ctrl+C here to stop.")
    # Docker sets APP_HOST, because the app must accept visits from outside its container.
    uvicorn.run("app.main:app", host=os.environ.get("APP_HOST", "127.0.0.1"), port=port)