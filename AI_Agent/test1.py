import requests
import json

history = []

print("🤖 Ollama Chat (gõ 'exit' để thoát)\n")

while True:
    user_input = input("👤 Bạn: ")
    if user_input.strip().lower() in ["exit", "quit"]:
        print("👋 Tạm biệt!")
        break

    # Thêm message người dùng vào history
    history.append({"role": "user", "content": user_input})

    # Gửi request đến API
    res = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "gemma3",
            "messages": history,
            "stream": True
        },
        stream=True
    )

    # In phản hồi từng chữ
    print("Bot:", end=" ", flush=True)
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

    print("\n")  # Xuống dòng sau mỗi phản hồi

    # Thêm phản hồi vào history để giữ context
    history.append({"role": "assistant", "content": assistant_reply})
