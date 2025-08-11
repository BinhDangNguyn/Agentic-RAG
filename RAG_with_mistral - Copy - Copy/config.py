# config.py

import os
import re

# --- Centralized Configuration ---

MILVUS_HOST = "localhost"
MILVUS_PORT = "19530"

CHAT_HISTORY_COLLECTION = "Chat_history_for_embedding"
CSKH_PROCESS_COLLECTION = "tinz_cskh_process"
CLASS_INFO_COLLECTION = "tinz_class_info"

EMBEDDING_MODEL = "embed-multilingual-v3.0"
GENERATION_MODEL = "gemini-1.5-flash"

OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "mistral:instruct"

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
    pattern = re.compile(rf"{re.escape(marker)}\n(.*?)(?:\n---\n|\Z)", re.DOTALL)
    match = pattern.search(text)
    return match.group(1).strip() if match else ""

CLASS_TEXT = extract_schedule_block(FULL_PROCESS_TEXT)

# --- New Filtering Logic ---
def filter_schedule_by_version(version: str) -> str:
    """Filters the main class schedule text to only show classes for a specific version."""
    if not version or not CLASS_TEXT:
        return CLASS_TEXT # Return the full schedule if no version is specified

    # This is a simple implementation. A more robust way would be to use structured data (e.g., JSON).
    filtered_lines = []
    # Assumes class titles are like "LỚP 80A - MOS 365"
    for line in CLASS_TEXT.split('\n'):
        # Include lines that contain the version string, or lines that are not class titles (like general info)
        if version in line or 'LỚP' not in line.upper():
            filtered_lines.append(line)

    if not any(version in line for line in filtered_lines):
        return f"Rất tiếc, hiện tại TinZ chưa có lớp cho phiên bản MOS {version}."

    return '\n'.join(filtered_lines)