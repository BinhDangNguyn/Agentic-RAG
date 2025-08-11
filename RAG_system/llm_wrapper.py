# llm_wrapper.py
import requests, json
from config import OLLAMA_HOST, OLLAMA_MODEL

def get_ollama_response(prompt: str, timeout: int = 10) -> str:
    try:
        resp = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={"model": OLLAMA_MODEL, "messages":[{"role":"user","content":prompt}], "stream": False},
            headers={"Content-Type":"application/json"},
            timeout=timeout
        )
        resp.raise_for_status()
        data = resp.json()
        return data["message"]["content"]
    except Exception:
        return "Xin lỗi, mình hơi bận, bạn vui lòng thử lại sau nhé."
