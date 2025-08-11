import requests
from tools import (
    greeting_and_ask_version,
    record_version_and_provide_schedule,
    record_class_choice,
    give_promotion,
    ask_for_customer_info,
    explain_deposit,
    provide_payment_details,
    share_project,
    confirm_registration
)

# --- ĐỌC QUY TRÌNH CSKH ---
with open("D:/Python3.10/Code/agent/Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f:
    cskh_process = f.read()

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "gemma3"

def chat_with_llm(history):
    res = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": history,
            "stream": False
        },
    )
    res.raise_for_status()
    return res.json()["message"]["content"]

def run_conversation():
    # Thiết lập system prompt
    history = [
        {
            "role": "system",
            "content": f"Bạn là trợ lý CSKH của trung tâm TinZ. Dưới đây là toàn bộ quy trình CSKH, hãy tuân thủ và tự quyết định cách phản hồi phù hợp:\n\n{cskh_process}"
        }
    ]
    saved_values = {}

    # Các bước tool theo thứ tự
    tools = [
        greeting_and_ask_version(),
        record_version_and_provide_schedule("{version_selected}"),
        record_class_choice("{class_choices}"),
        give_promotion(),
        ask_for_customer_info(),
        explain_deposit(),
        provide_payment_details(),
        share_project(),
        confirm_registration()
    ]

    for step in tools:
        # Lấy prompt cho bước hiện tại
        prompt = step["prompt"]
        for key, val in saved_values.items():
            prompt = prompt.replace(f"{{{key}}}", val)

        # LLM đưa ra lời gợi ý
        history.append({"role": "user", "content": prompt})
        answer = chat_with_llm(history)
        print(f"\n🤖 LLM: {answer}")

        # Người nhập câu trả lời thật
        user_input = input("👤 Bạn: ")
        history.append({"role": "user", "content": user_input})

        # Kiểm tra câu trả lời hợp lệ
        valid = any(keyword.lower() in user_input.lower() for keyword in step["expected_true_answer"])
        if not valid:
            # Nếu sai → hỏi lại bằng expected_false_answer
            for msg in step["expected_false_answer"]:
                print(f"\n🤖 LLM (retry): {msg}")
                history.append({"role": "user", "content": msg})
                user_input = input("👤 Bạn: ")
                history.append({"role": "user", "content": user_input})

        # Lưu giá trị cho bước sau
        if step["save_value"]:
            saved_values[step["save_value"]] = user_input

    print("\n✅ Hoàn tất hội thoại!")

if __name__ == "__main__":
    try:
        run_conversation()
    except Exception as e:
        print("❌ Lỗi xảy ra:", e)
