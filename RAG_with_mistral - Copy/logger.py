import datetime
import os
import json

LOG_DIR = "D:/Automation/Code/RAG_with_mistral - Copy/logs"
INTERACTION_LOG_FILE = os.path.join(LOG_DIR, "interaction_log.txt")
BOT_ACTION_LOG_FILE = os.path.join(LOG_DIR, "bot_action_log.txt")
DEBUG_LOG_FILE = os.path.join(LOG_DIR, "debug_log.txt")

def _ensure_log_dir_exists():
    """Ensures the log directory exists."""
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)

def log_interaction(customer_id: str, user_message: str, bot_response: str):
    """
    Logs a single interaction (user message and bot response) to a file.
    """
    _ensure_log_dir_exists()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] Customer ID: {customer_id}\n"
    log_entry += f"  User: {user_message}\n"
    log_entry += f"  Bot: {bot_response}\n\n"

    with open(INTERACTION_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_entry)

def log_bot_action(customer_id: str, action_type: str, details: dict):
    """
    Logs internal bot actions, such as flag updates, action executions, etc.
    """
    _ensure_log_dir_exists()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = {
        "timestamp": timestamp,
        "customer_id": customer_id,
        "action_type": action_type,
        "details": details
    }
    with open(BOT_ACTION_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

def log_debug(message: str):
    """
    Logs a detailed debug message to a separate file.
    """
    _ensure_log_dir_exists()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(DEBUG_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")