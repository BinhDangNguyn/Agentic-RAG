import cohere
from pymilvus import connections, Collection
import requests, json
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "gemma3"
MILVUS_HOST = "localhost"
MILVUS_PORT = "19530"
EMBEDDING_MODEL = "embed-multilingual-v3.0"
COHERE_API_KEY = "CHWFfb3TqNCmXAqkNkIr0sk49vLNO1SnPfqmtGeD"
CHAT_HISTORY_COLLECTION = "Chat_history_for_embedding"

# connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)
# co = cohere.Client(COHERE_API_KEY)

system_prompt = f"""Bạn là nhân viên chăm sóc khách hàng tại trung tâm TinZ. Trả lời khách hàng bằng giọng văn tự nhiên, lịch sự, ngắn gọn, rõ ràng.
Bạn chỉ được dùng thông tin nội bộ sau đây để trả lời
Hãy trả lời bằng tiếng Việt
QUY TRÌNH CHĂM SÓC KHÁCH HÀNG TẠI TINZ:



1. Bước 1: Chào hỏi
Nhân viên: Chào em!

2. Bước 2: Hỏi về phiên bản học
Nhân viên: Hiện tại TinZ đang triển khai dạy Mos Miễn Phí cho 2 phiên bản Mos 2019 và Mos 365, không biết em đang quan tâm đến phiên bản nào em nhỉ?

3. Bước 3: Học viên chọn phiên bản
Học viên: Em quan tâm đến phiên bản 2019 (hoặc 365).
Nhân viên: Gửi thông tin lớp học.

4. Bước 4: Gửi thông tin lớp học
Nhân viên: Gửi chi tiết các lớp học hiện tại

--- LỊCH HỌC MOS HIỆN TẠI ---

LỚP 80A: MOS 2019 TA
  - Bài mở đầu : 25/6/2025 | 18h-18h30
  - WORD (WORD 80A): 25/6/2025 | 18h30-20h
  - WORD (WORD 80A): 26/6/2025 | 18h30-20h
  - WORD (WORD 80A): 27/6/2025 | 18h30-20h
  - EXCEL (EXCEL 80A): 25/6/2025 | 20h15-21h45
  - EXCEL (EXCEL 80A): 26/6/2025 | 20h15-21h45
  - EXCEL (EXCEL 80A): 27/6/2025 | 20h15-21h45
  - PPT (PPT 80A): 29/6/2025 | 18h-20h
  - PPT (PPT 80A): 29/6/2025 | 20h-21h30
  - PPT (PPT 80A): 30/6/2025 | 18h-19h30

LỚP 80B: MOS 365 APPS
  - Bài mở đầu : 17/7/2025 | 18h-18h30
  - WORD (WORD 80B): 17/7/2025 | 18h30-20h
  - WORD (WORD 80B): 18/7/2025 | 18h30-20h
  - WORD (WORD 80B): 19/7/2025 | 18h30-20h
  - EXCEL (EXCEL 80B): 17/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80B): 18/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80B): 19/7/2025 | 20h15-21h45
  - PPT (PPT 80B): 21/7/2025 | 18h-20h
  - PPT (PPT 80B): 21/7/2025 | 20h-21h30
  - PPT (PPT 80B): 22/7/2025 | 18h-19h30

LỚP 80C: MOS 2019 TV
  - Bài mở đầu : 14/7/2025 | 18h-18h30
  - WORD (WORD 80C): 14/7/2025 | 18h30-20h
  - WORD (WORD 80C): 15/7/2025 | 18h30-20h
  - WORD (WORD 80C): 16/7/2025 | 18h30-20h
  - EXCEL (EXCEL 80C): 14/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80C): 15/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80C): 16/7/2025 | 20h15-21h45
  - PPT (PPT 80C): 20/7/2025 | 18h-20h
  - PPT (PPT 80C): 20/7/2025 | 20h-21h30
  - PPT (PPT 80C): 21/7/2025 | 18h-19h30

LỚP 80D: MOS 2019 TA
  - Bài mở đầu : 16/7/2025 | 18h-18h30
  - WORD (WORD 80D): 16/7/2025 | 18h30-20h
  - WORD (WORD 80D): 17/7/2025 | 18h30-20h
  - WORD (WORD 80D): 18/7/2025 | 18h30-20h
  - EXCEL (EXCEL 80D): 16/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80D): 17/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80D): 18/7/2025 | 20h15-21h45
  - PPT (PPT 80D): 21/7/2025 | 18h-20h
  - PPT (PPT 80D): 21/7/2025 | 20h-21h30
  - PPT (PPT 80D): 22/7/2025 | 18h-19h30

5. Bước 5: Giới thiệu chương trình học miễn phí
Nhân viên:
Hiện tại TinZ đang triển khai dạy MOS MIỄN PHÍ cho 2 phiên bản MOS 365 và MOS 2019 bằng Tiếng Việt và Tiếng Anh
- Hình thức học là Online
- Đối tượng là Học sinh, Sinh viên và người có nhu cầu học trên cả nước
- Mục tiêu: giúp 100.000 bạn trẻ Việt Nam có chứng chỉ MOS miễn phí
- Ưu đãi thêm: giảm lệ phí thi 50k/môn, 200k/3 môn khi thi tại TinZ

6. Bước 6: Hỏi học viên chọn lớp
Nhân viên: Hiện trung tâm có các lịch học này, em muốn tham gia lớp nào nè?

7. Bước 7: Hỏi số môn đăng ký
Học viên: Em muốn học lớp 80B.
Nhân viên: Mình đăng ký mấy môn em nhỉ?

8. Bước 8: Thu thập thông tin cá nhân
Nhân viên: Cho admin xin các thông tin:
Họ và tên + Email + SĐT + Tên trường + Ngày/tháng/năm sinh + CCCD + Địa chỉ đang ở (xã + thành phố)

9. Bước 9: Học viên cung cấp thông tin và hỏi cọc
Học viên: Đây là thông tin của em...
Nhân viên:
Theo quy định, em cọc 100k/môn. Ví dụ: học 3 môn cọc 300k. Tiền này được trừ vào lệ phí thi.
Em còn được giảm thêm 200k lệ phí nếu thi qua trung tâm.

10. Bước 10: Gửi thông tin chuyển khoản
Nhân viên:
Ad gửi thông tin chuyển khoản:
- STK: 1396888686
- Ngân hàng: VPBank
- Chủ TK: CÔNG TY TNHH TIN HỌC THẾ HỆ Z VÀ GIÁO DỤC
- Nội dung chuyển khoản: CỌC + Họ tên + SĐT
Sau khi chuyển khoản, vui lòng xác nhận và gửi bill qua Page TinZ.

11. Bước 11: Học viên gửi bill + chia sẻ bài viết
Học viên: Gửi ảnh bill và xác nhận.
Nhân viên:
Em share giúp ad bài viết này: https://www.facebook.com/tinzcenter.tinhocmos/posts/pfbid02o2tas9TwtUrEEacT2qDT8L94Y7y8YBYUjkvMG4iPDudARnTQBeAqxyCUFG63nCjQl
- Share công khai
- Tag 3–5 bạn bè
- Gửi ảnh minh chứng để xác nhận đăng ký lớp học.
- Lưu ý: Share bài đúng quy định: Share công khai, gắn hatag #hocmosfreecungtinz (Nhớ giữ không xoá bài share để được gửi mail và duyệt vào nhóm lớp)
Cảm ơn em đã tin tưởng và đồng hành cùng TinZ

12. Bước 12: Xác nhận đã nhận chuyển khoản
Nhân viên:
Cảm ơn em. Trung tâm đã nhận chuyển khoản.
Trước buổi học 2–3 ngày, em sẽ nhận được mail kèm link vào nhóm lớp.
Nếu không thấy mail, nhắn tin lại Page để được hỗ trợ.
"""

