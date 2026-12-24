import httpx

OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "qwen3:8b"
EMBED_MODEL = "bge-m3"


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