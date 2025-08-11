import psycopg2

def format_time(t):
    if t.minute == 0:
        return f"{t.hour}h"
    return f"{t.hour}h{str(t.minute).zfill(2)}"

def export_classes_by_version(target_version):
    conn = psycopg2.connect(
        dbname="tinz",
        user="postgres",
        password="Binh@310090",
        host="localhost",
        port="5432"
    )
    cur = conn.cursor()

    cur.execute("""
        SELECT class_id, extra_info, subject, class_date, start_time, end_time
        FROM class_schedule
        WHERE version = %s
        ORDER BY class_id, class_date, start_time
    """, (target_version,))

    rows = cur.fetchall()
    if not rows:
        return f"Không có dữ liệu cho version {target_version}"

    # Gom dữ liệu
    classes = {}
    extras = {}
    for class_id, extra_info, subject, class_date, start_time, end_time in rows:
        classes.setdefault(class_id, []).append((subject, class_date, start_time, end_time))
        extras[class_id] = extra_info

    def sort_key(cid):
        try:
            return int(cid[2:])
        except:
            return cid

    subject_order = {
        "Bài mở đầu": 0,
        "WORD": 1,
        "EXCEL": 2,
        "PPT": 3
    }

    output_lines = []
    class_ids = []

    def sort_key(cid):
        try:
            return int(cid[2:])
        except:
            return cid

    for cid in sorted(classes.keys(), key=sort_key):
        extra = extras[cid]
        class_ids.append(cid)  # Lưu lại mã lớp

        output_lines.append(f"LỚP {cid}:PHIÊN BẢN MOS {target_version} {extra}")

        sessions = sorted(
            classes[cid],
            key=lambda x: (subject_order.get(x[0], 99), x[1], x[2])
        )

        for subject, class_date, start_time, end_time in sessions:
            date_str = f"{class_date.day}/{class_date.month}/{class_date.year}"
            time_str = f"{format_time(start_time)}-{format_time(end_time)}"
            output_lines.append(
                f"  - {subject} ({subject} {cid}): {date_str} | {time_str}"
            )
        output_lines.append("")

    cur.close()
    conn.close()

    schedule_text = "\n".join(output_lines)
    class_ids_str = ", ".join(class_ids)
    return schedule_text, class_ids_str

# Ví dụ chạy:
if __name__ == "__main__":
    version = input("Nhập version cần xuất (vd: 2019): ").strip()
    schedule_text, class_ids = export_classes_by_version(version)
    print("\n--- Dữ liệu đã xuất ---",schedule_text, class_ids)
