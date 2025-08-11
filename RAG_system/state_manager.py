# state_manager.py
import psycopg2
from config import PG_CONFIG, CUSTOMER_JOURNEY_TABLE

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
                return dict(zip(cols, row))
            # tạo mới nếu không tồn tại
            cur.execute(f"""
                INSERT INTO {CUSTOMER_JOURNEY_TABLE}
                (customer_id, chat_log)
                VALUES (%s, %s)
                RETURNING *
            """, (customer_id, '[]'))
            row = cur.fetchone()
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))

def update_step_flag(customer_id: str, step: str, value):
    """Cập nhật flag (cột) tương ứng trong bảng customer_journey."""
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE {CUSTOMER_JOURNEY_TABLE} "
                f"SET {step} = %s "
                f"WHERE customer_id = %s",
                (value, customer_id)
            )

def append_to_chat_log(customer_id: str, user_message: str, bot_response: str):
    """Thêm entry mới vào chat_log JSONB."""
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                UPDATE {CUSTOMER_JOURNEY_TABLE}
                SET chat_log = chat_log || %s::jsonb
                WHERE customer_id = %s
            """, (
                f'[{{"user":"{user_message}","bot":"{bot_response}"}}]',
                customer_id
            ))
