import httpx

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:8b"


def ask_llm(prompt):
    response = httpx.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_ctx": 16384},
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["message"]["content"].strip()