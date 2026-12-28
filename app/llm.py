import os

import httpx

from app.settings import load_settings

MODEL = load_settings()["model"]
# Docker sets OLLAMA_URL, because "localhost" inside a container is the container itself.
OLLAMA_URL = os.environ.get("OLLAMA_URL", MODEL["url"])
CHAT_MODEL = MODEL["chat_model"]
EMBED_MODEL = MODEL["embed_model"]


def ask_llm(prompt):
    response = httpx.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": CHAT_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_ctx": 16384},
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["message"]["content"].strip()


def embed(texts):
    response = httpx.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBED_MODEL, "input": texts},
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["embeddings"]