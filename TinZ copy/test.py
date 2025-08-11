import requests
import json
from pymilvus import Collection, connections
import psycopg2
import cohere
from psycopg2 import sql
import re
import os
from dotenv import load_dotenv
from datetime import datetime
from textwrap import dedent
from config import (
    MILVUS_HOST, MILVUS_PORT,
    CHAT_HISTORY_COLLECTION, CSKH_PROCESS_COLLECTION, CLASS_INFO_COLLECTION,
    EMBEDDING_MODEL, GENERATION_MODEL, PG_CONFIG, CUSTOMER_JOURNEY_TABLE,
    FULL_PROCESS_FILE
)
with open("D:/Automation/Code/TinZ copy/Storage/Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f1:
    customer_care_steps = f1.read()
with open("D:/Automation/Code/TinZ copy/Storage/Classifier_Instruction.txt", "r", encoding="utf-8") as f2:
    classifier_intructions = f2.read()

def get_db_connection():
    """Thiết lập kết nối đến cơ sở dữ liệu PostgreSQL."""
    try:
        return psycopg2.connect(**PG_CONFIG)
    except psycopg2.Error as e:
        print(f"❌ Lỗi kết nối tới PostgreSQL: {e}")
        return None
def response_to_text(user_input):
    """Gửi câu hỏi tới mô hình LLM và trả về kết quả dạng dict nếu JSON, hoặc chuỗi nếu thường."""
    messages = [{"role": "user", "content": user_input}]
    res = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "gemma3",
            "messages": messages,
            "stream": False
        },
    )

    if res.status_code != 200:
        raise Exception(f"Yêu cầu thất bại với mã lỗi {res.status_code}: {res.text}")

    data = res.json()
    content = data.get("message", {}).get("content", "")
    print("📩 LLM trả về:", repr(content))

    try:
        return json.loads(content)  # Trả về dict nếu là JSON
    except json.JSONDecodeError:
        return content  # Trả về chuỗi nếu không phải JSON

def classify_and_update_step(customer_id, user_text):
    """Dùng LLM để phân loại bước và xác định vai trò người gửi (khách hàng hoặc nhân viên), sau đó cập nhật DB."""
    prompt = f'''
    Bạn là một chuyên gia phân loại hội thoại chăm sóc khách hàng.

    Nhiệm vụ:
    - Xác định câu sau thuộc **bước nào** trong quy trình CSKH (1-12).
    - Câu này là do **khách hàng (user)** hay **nhân viên CSKH (staff)** nói.

    --- Quy trình CSKH: ---
    {customer_care_steps}

    --- Tin nhắn: ---
    "{user_text}"

    Trả lời theo định dạng JSON:
    {{
      "step": <số bước từ 1 đến 12>,
      "actor": "user" hoặc "staff"
    }}

    Nếu không xác định được, mặc định trả về:
    {{
      "step": 1,
      "actor": "user"
    }}
    '''
    try:
        response = response_to_text(prompt)

        # ✅ Parse JSON từ phản hồi của LLM
        parsed = json.loads(response)
        step = int(parsed.get("step", 1))
        actor = parsed.get("actor", "user").lower()

        if not (1 <= step <= 12):
            print(f"⚠️ Số bước không hợp lệ: {step}, mặc định chuyển về bước 1.")
            step = 1

        column_name_map = {
            1: "step_1_greeting", 2: "step_2_version_interest", 3: "step_3_schedule_sent",
            4: "step_4_class_info_sent", 5: "step_5_promo_info_sent", 6: "step_6_class_choice",
            7: "step_7_subjects_registered", 8: "step_8_info_provided", 9: "step_9_deposit_explained",
            10: "step_10_payment_details_sent", 11: "step_11_share_proof_received", 12: "step_12_confirmation_sent"
        }
        column_name = column_name_map.get(step)

        is_boolean = 'sent' in column_name or 'explained' in column_name
        value_to_update = True if is_boolean else user_text

        conn = get_db_connection()
        if not conn: return

        with conn.cursor() as cur:
            # Cập nhật cột tương ứng
            query = sql.SQL("UPDATE {} SET {} = %s WHERE customer_id = %s").format(
                sql.Identifier(CUSTOMER_JOURNEY_TABLE),
                sql.Identifier(column_name)
            )
            cur.execute(query, (value_to_update, customer_id))

            # Tuỳ chọn: log thêm actor nếu bạn có cột riêng trong DB
            # cur.execute("UPDATE ... SET actor = %s WHERE customer_id = %s", (actor, customer_id))

            conn.commit()

        print(f"✅ Đã phân loại là Bước {step} ({'Học viên' if actor == 'user' else 'Nhân viên'}). Cập nhật cột '{column_name}'.")

    except json.JSONDecodeError:
        print(f"⚠️ Phản hồi LLM không phải JSON: {response}")
    except Exception as e:
        print(f"❌ Lỗi khi phân loại/cập nhật DB: {e}")
    finally:
        if 'conn' in locals() and conn and not conn.closed:
            conn.close()


res = response_to_text("Xin chào")
print(res)