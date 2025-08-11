# config.py

import os
import re
from dotenv import load_dotenv

load_dotenv()

# --- Centralized Configuration ---

MILVUS_HOST = os.getenv("MILVUS_HOST", "localhost")
MILVUS_PORT = os.getenv("MILVUS_PORT", "19530")

CHAT_HISTORY_COLLECTION = "Chat_history_for_embedding"
CSKH_PROCESS_COLLECTION = "tinz_cskh_process"
CLASS_INFO_COLLECTION = "tinz_class_info"

COHERE_API_KEY = os.getenv("COHERE_API_KEY")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL_NAME", "embed-multilingual-v3.0")
GENERATION_MODEL = "gemini-1.5-flash"

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3")

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DOCUMENTS_DIR = os.path.join(PROJECT_ROOT, "Docs")
FULL_PROCESS_FILE = os.path.join(DOCUMENTS_DIR, "Quy_trinh_CSKH_TinZ_FULL.txt")

PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "Binh@310090",
    "dbname": "tinz"
}
CUSTOMER_JOURNEY_TABLE = 'customer_journey'

# --- Load Raw Text Data ---
try:
    with open(FULL_PROCESS_FILE, 'r', encoding='utf-8') as f:
        full_process_text = f.read()
except Exception as e:
    print(f"Lỗi khi đọc file quy trình: {e}")
    full_process_text = ''

FULL_PROCESS_TEXT = full_process_text

def extract_schedule_block(text, marker="--- LỊCH HỌC MOS HIỆN TẠI ---"):
    # Match the start marker, then capture everything until the next "---" on a new line
    pattern = re.compile(rf"{re.escape(marker)}\n\n(.*?)\n\s*---\s*\n", re.DOTALL)
    match = pattern.search(text)
    return match.group(1).strip() if match else ""

CLASS_TEXT = extract_schedule_block(FULL_PROCESS_TEXT)

# --- New Filtering Logic ---
def filter_schedule_by_version(version: str) -> str:
    """Filters the main class schedule text to only show classes for a specific version."""
    if not version or not CLASS_TEXT:
        return CLASS_TEXT # Return the full schedule if no version is specified

    filtered_lines = []
    current_class_version = None
    for line in CLASS_TEXT.split('\n'):
        line_upper = line.upper()
        # Check for class title lines and extract version
        class_match = re.search(r'LỚP\s+\S+:\s+MOS\s+(2019|365)', line_upper)
        if class_match:
            current_class_version = class_match.group(1)
            if version in line: # Only add the class title if it matches the version
                filtered_lines.append(line)
        elif current_class_version == version and line.strip().startswith('-'): # Add indented class details
            filtered_lines.append(line)
        elif "--- LỊCH HỌC MOS HIỆN TẠI ---" in line: # Always include the header
            filtered_lines.append(line)
        elif not line.strip(): # Keep empty lines for formatting
            filtered_lines.append(line)

    if not any(version in line for line in filtered_lines):
        return f"Rất tiếc, hiện tại TinZ chưa có lớp cho phiên bản MOS {version}."

    return '\n'.join(filtered_lines)