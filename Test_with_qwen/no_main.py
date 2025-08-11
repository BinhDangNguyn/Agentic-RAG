import json
import requests
import inspect
from tools import (
    greeting_and_ask_version,
    record_version_and_provide_schedule,
    record_class_choice,
    give_promotion,
    ask_for_customer_info,
    explain_deposit,
    provide_payment_details,
    share_project,
    confirm_registration,
    finish_session,
)

# Ánh xạ tên tool sang hàm
TOOLS = {
    "greeting_and_ask_version": greeting_and_ask_version,
    "record_version_and_provide_schedule": record_version_and_provide_schedule,
    "record_class_choice": record_class_choice,
    "give_promotion": give_promotion,
    "ask_for_customer_info": ask_for_customer_info,
    "explain_deposit": explain_deposit,
    "provide_payment_details": provide_payment_details,
    "share_project": share_project,
    "confirm_registration": confirm_registration,
    "finish_session": finish_session,
}

# State lưu thông tin hội thoại
global_state = {}

# System prompt
SYSTEM_PROMPT = open(
    "D:/Python3.10/Code/Test_with_qwen/CSKH.txt",
    "r",
    encoding="utf-8"
).read() + """

QUAN TRỌNG:
- Khi gọi tool, phải trả về JSON với các trường:
  {
    "tool_call": "<tên_tool>",
    "args": { <các tham số cần thiết nếu có> },
    "prompt": "<câu trả lời cho khách>"
  }
- Nếu tool không có tham số, args = {}.
- Nếu tool cần tham số (ví dụ record_version_and_provide_schedule cần 'version'),
  bạn bắt buộc phải cung cấp args.version từ dữ liệu đã lưu trước đó.
"""

# Hàm gọi LLM từ Ollama
def call_llm(messages):
    payload = {
        "model": "qwen3:8b",
        "messages": messages,
        "stream": False
    }
    url = "http://localhost:11434/api/chat"
    response = requests.post(url, json=payload)
    response.raise_for_status()
    return response.json()

def extract_tool_call(result_content):
    """Tìm đoạn JSON trong content (bỏ qua phần <think>)"""
    start = result_content.find("{")
    end = result_content.rfind("}")

    if start == -1 or end == -1 or end <= start:
        print("=== DEBUG: Không tìm thấy JSON trong nội dung ===")
        print(result_content)
        return None

    json_part = result_content[start:end+1]
    try:
        return json.loads(json_part)
    except json.JSONDecodeError as e:
        print("=== DEBUG: JSONDecodeError ===")
        print("Nội dung JSON:", json_part)
        print("Lỗi:", e)
        return None

def handle_tool(tool_call):
    tool_name = tool_call["tool_call"]
    args = tool_call.get("args", {})

    print(f"=== DEBUG: ĐANG GỌI TOOL: {tool_name} ===")
    print(f"Args nhận được: {args}")

    func = TOOLS.get(tool_name)
    if not func:
        print(f"Tool {tool_name} không tồn tại")
        return None

    # Kiểm tra tham số của tool
    sig = inspect.signature(func)
    valid_params = sig.parameters.keys()
    filtered_args = {k: v for k, v in args.items() if k in valid_params}

    print(f"--- DEBUG: Tham số thực sự dùng cho hàm {tool_name}: {filtered_args}")

    # Nếu là tool finish_session thì truyền toàn bộ global_state
    if tool_name == "finish_session":
        print("=== DEBUG: ĐÃ HOÀN TẤT ĐĂNG KÝ, GỌI finish_session ===")
        result = func(**global_state)
    else:
        # Gọi tool
        result = func(**filtered_args) if filtered_args else func()

    # Debug kết quả trả về từ tool
    print("--- DEBUG: Kết quả trả về từ tool ---")
    if isinstance(result, dict):
        for k, v in result.items():
            print(f"{k}: {v}")
    else:
        print(result)

    # Lưu state nếu tool có save_value
    if isinstance(result, dict):
        save_key = result.get("save_value")
        if save_key:
            value_to_save = None
            if save_key in args:
                value_to_save = args[save_key]
            elif args:
                value_to_save = args
            if value_to_save is not None:
                global_state[save_key] = value_to_save
                print(f"=== DEBUG: Đã lưu state [{save_key}] = {value_to_save}")
            else:
                print(f"=== DEBUG: Không có dữ liệu để lưu cho {save_key}")

    return result

def handle_conversation():
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    while True:
        user_input = input("Customer: ")
        messages.append({"role": "user", "content": user_input})

        # Gọi model
        response = call_llm(messages)
        model_message = response["message"]
        content = model_message["content"]

        print("=== DEBUG: Raw content từ model ===")
        print(content)

        tool_call = extract_tool_call(content)

        if not tool_call:
            # Model không trả về tool_call
            print("Bot:", content)
            messages.append({"role": "assistant", "content": content})
            continue

        # Gọi tool
        result = handle_tool(tool_call)

        # In ra prompt nếu có
        if isinstance(result, dict) and "prompt" in result:
            print("Bot:", result["prompt"])
            messages.append({
                "role": "assistant",
                "content": result["prompt"]
            })

        # Nếu tool là finish_session thì kết thúc hội thoại
        if tool_call["tool_call"] == "finish_session":
            print("Bot: Phiên CSKH kết thúc.")
            print("=== DEBUG: Final Data ===")
            print(json.dumps(global_state, ensure_ascii=False, indent=2))
            break

if __name__ == "__main__":
    handle_conversation()
