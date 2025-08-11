"""
Centralized configuration for the RAG system.
"""

# --- Milvus Configuration ---
MILVUS_HOST = "localhost"
MILVUS_PORT = "19530"

# --- Collection Names ---
CHAT_HISTORY_COLLECTION = "Chat_history_for_embedding"
CSKH_PROCESS_COLLECTION = "tinz_cskh_process"
CLASS_INFO_COLLECTION = "tinz_class_info"

# --- Model Names ---
EMBEDDING_MODEL = "embed-multilingual-v3.0"
GENERATION_MODEL = "gemini-1.5-flash"

# --- File Paths ---
# Use os.path.join for cross-platform compatibility
import os
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DOCUMENTS_DIR = os.path.join(PROJECT_ROOT, "Documents")
FULL_PROCESS_FILE = os.path.join(DOCUMENTS_DIR, "Quy_trinh_CSKH_TinZ_FULL.txt")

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