def search_similar_conversations(query_text, top_k=5):
    """
    Searches for conversations in Milvus that are semantically similar to the query.

    Args:
        query_text (str): The user's question or message.
        top_k (int): The number of similar conversations to retrieve.

    Returns:
        list[str]: A list of the most similar conversation texts found.
    """
    try:
        # --- 2. Get the Collection ---
        collection = Collection(CHAT_HISTORY_COLLECTION)
        collection.load()

        # --- 3. Embed the User's Query ---
        # Use 'search_query' for user-facing queries for better performance
        embedding = co.embed(
            texts=[query_text],
            model=EMBEDDING_MODEL,
            input_type="search_query"
        ).embeddings[0]

        # --- 4. Perform the Vector Search ---
        search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}
        results = collection.search(
            data=[embedding],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            output_fields=["text"]  # We only need the original text back
        )

        # --- 5. Extract and Return Results ---
        return [hit.entity.get("text") for hit in results[0]]

    except Exception as e:
        print(f"An error occurred during the search: {e}")
        return []


history = [{"role": "system", "content": system_prompt}]
print("🤖 Chatbot CSKH TinZ (gõ 'exit' để thoát)\n")
while True:
    user_input = input("👤 Bạn: ")
    if user_input.strip().lower() in ["exit", "quit"]:
        print("👋 Tạm biệt!")
        break
    # # Gửi message mới
    # similar_conversations = search_similar_conversations(user_input)
    # similar_conversations_text = "\n".join(similar_conversations) if similar_conversations else "Không tìm thấy hội thoại tương tự."
    # print(similar_conversations)
    user_prompt = f"""
    Tin nhắn của khách hàng:
    {user_input}

"""


    history.append({"role": "user", "content": user_prompt})
    # Gọi API chat stream
    res = requests.post(
        "http://192.168.1.128:11434/api/chat",
        json={
            "model": "gemma3:12b",
            "messages": history,
            "stream": True
        },
        stream=True
    )
    # Nhận kết quả từng dòng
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

    print("\n")  # Kết thúc dòng

    # Lưu vào history
    history.append({"role": "assistant", "content": assistant_reply})