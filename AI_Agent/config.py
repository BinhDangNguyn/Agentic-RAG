import json
import os
import psycopg2

# Build the absolute path to the secrets.json file
# This makes the script runnable from any directory
script_dir = os.path.dirname(os.path.abspath(__file__))
SECRETS_PATH = os.path.join(script_dir, 'secrets.json')

def load_secrets():
    """Loads secrets from the secrets.json file."""
    try:
        with open(SECRETS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: secrets.json not found at {SECRETS_PATH}")
        return None
    except json.JSONDecodeError:
        print(f"Error: Could not decode secrets.json. Please check its format.")
        return None

secrets = load_secrets()

# --- Gemini Configuration ---
GEMINI_API_KEY = secrets.get("gemini", {}).get("api_key") if secrets else None

# --- Ollama Configuration ---
OLLAMA_URL = secrets.get("ollama", {}).get("url") if secrets else "http://localhost:11434/api/chat"

# --- Google Credentials ---
# Assumes the google_creds.json file is in the same directory as the script
GOOGLE_CREDS_FILE = os.path.join(script_dir, 'google_creds.json')


def get_db_connection():
    """Establishes and returns a PostgreSQL database connection."""
    if not secrets:
        print("Cannot connect to database without secrets.")
        return None
        
    pg_conf = secrets.get("postgres")
    if not pg_conf:
        print("PostgreSQL configuration not found in secrets.json")
        return None

    try:
        conn = psycopg2.connect(
            dbname=pg_conf["database"],
            user=pg_conf["user"],
            password=pg_conf["password"],
            host=pg_conf["host"],
            port=pg_conf["port"]
        )
        return conn
    except psycopg2.Error as e:
        print(f"Error connecting to PostgreSQL database: {e}")
        return None
