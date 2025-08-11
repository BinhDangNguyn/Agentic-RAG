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

load_dotenv()
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
try:
    co = cohere.Client(COHERE_API_KEY)
    connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)
    print("✅ Các dịch vụ đã được khởi tạo thành công.")
except Exception as e:
    print(f"❌ Lỗi khởi tạo dịch vụ: {e}")
    exit()


def get_or_create_customer(customer_id):
    """Lấy hành trình của khách hàng từ DB hoặc tạo một mục mới."""
    conn = get_db_connection()
    if not conn: return None

    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {CUSTOMER_JOURNEY_TABLE} WHERE customer_id = %s;", (customer_id,))
            customer_data = cur.fetchone()
            if customer_data:
                columns = [desc[0] for desc in cur.description]
                return dict(zip(columns, customer_data))
            else:
                print(f"Phát hiện khách hàng mới. Đang tạo mục cho ID: {customer_id}")
                cur.execute(f"INSERT INTO {CUSTOMER_JOURNEY_TABLE} (customer_id, chat_log) VALUES (%s, %s) RETURNING *;", (customer_id, json.dumps([])))
                new_customer_data = cur.fetchone()
                conn.commit()
                columns = [desc[0] for desc in cur.description]
                return dict(zip(columns, new_customer_data))
    except psycopg2.Error as e:
        print(f"❌ Lỗi DB (lấy/tạo khách hàng): {e}")
        return None
    finally:
        if conn: conn.close()

def response_to_text(user_input):
        response = []
        response.append({"role": "user", "content": user_input})
        res = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "gemma3",
            "messages": response,
            "stream": False
        },
        )
            # Kiểm tra HTTP status code
        if res.status_code != 200:
            raise Exception(f"Yêu cầu thất bại với mã lỗi {res.status_code}: {res.text}")

        # Parse JSON phản hồi
        data = res.json()
        
        # Trích nội dung phản hồi
        if "message" in data and "content" in data["message"]:
            return data["message"]["content"]
        else:
            return "Không có nội dung phản hồi từ mô hình."
       

def get_db_connection():
    """Thiết lập kết nối đến cơ sở dữ liệu PostgreSQL."""
    try:
        return psycopg2.connect(**PG_CONFIG)
    except psycopg2.Error as e:
        print(f"❌ Lỗi kết nối tới PostgreSQL: {e}")
        return None


def append_to_chat_log(customer_id, user_message, bot_response):
    """Thêm lượt trò chuyện mới nhất vào chat_log trong DB."""
    conn = get_db_connection()
    if not conn: return

    try:
        with conn.cursor() as cur:
            new_entry = {
                "timestamp": datetime.now().isoformat(),
                "user": user_message,
                "bot": bot_response
            }
            query = f'''
            UPDATE {CUSTOMER_JOURNEY_TABLE}
            SET chat_log = chat_log || %s::jsonb
            WHERE customer_id = %s;
            '''
            cur.execute(query, (json.dumps([new_entry]), customer_id))
            conn.commit()
    except psycopg2.Error as e:
        print(f"❌ Lỗi DB (nối vào nhật ký trò chuyện): {e}")
    finally:
        if conn: conn.close()

def get_embedding(text, input_type="search_query"):
    return co.embed(texts=[text], model=EMBEDDING_MODEL, input_type=input_type).embeddings[0]

def retrieve_from_milvus(query, collection_name, top_k=3):
    """Truy xuất các đoạn văn bản có liên quan từ một collection Milvus cụ thể."""
    try:
        collection = Collection(collection_name)
        collection.load()
        query_embedding = get_embedding(query, input_type="search_query")
        search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}
        results = collection.search(
            data=[query_embedding],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            output_fields=["text"]
        )
        return [hit.entity.get("text") for hit in results[0]]
    except Exception as e:
        print(f"❌ Lỗi truy xuất Milvus từ {collection_name}: {e}")
        return []

def append_to_chat_log(customer_id, user_message, bot_response):
    """Thêm lượt trò chuyện mới nhất vào chat_log trong DB."""
    conn = get_db_connection()
    if not conn: return

    try:
        with conn.cursor() as cur:
            new_entry = {
                "timestamp": datetime.now().isoformat(),
                "user": user_message,
                "bot": bot_response
            }
            query = f'''
            UPDATE {CUSTOMER_JOURNEY_TABLE}
            SET chat_log = chat_log || %s::jsonb
            WHERE customer_id = %s;
            '''
            cur.execute(query, (json.dumps([new_entry]), customer_id))
            conn.commit()
    except psycopg2.Error as e:
        print(f"❌ Lỗi DB (nối vào nhật ký trò chuyện): {e}")
    finally:
        if conn: conn.close()

# def classify_and_update_step(customer_id, user_text):
#     """Sử dụng LLM để phân loại tin nhắn của người dùng và cập nhật DB."""
#     # if not WORKFLOW_STEPS:
#     #     print("⚠️ Không thể phân loại tin nhắn, các bước quy trình chưa được tải.")
#     #     return

