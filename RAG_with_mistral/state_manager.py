# state_manager.py
import psycopg2
import json
from config import PG_CONFIG, CUSTOMER_JOURNEY_TABLE
from logger import log_bot_action

def get_db_connection():
    return psycopg2.connect(**PG_CONFIG)

def get_or_create_customer(customer_id: str) -> dict:
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                SELECT * FROM {CUSTOMER_JOURNEY_TABLE}
                WHERE customer_id = %s
            """, (customer_id,))
            row = cur.fetchone()
            if row:
                cols = [d[0] for d in cur.description]
                journey = dict(zip(cols, row))
                # Decode JSONB columns
                if 'customer_info' in journey and isinstance(journey['customer_info'], str):
                    try:
                        journey['customer_info'] = json.loads(journey['customer_info'])
                    except json.JSONDecodeError:
                        journey['customer_info'] = {} # Or handle error appropriately
                if 'chat_log' in journey and isinstance(journey['chat_log'], str):
                    try:
                        journey['chat_log'] = json.loads(journey['chat_log'])
                    except json.JSONDecodeError:
                        journey['chat_log'] = [] # Or handle error appropriately
                return journey
            # tạo mới nếu không tồn tại, khởi tạo các cột JSONB
            cur.execute(f"""
                INSERT INTO {CUSTOMER_JOURNEY_TABLE}
                (customer_id, chat_log, customer_info)
                VALUES (%s, %s, %s)
                RETURNING *
            """, (customer_id, '[]', '{}'))
            row = cur.fetchone()
            cols = [d[0] for d in cur.description]
            journey = dict(zip(cols, row))
            # Ensure JSONB columns are correctly typed on creation as well
            journey['chat_log'] = []
            journey['customer_info'] = {}
            return journey

def update_step_flag(customer_id: str, step: str, value):
    """Cập nhật flag (cột) tương ứng trong bảng customer_journey.
    Value có thể là string (cho VARCHAR) hoặc dict/list (cho JSONB)."""
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            # Check if the value needs to be converted to JSON string
            if isinstance(value, (dict, list)):
                value_to_set = json.dumps(value)
            else:
                value_to_set = value

            cur.execute(
                f"UPDATE {CUSTOMER_JOURNEY_TABLE} "
                f"SET {step} = %s "
                f"WHERE customer_id = %s",
                (value_to_set, customer_id)
            )
            log_bot_action(customer_id, "flag_updated", {"flag_name": step, "new_value": value})

def append_to_chat_log(customer_id: str, user_message: str, bot_response: str):
    """Thêm entry mới vào chat_log JSONB."""
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            chat_entry = [{"user": user_message, "bot": bot_response}]
            cur.execute(f"""
                UPDATE {CUSTOMER_JOURNEY_TABLE}
                SET chat_log = chat_log || %s::jsonb
                WHERE customer_id = %s
            """, (
                json.dumps(chat_entry),
                customer_id
            ))
