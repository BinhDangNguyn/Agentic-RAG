import psycopg2
from datetime import datetime

def convert_to_time(t_str):
    t_str = t_str.strip().replace('h', ':')
    if t_str.endswith(':'):
        t_str = t_str[:-1]
    if ':' not in t_str:
        t_str += ':00'
    h, m = t_str.split(':')
    return datetime.strptime(f"{h}:{m}", "%H:%M").time()

# Hàm thêm dữ liệu bằng nhập tay
def add_schedule_interactively():
    # Kết nối tới DB
    conn = psycopg2.connect(
        dbname="tinz",
        user="postgres",
        password="Binh@310090",
        host="localhost",
        port="5432"
    )
    cursor = conn.cursor()

    print("=== Nhập dữ liệu lịch học mới ===")
    version = input("Nhập version (2019/365): ").strip()
    class_id = input("Nhập class_id (vd: 80E): ").strip()
    extra_info = input("Nhập extra_info (TA/TV/APPS): ").strip().upper()
    subject = input("Nhập môn học (vd: WORD, EXCEL, Bài mở đầu): ").strip()

    # Nhập ngày
    date_str = input("Nhập ngày (dd/mm/yyyy): ").strip()
    class_date = datetime.strptime(date_str, "%d/%m/%Y").date()

    # Nhập giờ bắt đầu
    start_str = input("Nhập giờ bắt đầu (vd: 18h30 hoặc 18:30): ").strip()
    start_time = convert_to_time(start_str)

    # Nhập giờ kết thúc
    end_str = input("Nhập giờ kết thúc (vd: 20h): ").strip()
    end_time = convert_to_time(end_str)

    # Thực hiện INSERT
    cursor.execute("""
        INSERT INTO class_schedule
        (version, class_id, extra_info, subject, class_date, start_time, end_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (version, class_id, extra_info, subject, class_date, start_time, end_time))

    conn.commit()
    cursor.close()
    conn.close()
    print("Đã thêm dữ liệu thành công!")

# Gọi hàm nếu muốn chạy nhập tay
if __name__ == "__main__":
    add_schedule_interactively()