#     # step_descriptions = "\n".join(f"Bước {i+1}: {step}" for i, step in enumerate(WORKFLOW_STEPS))
#     prompt = f'''
#     Bạn là một chuyên gia phân loại. Nhiệm vụ của bạn là xác định xem tin nhắn của người dùng tương ứng với bước nào trong quy trình chăm sóc khách hàng.
#     Tin nhắn của người dùng có thể không khớp hoàn toàn, nhưng bạn phải chọn một bước có khả năng nhất.

#     **Các bước trong quy trình:**
#     {classifier_intructions}

#     **Tin nhắn của người dùng:**
#     "{user_text}"

#     Dựa vào tin nhắn, người dùng đang ở bước thứ mấy (1-12)?
#     Chỉ trả lời bằng số (ví dụ: "8"). Nếu là lời chào chung hoặc không phù hợp với bước nào, hãy trả lời là "1".
#     '''
#     try:
#         response = response_to_text(prompt)
#         step_number_str = ''.join(filter(str.isdigit, response))
#         if not step_number_str:
#             print(f"⚠️ Bộ phân loại trả về phản hồi không phải là số: '{response.text}'. Mặc định là bước 1.")
#             step_number = 1
#         else:
#             step_number = int(step_number_str)

#         if 1 <= step_number <= 12:
#             column_name_map = {
#                 1: "step_1_greeting", 2: "step_2_version_interest", 3: "step_3_schedule_sent",
#                 4: "step_4_class_info_sent", 5: "step_5_promo_info_sent", 6: "step_6_class_choice",
#                 7: "step_7_subjects_registered", 8: "step_8_info_provided", 9: "step_9_deposit_explained",
#                 10: "step_10_payment_details_sent", 11: "step_11_share_proof_received", 12: "step_12_confirmation_sent"
#             }
#             column_name = column_name_map.get(step_number)

#             is_boolean = 'sent' in column_name or 'explained' in column_name
#             value_to_update = True if is_boolean else user_text

#             conn = get_db_connection()
#             if not conn: return
#             with conn.cursor() as cur:
#                 query = sql.SQL("UPDATE {} SET {} = %s WHERE customer_id = %s").format(
#                     sql.Identifier(CUSTOMER_JOURNEY_TABLE),
#                     sql.Identifier(column_name)
#                 )
#                 cur.execute(query, (value_to_update, customer_id))
#                 conn.commit()
#             print(f"✅ Đã phân loại tin nhắn là Bước {step_number}. Đã cập nhật cột '{column_name}'.")
#         else:
#             print(f"⚠️ Bộ phân loại đã trả về một số bước không hợp lệ: {step_number}")

#     except Exception as e:
#         print(f"❌ Lỗi trong quá trình phân loại/cập nhật: {e}")
#     finally:
#         if 'conn' in locals() and conn and not conn.closed: conn.close()
def clean_json_markdown(text: str) -> str:
    # Xoá dấu ```json ... ``` nếu có
    return re.sub(r"^```json\s*|```$", "", text.strip(), flags=re.IGNORECASE)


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
        res= response_to_text(prompt)
        # 👉 Làm sạch nếu LLM bọc trong ```json ... ```
        response = clean_json_markdown(res)
        # ✅ Parse JSON từ phản hồi của LLM
        print(f"🔍 Phản hồi LLM: {response}")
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

