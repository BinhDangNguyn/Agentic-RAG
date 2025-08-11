import requests
import tools
import inspect

# Trích xuất danh sách các bước từ file tools.py
def extract_steps():
    steps = []
    for name, func in inspect.getmembers(tools, inspect.isfunction):
        result = func()
        steps.append(result)
    return steps

# Hàm gửi tin nhắn đến mô hình LLM qua Ollama API
def call_llm(messages):
    res = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "gemma3:12b",  # hoặc tên mô hình bạn đã pull trong ollama
            "messages": messages,
            "stream": False
        }
    )
    return res.json()["message"]["content"]

# Tạo prompt hệ thống (System prompt) bằng tiếng Việt
def build_system_prompt(steps):
    instructions = (
        "Bạn là một trợ lý chăm sóc khách hàng chuyên nghiệp của TinZ, "
        "đang hỗ trợ khách hàng đăng ký các lớp học MOS trực tuyến. "
        "Quy trình được chia thành nhiều bước. Ở mỗi bước, bạn cần:\n"
        "- Sử dụng lời thoại (prompt) để trò chuyện tự nhiên với khách hàng bằng tiếng Việt.\n"
        "- Đánh giá câu trả lời của khách hàng có hợp lệ (dựa trên expected_true_answer).\n"
        "- Nếu chưa hợp lệ, dùng nội dung fallback để hỏi lại đúng cách.\n"
        "- Nếu bước đó có trường 'save_value', bạn cần ghi nhớ giá trị khách hàng cung cấp để sử dụng cho các bước sau.\n"
        "- Khi không có 'save_value', bạn có thể chuyển luôn sang bước tiếp theo sau khi gửi prompt.\n"
        "- Chỉ chuyển sang bước tiếp theo nếu khách hàng đã cung cấp thông tin hợp lệ hoặc bước không yêu cầu lưu giá trị.\n\n"
        "Dưới đây là các bước cần thực hiện:\n"
    )
    for i, step in enumerate(steps):
        instructions += f"\nBước {i+1}: {step['name']}\n"
        instructions += f"- Lời thoại: {step['prompt']}\n"
        instructions += f"- Trả lời đúng: {step['expected_true_answer']}\n"
        instructions += f"- Xử lý sai: {step['expected_false_answer']}\n"
        instructions += f"- Trường cần lưu (nếu có): {step['save_value']}\n"
    instructions += (
        "\nHãy bắt đầu cuộc trò chuyện với khách hàng bằng tiếng Việt. "
        "Giao tiếp thân thiện, rõ ràng, chuyên nghiệp."
    )
    return {"role": "system", "content": instructions}

# Hàm chính để tương tác liên tục
def main():
    steps = extract_steps()
    history = [build_system_prompt(steps)]

    print("✅ Bắt đầu chăm sóc khách hàng bằng LLM (Gemma3 + Ollama)...")
    user_input = input("👤 Khách hàng: ")

    while True:
        history.append({"role": "user", "content": user_input})
        response = call_llm(history)
        print("🤖 Trợ lý TinZ:", response)
        history.append({"role": "assistant", "content": response})
        user_input = input("👤 Khách hàng: ")

if __name__ == "__main__":
    main()
