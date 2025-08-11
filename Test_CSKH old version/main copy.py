import requests
import json
import sys
import os

# Fix for UnicodeEncodeError on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# Add the script's directory to the Python path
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
LLM_MODEL = "gemma3"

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
    all_functions = get_all_functions()
    return all_functions.get(name)

# --- Main ChatBot Class ---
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
            with open("Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f:
                base_prompt = f.read()
            return base_prompt + "\n\nQUAN TRỌNG: Bạn phải luôn luôn trả lời bằng tiếng Việt."
        except FileNotFoundError:
            print("SYSTEM: Lỗi - Không tìm thấy file Quy_trinh_CSKH_TinZ_FULL.txt.")
            return "Bạn là trợ lý chăm sóc khách hàng của TinZ. Luôn luôn trả lời bằng tiếng Việt."

    def _call_llm(self, messages):
        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={"model": LLM_MODEL, "messages": messages, "stream": False},
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return response.json().get("message", {"role": "assistant", "content": ""})
        except requests.exceptions.RequestException as e:
            print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
            return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố. Vui lòng thử lại sau."}

    def start_chat(self):
        print("--- Chatbot CSKH TinZ (LLM-Powered & Vietnamese Enforced) ---")
        # This is a simulation of a user conversation for non-interactive testing.
        simulated_user_inputs = [
            "tôi quan tâm mos 2019", # Step 0
            "LỚP 80A",             # Step 1
            "word và excel",         # Step 2
            "ok cam on",             # Step 3
            "tên tôi là Trần Văn An, email an.tran@email.com, sdt 0987654321, trường ĐH ABC, sinh ngày 1/1/2000, cccd 123456789, ở Hà Nội", # Step 4
            "ok tôi hiểu rồi",      # Step 5
            "tôi đã nhận được thông tin", # Step 6
            "tôi đã chia sẻ",       # Step 7
        ]

        while self.current_step < len(self.process_flow):
            print(f"\n--- Bước {self.current_step}: Bắt đầu ---")
            current_function_name = self.process_flow[self.current_step]
            tool_function = get_function(current_function_name)
            
            if not tool_function:
                print(f"SYSTEM: Lỗi - Không tìm thấy công cụ '{current_function_name}'.")
                break

            tool_def = self._get_tool_def(tool_function, current_function_name)
            print(f"Công cụ được chọn: {current_function_name}")

            instruction = tool_def['prompt']
            temp_messages = self.conversation_history + [{"role": "user", "content": f"(Chỉ dẫn cho bạn, trợ lý: {instruction})"}]
            
            bot_response = self._call_llm(temp_messages)
            bot_response_content = bot_response.get('content', '').strip()
            
            print(f"Bot: {bot_response_content}")
            self.conversation_history.append({"role": "assistant", "content": bot_response_content})

            if current_function_name == "confirm_registration":
                print("--- Cuộc trò chuyện kết thúc ---")
                break

            # Use simulated input instead of waiting for real input
            if self.current_step < len(simulated_user_inputs):
                user_input = simulated_user_inputs[self.current_step]
                print(f"Bạn (Mô phỏng): {user_input}")
            else:
                print("HỆ THỐNG: Hết đầu vào mô phỏng.")
                break

            self.conversation_history.append({"role": "user", "content": user_input})

            is_valid, extracted_data = self._validate_and_extract_with_llm(user_input, tool_def)

            if is_valid:
                if tool_def.get("save_value") and extracted_data:
                    self.collected_data[tool_def["save_value"]] = extracted_data
                    print(f"(HỆ THỐNG: Đã lưu {tool_def['save_value']} = {extracted_data})")
                self.current_step += 1
            else:
                print("(HỆ THỐNG: Xác thực thất bại. Dừng mô phỏng.)")
                break # Stop simulation on validation failure

        print("\n--- Dữ liệu cuối cùng đã thu thập ---")
        print(json.dumps(self.collected_data, indent=2, ensure_ascii=False))

    def _get_tool_def(self, tool_function, function_name):
        if function_name == "record_version_and_provide_schedule":
            version = self.collected_data.get("version_selected", "MOS 2019 hoặc 365")
            return tool_function(version)
        elif function_name == "record_class_choice":
            class_choice = self.collected_data.get("class_choices", "một lớp học")
            return tool_function(class_choice)
        else:
            return tool_function()

    def _validate_and_extract_with_llm(self, user_input, tool_def):
        save_key = tool_def.get("save_value")
        if not save_key:
            return True, None

        true_condition = tool_def["expected_true_answer"][0]

        validation_prompt = f"""Tôi là một bot xác thực. Người dùng cần cung cấp thông tin thỏa mãn điều kiện này: '{true_condition}'. Người dùng đã trả lời: '{user_input}'. Câu trả lời của người dùng có thỏa mãn điều kiện không? Chỉ trả lời 'Có' hoặc 'Không'."""
        validation_messages = [{"role": "system", "content": "Bạn là một bot xác thực chỉ trả lời Có hoặc Không."}, {"role": "user", "content": validation_prompt}]
        
        validation_response = self._call_llm(validation_messages)
        is_valid = "có" in validation_response.get('content', '').lower()

        if not is_valid:
            return False, None

        extraction_prompt = f"""Dựa trên câu trả lời của người dùng: '{user_input}', hãy trích xuất giá trị cụ thể cho '{save_key}'. Chỉ trả về dữ liệu đã được trích xuất."""
        extraction_messages = [{"role": "system", "content": "Bạn là một bot trích xuất dữ liệu."}, {"role": "user", "content": extraction_prompt}]

        extraction_response = self._call_llm(extraction_messages)
        extracted_data = extraction_response.get('content', '').strip()

        return True, extracted_data

if __name__ == "__main__":
    chatbot = ChatBot()
    chatbot.start_chat()