# === 1. Đọc nội dung gốc ===
with open("D:/Automation/Code/TinZ copy/Storage/Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f1:
    full_text = f1.read()
with open("D:/Automation/Code/TinZ copy/Storage/Classifier_Instruction.txt", "r", encoding="utf-8") as f2:
    classifier_intructions = f2.read()

# # === 2. Tách phần quy trình CSKH và lớp học
# split_point = full_text.index("--- LỊCH HỌC MOS HIỆN TẠI ---")
# process_text = full_text[:split_point].strip()
# class_text = full_text[split_point:].strip()

# # === 3. Tách các bước quy trình CSKH (SỬA LỖI regex look-behind)
# step_pattern = r"\d+\.\n?(.*?)(?=\n\d+\.|\Z)"  # KHÔNG dùng look-behind
# process_steps = re.findall(step_pattern, process_text, re.DOTALL)

# customer_care_steps = ''
# print("🧾 Các bước quy trình CSKH:")
# for idx, step in enumerate(process_steps, 1):
#     customer_care_steps += f"Bước {idx}:\n{step.strip()}\n\n"
#     # print(f"\nBước {idx}:\n{step.strip()}")
customer_care_steps = full_text
print(customer_care_steps)
# 2. Tạo hệ thống hướng dẫn (system prompt)
system_prompt = f"""Bạn là nhân viên chăm sóc khách hàng tại trung tâm TinZ.
Hãy trả lời khách hàng một cách rõ ràng, lịch sự, tự nhiên dựa trên thông tin hướng dẫn dưới đây:
Hãy trả lời theo đúng quy trình CSKH của TinZ, không được tự ý thêm bước nào khác.
--- QUY TRÌNH CSKH ---
{customer_care_steps}
"""

print(system_prompt)

# user_text = "Xin chào, tôi muốn biết thêm về lớp học 80A."
# prompt = f'''
#     Bạn là một chuyên gia phân loại. Nhiệm vụ của bạn là xác định xem tin nhắn của người dùng tương ứng với bước nào trong quy trình chăm sóc khách hàng.
#     Tin nhắn của người dùng có thể không khớp hoàn toàn, nhưng bạn phải chọn một bước có khả năng nhất.

#     **Các bước trong quy trình:**
#     {instruction_text}

#     **Tin nhắn của người dùng:**
#     "{user_text}"

#     Dựa vào tin nhắn, người dùng đang ở bước thứ mấy (1-12)?
#     Chỉ trả lời bằng số (ví dụ: "8"). Nếu là lời chào chung hoặc không phù hợp với bước nào, hãy trả lời là "1".
#     '''


history = [{"role": "system", "content": system_prompt}]
print("🤖 Chatbot TinZ: Gõ 'exit' để thoát\n")
customer_id = input("Nhập ID khách hàng: ")
# 4. Vòng lặp chat
while True:
    customer_state = get_or_create_customer(customer_id)
    user_input = input("👤 Bạn: ")
    if user_input.strip().lower() in ["exit", "quit"]:
        print("👋 Tạm biệt!")
        break
# Phân loại và cập nhật bước quy trình
    
    #classify_and_update_step(customer_id, user_input)
    
    if not customer_state:
        print("❌ Không thể lấy hoặc tạo khách hàng. Vui lòng thử lại sau.")
        continue

    #print(f"📝 Trạng thái khách hàng hiện tại: {customer_state}")

    history.append({"role": "user", "content": user_input})


    # # 🔍 Truy xuất context từ Milvus
    # similar_contexts = retrieve_from_milvus(user_input, collection_name=CHAT_HISTORY_COLLECTION, top_k=3)

    # # 🧠 Tạo prompt context riêng cho vòng lặp hiện tại
    # context_text = "\n---\n".join(similar_contexts) if similar_contexts else ""
    # context_prompt = dedent(f"""
    # Nếu có, hãy tham khảo các đoạn hội thoại tương tự dưới đây trước khi trả lời câu hỏi. 
    # Đặc biệt chú ý chỉ tham khảo cách dùng từ, ngữ điệu, không được sao chép nội dung, đặc biệt là thông tin cá nhân, lớp học cũ.

    # {context_text}

    # Bây giờ là cuộc trò chuyện hiện tại:
    # """) if context_text else ""

    # # ✅ Ghép `messages` tạm thời: context + history + user
    # messages = [{"role": "system", "content": system_prompt}]
    # if context_prompt:
    #     messages.append({"role": "system", "content": context_prompt})

    # messages.extend(history[1:])  # Bỏ system_prompt cũ nếu đã thêm ở trên
    # messages.append({"role": "user", "content": user_input})

    # print(history)

        # Gửi yêu cầu tới Ollama Chat API
    res = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "gemma3",
            "messages": history,
            "stream": True
        },
        stream=True
    )

    print("🤖 Bot:", end=" ", flush=True)
    assistant_reply = ""

    for line in res.iter_lines():
        if line:
            try:
                data = json.loads(line.decode("utf-8"))
                if "message" in data and "content" in data["message"]:
                    chunk = data["message"]["content"]
                    assistant_reply += chunk
                    print(chunk, end="", flush=True)
            except Exception:
                continue

    print("\n")  # Xuống dòng
    history.append({"role": "assistant", "content": assistant_reply})
    append_to_chat_log(customer_id, user_input, assistant_reply)
# res = response_to_text()
# print(res)



# # 3. Khởi tạo lịch sử hội thoại
# history = [{"role": "system", "content": system_prompt}]

# print("🤖 Chatbot TinZ – Gõ 'exit' để thoát\n")

# # 4. Vòng lặp chat
# while True:
#     user_input = input("👤 Bạn: ")
#     if user_input.strip().lower() in ["exit", "quit"]:
#         print("👋 Tạm biệt!")
#         break

#     history.append({"role": "user", "content": user_input})

#     # Gửi yêu cầu tới Ollama Chat API
#     res = requests.post(
#         "http://localhost:11434/api/chat",
#         json={
#             "model": "gemma3",
#             "messages": history,
#             "stream": True
#         },
#         stream=True
#     )

#     print("🤖 Bot:", end=" ", flush=True)
#     assistant_reply = ""

#     for line in res.iter_lines():
#         if line:
#             try:
#                 data = json.loads(line.decode("utf-8"))
#                 if "message" in data and "content" in data["message"]:
#                     chunk = data["message"]["content"]
#                     assistant_reply += chunk
#                     print(chunk, end="", flush=True)
#             except Exception:
#                 continue

#     print("\n")  # Xuống dòng
#     history.append({"role": "assistant", "content": assistant_reply})

