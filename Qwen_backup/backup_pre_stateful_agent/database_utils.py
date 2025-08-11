import psycopg2
import psycopg2.extras
import json
from contextlib import contextmanager

@contextmanager
def get_db_connection():
    """Tạo và quản lý một kết nối đến cơ sở dữ liệu PostgreSQL."""
    conn = psycopg2.connect(
        dbname="tinz",
        user="postgres",
        password="Binh@310090",
        host="localhost",
        port="5432"
    )
    try:
        yield conn
    finally:
        conn.close()

def setup_database():
    """Tạo và cập nhật các bảng cần thiết trong CSDL."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            # --- Tạo các bảng nếu chưa tồn tại ---
            cur.execute("""
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id SERIAL PRIMARY KEY,
                    customer_id VARCHAR(255) NOT NULL,
                    start_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS chat_messages (
                    message_id SERIAL PRIMARY KEY,
                    session_id INTEGER NOT NULL REFERENCES chat_sessions(session_id),
                    role VARCHAR(50) NOT NULL,
                    content TEXT,
                    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS registrations (
                    registration_id SERIAL PRIMARY KEY,
                    session_id INTEGER NOT NULL REFERENCES chat_sessions(session_id),
                    full_name VARCHAR(255), email VARCHAR(255), phone_number VARCHAR(50),
                    school TEXT, dob VARCHAR(100), id_number VARCHAR(100), address TEXT,
                    mos_version VARCHAR(50), class_id VARCHAR(50), subjects TEXT[],
                    registration_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # --- Thêm các cột state vào chat_sessions nếu chưa có ---
            cur.execute("ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS last_updated TIMESTAMP WITH TIME ZONE;")
            cur.execute("ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS current_state JSONB;")
            
            conn.commit()
    print("Database setup complete. Tables are ready.")

def create_chat_session(customer_id: str) -> int:
    """Tạo một phiên chat mới, khởi tạo state và trả về session_id."""
    initial_state = {
        "current_step": "greeting",
        "collected_data": {},
        "last_tool_called": None,
        "error_count": 0
    }
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO chat_sessions (customer_id, current_state, last_updated) VALUES (%s, %s, CURRENT_TIMESTAMP) RETURNING session_id;",
                (customer_id, json.dumps(initial_state))
            )
            session_id = cur.fetchone()[0]
            conn.commit()
            print(f"Created new chat session with ID: {session_id} for customer: {customer_id}")
            return session_id

def log_message(session_id: int, role: str, content: str):
    """Ghi lại một tin nhắn vào CSDL và cập nhật timestamp của session."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO chat_messages (session_id, role, content) VALUES (%s, %s, %s);",
                (session_id, role, content)
            )
            cur.execute(
                "UPDATE chat_sessions SET last_updated = CURRENT_TIMESTAMP WHERE session_id = %s;",
                (session_id,)
            )
            conn.commit()

def get_session_state(session_id: int) -> dict:
    """Lấy state hiện tại của session từ CSDL."""
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("SELECT current_state FROM chat_sessions WHERE session_id = %s;", (session_id,))
            result = cur.fetchone()
            return result['current_state'] if result else {}

def get_chat_history(session_id: int) -> list:
    """Lấy lịch sử chat của một session từ CSDL."""
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute(
                "SELECT role, content FROM chat_messages WHERE session_id = %s ORDER BY timestamp ASC;", 
                (session_id,)
            )
            # Chuyển đổi kết quả thành định dạng list of dicts mà LLM mong đợi
            history = [dict(row) for row in cur.fetchall()]
            return history

def update_session_state(session_id: int, new_state: dict):
    """Cập nhật state của session trong CSDL."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE chat_sessions SET current_state = %s, last_updated = CURRENT_TIMESTAMP WHERE session_id = %s;",
                (json.dumps(new_state), session_id)
            )
            conn.commit()

def save_registration(session_id: int, **kwargs):
    # (Giữ nguyên không đổi)
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            query = """
                INSERT INTO registrations (
                    session_id, full_name, email, phone_number, school, dob, 
                    id_number, address, mos_version, class_id, subjects
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            values = (
                session_id,
                kwargs.get('full_name'), kwargs.get('email'), kwargs.get('phone_number'),
                kwargs.get('school'), kwargs.get('dob'), kwargs.get('id_number'),
                kwargs.get('address'), kwargs.get('mos_version'), kwargs.get('class_id'),
                kwargs.get('subjects')
            )
            cur.execute(query, values)
            conn.commit()
    print(f"Registration data for session {session_id} saved successfully.")

def format_time(t):
    # (Giữ nguyên không đổi)
    if t.minute == 0: return f"{t.hour}h"
    return f"{t.hour}h{str(t.minute).zfill(2)}"

def export_classes_by_version(target_version):
    # (Giữ nguyên không đổi)
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version, class_id FROM class_schedule ORDER BY version, class_id;")
            version_class_map = {}
            for version, class_id in cur.fetchall():
                if version not in version_class_map: version_class_map[version] = []
                if class_id not in version_class_map[version]: version_class_map[version].append(class_id)
            class_ids_output_lines = []
            for ver, class_ids in sorted(version_class_map.items()):
                sorted_ids = sorted(class_ids, key=lambda c: int(c[2:]) if c[2:].isdigit() else c)
                class_ids_output_lines.append(f"Các lớp phiên bản {ver}: {', '.join(sorted_ids)}")
            all_class_ids_str = "\n".join(class_ids_output_lines)
            cur.execute("SELECT class_id, extra_info, subject, class_date, start_time, end_time FROM class_schedule WHERE version = %s ORDER BY class_id, class_date, start_time", (target_version,))
            rows = cur.fetchall()
            if not rows: return f"Không có dữ liệu cho version {target_version}", all_class_ids_str
            classes = {}
            extras = {}
            for class_id, extra_info, subject, class_date, start_time, end_time in rows:
                classes.setdefault(class_id, []).append((subject, class_date, start_time, end_time))
                extras[class_id] = extra_info
            subject_order = {"Bài mở đầu": 0, "WORD": 1, "EXCEL": 2, "PPT": 3}
            output_lines = []
            for cid in sorted(classes.keys(), key=lambda c: int(c[2:]) if c[2:].isdigit() else c):
                extra = extras[cid]
                output_lines.append(f"LỚP {cid}:PHIÊN BẢN MOS {target_version} {extra}")
                sessions = sorted(classes[cid], key=lambda x: (subject_order.get(x[0], 99), x[1], x[2]))
                for subject, class_date, start_time, end_time in sessions:
                    date_str = f"{class_date.day}/{class_date.month}/{class_date.year}"
                    time_str = f"{format_time(start_time)}-{format_time(end_time)}"
                    output_lines.append(f"  - {subject} ({subject} {cid}): {date_str} | {time_str}")
                output_lines.append("")
            schedule_text = "\n".join(output_lines)
            return schedule_text, all_class_ids_str
        
if __name__ == "__main__":
    version = input("Nhập phiên bản MOS cần xuất lịch học (2019/365): ").strip()
    schedule_text, all_class_ids_str = export_classes_by_version(version)
    print(f"Lịch học cho phiên bản {version}:\n{schedule_text}")