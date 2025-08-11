"""
Centralized configuration for the RAG system.
"""
import re
# --- Milvus Configuration ---
MILVUS_HOST = "localhost"
MILVUS_PORT = "19530"

# --- Collection Names ---
CHAT_HISTORY_COLLECTION = "Chat_history_for_embedding"
CSKH_PROCESS_COLLECTION = "tinz_cskh_process"
CLASS_INFO_COLLECTION = "tinz_class_info"

# --- Model Names ---
EMBEDDING_MODEL = "embed-multilingual-v3.0"
GENERATION_MODEL = "gemini-1.5-flash" # This will be replaced by Ollama

# --- Ollama Configuration ---
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "mistral:instruct"  # This will be replaced by Ollama

# --- File Paths ---
# Use os.path.join for cross-platform compatibility
import os
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DOCUMENTS_DIR = os.path.join(PROJECT_ROOT, "Documents")
FULL_PROCESS_FILE = os.path.join(DOCUMENTS_DIR, "Quy_trinh_CSKH_TinZ_FULL.txt")
INSTRUCTION_FILE = os.path.join(DOCUMENTS_DIR, "Quy_trinh_CSKH_TinZ_FULL.txt")


# --- PostgreSQL Configuration ---
# For Embedding.py, will be loaded from .env
PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "Binh@310090",
    "dbname": "tinz"
}
PG_TABLE_NAME = "your_table"
PG_TEXT_COLUMN = "langchain_text"

# --- Table Names ---
CUSTOMER_JOURNEY_TABLE = 'customer_journey'

try:
    with open(INSTRUCTION_FILE, 'r', encoding='utf-8') as f:
        full_process_text = f.read()
    # step_pattern = r"\d+\.\s*(.*?)(?=\n\d+\.||$)"
    # WORKFLOW_STEPS = [match.strip().replace('\n', ' ') for match in re.findall(step_pattern, full_process_text, re.DOTALL)]
    # print(f"✅ Đã tải {len(WORKFLOW_STEPS)} bước quy trình.")
except Exception as e:
    print(f"❌ Lỗi khi đọc hoặc phân tích các bước quy trình: {e}")
    full_process_text = ''
def extract_schedule_block(text, marker="--- LỊCH HỌC MOS HIỆN TẠI ---"):
    pattern = re.compile(rf"{re.escape(marker)}\n(.*?)(?:\n\d+\.\s|\Z)", re.DOTALL)
    match = pattern.search(text)
    if not match:
        print(f"❌ Không tìm thấy đoạn lịch học sau '{marker}'")
        return ""
    return match.group(1).strip()

class_text = extract_schedule_block(full_process_text)

CLASS_TEXT = class_text
