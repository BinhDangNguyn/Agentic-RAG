import requests
import json
import sys
import os
import re

# --- Setup ---
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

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

# --- LLM Configuration ---
OLLAMA_API_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "qwen3:8b"  # Có thể thay bằng model khác có <think>

# --- Tool Dispatcher ---
def get_all_functions():
    return {
        "greeting_and_ask_version": greeting_and_ask_version,
        "record_version_and_provide_schedule": record_version_and_provide_schedule,
        "record_class_choice": record_class_choice,
        "give_promotion": give_promotion,
        "ask_for_customer_info": ask_for_customer_info,
        "explain_deposit": explain_deposit,
        "provide_payment_details": provide_payment_details,
        "share_project": share_project,
        "confirm_registration": confirm_registration,
    }

def get_function(name):
    return get_all_functions().get(name)


class ChatBot:
    def __init__(self):
        self.system_prompt = self._load_system_prompt()
        self.conversation_history = [{"role": "system", "content": self.system_prompt}]
        self.collected_data = {}
        self.current_step = 0
        self.process_flow = [
            "greeting_and_ask_version",
            "record_version_and_provide_schedule",
            "record_class_choice",
            "give_promotion",
            "ask_for_customer_info",
            "explain_deposit",
            "provide_payment_details",
            "share_project",
            "confirm_registration",
        ]

    def _load_system_prompt(self):
        try:
            with open("D:/Python3.10/Code/Test_CSKH/Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f:
                return f.read() + "\n\nQUAN TRỌNG: Bạn phải luôn luôn trả lời bằng tiếng Việt, bạn không được thay đổi thông tin, không được hỏi lại thông tin khách hàng đã cung cấp."
        except FileNotFoundError:
            return "Bạn là trợ lý chăm sóc khách hàng của TinZ. Luôn luôn trả lời bằng tiếng Việt, không được thay đổi thông tin, không được hỏi lại thông tin khách hàng đã cung cấp."

    # --- Hàm lọc bỏ nội dung <think> ---
    def _clean_think_content(self, content):
        """
        Nếu model trả về <think>...</think>, in riêng phần này,
        chỉ trả về phần bên ngoài để sử dụng.
        """
        match = re.search(r"<think>(.*?)</think>", content, re.DOTALL)
        if match:
            think_part = match.group(1).strip()
            print(f"\n[DEBUG - THINK PHẦN NỘI BỘ]:\n{think_part}\n")
            # Loại bỏ phần <think>...</think> khỏi content
            cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
            return cleaned
        return content

    def _call_llm(self, messages):
        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={"model": LLM_MODEL, "messages": messages, "stream": False},
                headers={"Content-Type": "application/json"})
            response.raise_for_status()
            message = response.json().get("message", {"role": "assistant", "content": ""})
            # Làm sạch phần <think>
            message["content"] = self._clean_think_content(message.get("content", ""))
            return message
        except requests.exceptions.RequestException as e:
            print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
            return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố."}

    def start_chat(self):
        print("--- Chatbot CSKH TinZ (Manual Input with Detailed Logging) ---")
        while self.current_step < len(self.process_flow):
            current_function_name = self.process_flow[self.current_step]
            print(f"\n====================\n--- Bước {self.current_step}: {current_function_name} ---\n====================")
            tool_function = get_function(current_function_name)
            tool_def = self._get_tool_def(tool_function, current_function_name)

            # Bot hỏi
            bot_response_content = self._get_llm_response(tool_def['prompt'])
            print(f"Bot: {bot_response_content}")
            self.conversation_history.append({"role": "assistant", "content": bot_response_content})

            # Nếu không có save_value -> chỉ hỏi, không trích xuất
            if tool_def.get("save_value") is None:
                if current_function_name == "confirm_registration":
                    print("--- Cuộc trò chuyện kết thúc ---")
                    break
                self.current_step += 1
                continue

            self._get_extract_and_validate(tool_def)

        print("\n--- Dữ liệu cuối cùng đã thu thập ---")
        print(json.dumps(self.collected_data, indent=2, ensure_ascii=False))

    def _get_extract_and_validate(self, tool_def):
        """
        Chỉ sử dụng input gần nhất của khách hàng để extract và validate
        """
        while True:
            user_input = input("Bạn: ")
            self.conversation_history.append({"role": "user", "content": user_input})

            # 1. Extract thông tin dựa trên input mới nhất
            extracted_data = self._extract_with_llm(tool_def)

            # 2. Validate dựa trên dữ liệu đã extract
            is_valid = self._validate_with_llm(extracted_data, tool_def)

            if is_valid and extracted_data:
                save_key = tool_def["save_value"]

                # Nếu là dữ liệu khách hàng JSON, MERGE từng trường thay vì lưu dict
                if save_key == "customer_details" and isinstance(extracted_data, dict):
                    for k, v in extracted_data.items():
                        if v:
                            self.collected_data[k] = v
                else:
                    self.collected_data[save_key] = extracted_data

                print(f"(HỆ THỐNG: Đã lưu {save_key} = {extracted_data})\n")
                self.current_step += 1
                break
            else:
                rejection_instruction = tool_def["expected_false_answer"]
                rejection_instruction_str = "\n- " + "\n- ".join(rejection_instruction)
                reprompt_content = self._get_llm_response(rejection_instruction_str)
                print(f"Bot: {reprompt_content}")
                self.conversation_history.append({"role": "assistant", "content": reprompt_content})

    def _get_llm_response(self, instruction):
        messages = self.conversation_history + [{"role": "user", "content": f"(Chỉ dẫn: {instruction})"}]
        response = self._call_llm(messages)
        return response.get('content', '').strip()

    def _extract_with_llm(self, tool_def):
        """
        Chỉ dùng input gần nhất của khách hàng để trích xuất.
        """
        save_key = tool_def["save_value"]
        user_message = self.conversation_history[-1]["content"]

        if save_key == "customer_info":
            prompt = f"""Dựa trên câu trả lời của khách hàng:
{user_message}

Hãy trích xuất và trả về thông tin khách hàng theo đúng dạng JSON với các trường sau:
{{
  "ho_ten": "",
  "email": "",
  "so_dien_thoai": "",
  "ten_truong": "",
  "ngay_sinh": "",
  "so_cccd": "",
  "dia_chi": ""
}}

Chỉ trả về JSON hợp lệ, không thêm giải thích."""
        else:
            prompt = f"""Dựa trên câu trả lời của khách hàng:
{user_message}

Hãy trích xuất giá trị cụ thể cho '{save_key}'.
Chỉ trả về dữ liệu đã được trích xuất."""

        print(f"\nDEBUG: Gửi câu lệnh trích xuất:\n{prompt}\n")
        messages = [
            {"role": "system", "content": "Bạn là một bot trích xuất dữ liệu."},
            {"role": "user", "content": prompt}
        ]
        response = self._call_llm(messages)
        extracted_data = response.get('content', '').strip()

        if save_key == "customer_details":
            try:
                data = json.loads(extracted_data)
                print(f"DEBUG: Dữ liệu JSON đã trích xuất: {data}")
                return data
            except json.JSONDecodeError:
                print("DEBUG: Không parse được JSON từ phản hồi")
                return None

        print(f"DEBUG: Dữ liệu đã trích xuất: {extracted_data}")
        return extracted_data

    def _validate_with_llm(self, extracted_data, tool_def):
        """
        Validate dựa vào dữ liệu đã extract + context collected_data
        """
        true_conditions = tool_def["expected_true_answer"]
        conditions_str = "\n- " + "\n- ".join(true_conditions)
        context_summary = f"Bối cảnh hiện tại: {json.dumps(self.collected_data, ensure_ascii=False)}."
        prompt = f"""{context_summary}
Tôi là bot xác thực. Điều kiện cần thỏa mãn:
{conditions_str}

Giá trị vừa trích xuất: '{extracted_data}'.
Giá trị này có hợp lệ không? Chỉ trả lời 'Có' hoặc 'Không'.
"""
        print(f"\nDEBUG: Gửi câu lệnh xác thực:\n{prompt}\n")
        messages = [
            {"role": "system", "content": "Bạn là một bot xác thực chỉ trả lời Có hoặc Không."},
            {"role": "user", "content": prompt}
        ]
        response = self._call_llm(messages)
        is_valid = "có" in response.get('content', '').lower()
        print(f"DEBUG: Phản hồi xác thực: {response.get('content', '')} -> Hợp lệ: {is_valid}")
        return is_valid

    def _get_tool_def(self, tool_function, function_name):
        if function_name == "record_version_and_provide_schedule":
            return tool_function(self.collected_data.get("version_selected", ""))
        elif function_name == "record_class_choice":
            return tool_function(self.collected_data.get("class_choices", ""))
        else:
            return tool_function()


if __name__ == "__main__":
    chatbot = ChatBot()
    chatbot.start_chat()
