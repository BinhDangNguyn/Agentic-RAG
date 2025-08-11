
import requests, json
from config import OLLAMA_HOST, OLLAMA_MODEL
from logger import log_debug

def get_ollama_response(system_prompt: str, user_prompt: str, timeout: int = 120) -> str:
    """
    Sends a request to the Ollama API with a system and user prompt.
    """
    log_debug(f"--- Sending to LLM ---")
    log_debug(f"SYSTEM PROMPT: {system_prompt}")
    log_debug(f"USER PROMPT: {user_prompt}")
    
    try:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        resp = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={"model": OLLAMA_MODEL, "messages": messages, "stream": False},
            headers={"Content-Type":"application/json"},
            timeout=timeout
        )
        resp.raise_for_status()
        data = resp.json()
        response_content = data.get("message", {}).get("content", "")
        
        log_debug(f"LLM RAW RESPONSE: {response_content}")
        log_debug(f"--- End LLM Call ---")
        return response_content

    except requests.exceptions.Timeout as e:
        error_message = f"Lỗi: Hết thời gian chờ khi kết nối đến Ollama tại {OLLAMA_HOST}. Lỗi: {e}"
        log_debug(f"ERROR: {error_message}")
        return "Xin lỗi, hệ thống đang quá tải. Vui lòng thử lại sau ít phút."
    except requests.exceptions.RequestException as e:
        error_message = f"Lỗi: Không thể kết nối đến Ollama. Lỗi: {e}"
        log_debug(f"ERROR: {error_message}")
        return "Xin lỗi, mình không thể kết nối đến máy chủ. Vui lòng kiểm tra lại."
    except Exception as e:
        error_message = f"Một lỗi không mong muốn đã xảy ra: {e}"
        log_debug(f"ERROR: {error_message}")
        return "Xin lỗi, có một lỗi hệ thống đã xảy ra. Vui lòng thử lại sau."
