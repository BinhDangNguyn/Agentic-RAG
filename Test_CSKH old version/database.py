import psycopg2
from datetime import datetime

conn = psycopg2.connect(
    dbname="tinz",
    user="postgres",
    password="Binh@310090",
    host="localhost",
    port="5432"
)
cursor = conn.cursor()

# Tạo bảng mới với ngày và giờ tách riêng
cursor.execute("""
CREATE TABLE IF NOT EXISTS class_schedule (
    id SERIAL PRIMARY KEY,
    version TEXT,
    class_id TEXT,
    extra_info TEXT,
    subject TEXT,
    class_date DATE,
    start_time TIME,
    end_time TIME
);
""")
conn.commit()

# ------------------ dữ liệu (như trước) ------------------
data = {
    
    "80B": {"version": "MOS 365 APPS", "sessions": [
        ("Bài mở đầu", "17/7/2025 | 18h-18h30"),
        ("WORD", "17/7/2025 | 18h30-20h"),
        ("WORD", "18/7/2025 | 18h30-20h"),
        ("WORD", "19/7/2025 | 18h30-20h"),
        ("EXCEL", "17/7/2025 | 20h15-21h45"),
        ("EXCEL", "18/7/2025 | 20h15-21h45"),
        ("EXCEL", "19/7/2025 | 20h15-21h45"),
        ("PPT", "21/7/2025 | 18h-20h"),
        ("PPT", "21/7/2025 | 20h-21h30"),
        ("PPT", "22/7/2025 | 18h-19h30"),
    ]},
    "80C": {"version": "MOS 2019 TV", "sessions": [
        ("Bài mở đầu", "14/7/2025 | 18h-18h30"),
        ("WORD", "14/7/2025 | 18h30-20h"),
        ("WORD", "15/7/2025 | 18h30-20h"),
        ("WORD", "16/7/2025 | 18h30-20h"),
        ("EXCEL", "14/7/2025 | 20h15-21h45"),
        ("EXCEL", "15/7/2025 | 20h15-21h45"),
        ("EXCEL", "16/7/2025 | 20h15-21h45"),
        ("PPT", "20/7/2025 | 18h-20h"),
        ("PPT", "20/7/2025 | 20h-21h30"),
        ("PPT", "21/7/2025 | 18h-19h30"),
    ]},
    "80D": {"version": "MOS 2019 TA", "sessions": [
        ("Bài mở đầu", "16/7/2025 | 18h-18h30"),
        ("WORD", "16/7/2025 | 18h30-20h"),
        ("WORD", "17/7/2025 | 18h30-20h"),
        ("WORD", "18/7/2025 | 18h30-20h"),
        ("EXCEL", "16/7/2025 | 20h15-21h45"),
        ("EXCEL", "17/7/2025 | 20h15-21h45"),
        ("EXCEL", "18/7/2025 | 20h15-21h45"),
        ("PPT", "21/7/2025 | 18h-20h"),
        ("PPT", "21/7/2025 | 20h-21h30"),
        ("PPT", "22/7/2025 | 18h-19h30"),
    ]},
}

def parse_version(version_str):
    parts = version_str.split()
    version_num = parts[1]
    extra_info = parts[-1]  # TA, TV, APPS
    return version_num, extra_info

def convert_to_time(t_str):
    """
    Chuyển '18h30' -> datetime.time(18,30)
    Chuyển '20h'   -> datetime.time(20,0)
    """
    t_str = t_str.strip().replace('h', ':')
    if t_str.endswith(':'):  # '18h-' => '18:'
        t_str = t_str[:-1]
    if ':' not in t_str:
        t_str += ':00'
    if len(t_str.split(':')) == 2:
        h, m = t_str.split(':')
        return datetime.strptime(f"{h}:{m}", "%H:%M").time()
    else:
        # trường hợp dư ký tự
        return datetime.strptime(t_str, "%H:%M").time()

def parse_date_and_times(date_time_str):
    """
    Input: '25/6/2025 | 18h30-20h'
    Output: (class_date, start_time, end_time)
    """
    date_part, time_range = date_time_str.split('|')
    date_part = date_part.strip()
    time_range = time_range.strip()

    start_str, end_str = time_range.split('-')
    start_time = convert_to_time(start_str)
    end_time = convert_to_time(end_str)

    class_date = datetime.strptime(date_part, "%d/%m/%Y").date()
    return class_date, start_time, end_time

for class_id, info in data.items():
    version_num, extra = parse_version(info["version"])
    for subject, time_str in info["sessions"]:
        class_date, start_time, end_time = parse_date_and_times(time_str)
        cursor.execute(
            "INSERT INTO class_schedule (version, class_id, extra_info, subject, class_date, start_time, end_time) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (version_num, class_id, extra, subject, class_date, start_time, end_time)
        )

conn.commit()
cursor.close()
conn.close()

print("Đã lưu dữ liệu với ngày, giờ tách riêng.")
