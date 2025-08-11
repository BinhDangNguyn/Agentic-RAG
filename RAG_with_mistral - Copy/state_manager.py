import psycopg2
import json
from config import PG_CONFIG, CUSTOMER_JOURNEY_TABLE
from logger import log_bot_action

def get_db_connection():
    return psycopg2.connect(**PG_CONFIG)

def get_or_create_customer(customer_id: str) -> dict:
    """
    Retrieves a customer's journey from the database or creates a new one.
    Initializes with a default step.
    """
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {CUSTOMER_JOURNEY_TABLE} WHERE customer_id = %s", (customer_id,))
            row = cur.fetchone()
            if row:
                cols = [d[0] for d in cur.description]
                journey = dict(zip(cols, row))
                # Ensure jsonb fields are decoded
                for key in ['customer_info', 'chat_log']:
                    if key in journey and isinstance(journey[key], str):
                        journey[key] = json.loads(journey[key])
                return journey
            else:
                # Create a new record with default state
                initial_state = {
                    "current_step_key": "chao_hoi_va_xac_dinh_phien_ban_mos_quan_tam",
                    "customer_info": {},
                    "chat_log": []
                }
                cur.execute(
                    f"""INSERT INTO {CUSTOMER_JOURNEY_TABLE} (customer_id, current_step_key, customer_info, chat_log)
                         VALUES (%s, %s, %s, %s) RETURNING *;""",
                    (customer_id, initial_state["current_step_key"], json.dumps(initial_state["customer_info"]), json.dumps(initial_state["chat_log"])))
                new_row = cur.fetchone()
                cols = [d[0] for d in cur.description]
                return dict(zip(cols, new_row))

def update_customer_journey(customer_id: str, updates: dict):
    """
    Updates a customer's journey in the database.
    `updates` is a dictionary of columns to update, e.g., {'current_step_key': 'new_step'}
    """
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            set_clause = ", ".join([f"{key} = %s" for key in updates.keys()])
            values = []
            for v in updates.values():
                if isinstance(v, (dict, list)):
                    values.append(json.dumps(v))
                else:
                    values.append(v)
            
            values.append(customer_id)
            
            query = f"UPDATE {CUSTOMER_JOURNEY_TABLE} SET {set_clause} WHERE customer_id = %s"
            cur.execute(query, tuple(values))
            log_bot_action(customer_id, "journey_updated", {"updates": updates})

def append_to_chat_log(customer_id: str, user_message: str, bot_response: str):
    """Appends a new turn to the chat log."""
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            chat_entry = [{"user": user_message, "bot": bot_response}]
            cur.execute(
                f"UPDATE {CUSTOMER_JOURNEY_TABLE} SET chat_log = chat_log || %s::jsonb WHERE customer_id = %s",
                (json.dumps(chat_entry), customer_id)
            )