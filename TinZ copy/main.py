from pymilvus import Collection, connections
from sentence_transformers import SentenceTransformer
import requests
import json

# Kết nối Milvus
connections.connect(alias="default", host="100.107.93.75", port="19530")
collection = Collection("TinZz")
collection.load()

# Load embedding model
embedder = SentenceTransformer("intfloat/e5-large-v2")

def search_context(query: str, top_k=3) -> str:
    vector = embedder.encode(query).tolist()
    results = collection.search(
        data=[vector],
        anns_field="langchain_vector",
        param={"metric_type": "L2", "params": {"nprobe": 10}},
        limit=top_k,
        output_fields=["langchain_text"]
    )
    return "\n".join(hit.entity.get("langchain_text") for hit in results[0])

# Lịch sử hội thoại
history = []

print("🤖 Chatbot CSKH TinZ (gõ 'exit' để thoát)\n")

while True:
    user_input = input("👤 Bạn: ")
    if user_input.strip().lower() in ["exit", "quit"]:
        print("👋 Tạm biệt!")
        break

    # Tìm context từ Milvus
    context = search_context(user_input)
    
    # Tạo system prompt duy nhất ở đầu (chỉ thêm 1 lần)
    if not history or history[0].get("role") != "system":
        system_prompt = f"""Bạn là nhân viên chăm sóc khách hàng tại trung tâm TinZ. Trả lời khách hàng bằng giọng văn tự nhiên, lịch sự, ngắn gọn, rõ ràng.
Bạn chỉ được dùng thông tin nội bộ sau đây để trả lời, nếu không đủ thông tin thì hãy hướng khách liên hệ page:

--- THÔNG TIN NỘI BỘ ---
{context}
"""
        history.insert(0, {"role": "system", "content": system_prompt})
    else:
        # Nếu system prompt đã có, chỉ cập nhật context
        history[0]["content"] = f"""Bạn là nhân viên chăm sóc khách hàng tại trung tâm TinZ. Trả lời khách hàng bằng giọng văn tự nhiên, lịch sự, ngắn gọn, rõ ràng.
Bạn chỉ được dùng thông tin nội bộ sau đây để trả lời, nếu không đủ thông tin thì hãy hướng khách liên hệ page:

--- THÔNG TIN NỘI BỘ ---
{context}
"""

    # Gửi message mới
    history.append({"role": "user", "content": user_input})

    # Gọi API chat stream
    res = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "gemma3",
            "messages": history,
            "stream": True
        },
        stream=True
    )
    print(history)  # In system prompt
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
