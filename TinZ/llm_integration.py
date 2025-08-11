import requests
from config import OLLAMA_API_URL, OLLAMA_MODEL

def get_llm_response(prompt):
    """
    Gets a response from the local Ollama LLM.
    """
    try:
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }
        response = requests.post(OLLAMA_API_URL, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get("response", "").strip()
    except requests.exceptions.RequestException as e:
        print(f"ERROR: Could not connect to Ollama API at {OLLAMA_API_URL}. Make sure Ollama is running.")
        print(f"Error details: {e}")
        return "Error: Could not get a response from the language model."
