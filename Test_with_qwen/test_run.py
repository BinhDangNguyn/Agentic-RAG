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

# Giống y hệt phần TOOLS và SYSTEM_PROMPT trong main.py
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

global_state = {}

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
"""

# Dữ liệu mô phỏng khách hàng gửi theo thứ tự
AUTO_INPUTS = [
    "hi",
    "2019",             # Bước chọn phiên bản
    "80A",                # Bước chọn lớp
    "Word",             # Môn học
    "Đặng Nguyên Bình - binh@gmail.com - 0869193719 - ĐHBKHN - 01/02/2005 - 033205002161, Hai Bà Trưng, Hà Nội", # Thông tin cá nhân
    "đồng ý",           # Đồng ý đặt cọc
    "đã chuyển khoản",  # Thanh toán xong
    "đã share",         # Đã share dự án
    "xác nhận",         # Xác nhận đăng ký
    "em cảm ơn"         # Kết thúc
]

auto_index = 0

def auto_input(prompt_text):
    """Thay thế input() bằng dữ liệu mẫu"""
    global auto_index
    if auto_index < len(AUTO_INPUTS):
        value = AUTO_INPUTS[auto_index]
        auto_index += 1
        print(f"Customer: {value}")
        return value
    else:
        return "kết thúc"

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
    start = result_content.find("{")
    end = result_content.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(result_content[start:end+1])
    except:
        return None

def handle_tool(tool_call):
    tool_name = tool_call["tool_call"]
    args = tool_call.get("args", {})

    print(f"=== DEBUG: ĐANG GỌI TOOL: {tool_name} ===")
    print(f"Args: {args}")

    func = TOOLS.get(tool_name)
    if not func:
        print("Tool không tồn tại")
        return None

    sig = inspect.signature(func)
    valid_params = sig.parameters.keys()
    filtered_args = {k: v for k, v in args.items() if k in valid_params}

    if tool_name == "finish_session":
        result = func(**global_state)
    else:
        result = func(**filtered_args) if filtered_args else func()

    if isinstance(result, dict):
        save_key = result.get("save_value")
        if save_key:
            value_to_save = args.get(save_key) or args
            global_state[save_key] = value_to_save

    return result

def run_auto_conversation():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        user_input = auto_input("Customer: ")
        messages.append({"role": "user", "content": user_input})

        response = call_llm(messages)
        content = response["message"]["content"]
        print("=== DEBUG: Raw content từ model ===")
        print(content)

        tool_call = extract_tool_call(content)
        if not tool_call:
            print("Bot:", content)
            messages.append({"role": "assistant", "content": content})
            continue

        result = handle_tool(tool_call)

        if isinstance(result, dict) and "prompt" in result:
            print("Bot:", result["prompt"])
            messages.append({"role": "assistant", "content": result["prompt"]})

        if tool_call["tool_call"] == "finish_session":
            print("Bot: Phiên CSKH kết thúc.")
            print("=== FINAL DATA ===")
            print(json.dumps(global_state, ensure_ascii=False, indent=2))
            break

if __name__ == "__main__":
    run_auto_conversation()
