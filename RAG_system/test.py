import requests
import json
from config import OLLAMA_HOST, OLLAMA_MODEL

def get_ollama_response(prompt):
    url = f"{OLLAMA_HOST}/api/chat"
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False
    }
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.post(url, data=json.dumps(payload), headers=headers)
        response.raise_for_status()
        json_resp = response.json()
        if "message" not in json_resp or "content" not in json_resp["message"]:
            raise ValueError("⚠️ Phản hồi từ Ollama thiếu 'message.content'")
        return json_resp["message"]["content"]
    except Exception as e:
        print(f"❌ Error communicating with Ollama: {e}")
        return None
    
print(get_ollama_response("Xin chào"))  # Example usage
