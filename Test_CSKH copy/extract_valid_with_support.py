import requests
import json
import sys
import os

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
    return get_all_functions().get(name)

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
        self.step_conversation = []

    def _load_system_prompt(self):
        try:
            with open("D:/Python3.10/Code/Test_CSKH/Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f:
                return f.read() + "\n\nQUAN TRỌNG: Bạn phải luôn luôn trả lời bằng tiếng Việt, bạn không được thay đổi thông tin, không được hỏi lại thông tin khách hàng đã cung cấp."
        except FileNotFoundError:
            return "Bạn là trợ lý chăm sóc khách hàng của TinZ. Luôn luôn trả lời bằng tiếng Việt, không được thay đổi thông tin, không được hỏi lại thông tin khách hàng đã cung cấp."

    def _call_llm(self, messages):
        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={"model": LLM_MODEL, "messages": messages, "stream": False},
                headers={"Content-Type": "application/json"})
            response.raise_for_status()
            return response.json().get("message", {"role": "assistant", "content": ""})
        except requests.exceptions.RequestException as e:
            print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
            return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố."}

    def start_chat(self):
        print("--- Chatbot CSKH TinZ (Manual Input with Detailed Logging) ---")
        while self.current_step < len(self.process_flow):
            self.step_conversation = []  # Reset log khi bắt đầu bước mới
            current_function_name = self.process_flow[self.current_step]
            print(f"\n====================")
            print(f"--- Bước {self.current_step}: {current_function_name} ---")
            print(f"====================")

            tool_function = get_function(current_function_name)
            tool_def = self._get_tool_def(tool_function, current_function_name)

            print(f"DEBUG: Tool definition -> {json.dumps(tool_def, indent=2, ensure_ascii=False)}")

            # Bot hỏi
            bot_response_content = self._get_llm_response(tool_def['prompt'])
            print(f"Bot: {bot_response_content}")
            self.conversation_history.append({"role": "assistant", "content": bot_response_content})

            if tool_def.get("save_value") is None:
                if current_function_name == "confirm_registration":
                    print("--- Cuộc trò chuyện kết thúc ---")
                    break
                self.current_step += 1
                continue
            
            self._get_extract_and_validate(tool_def)

        print("\n--- Dữ liệu cuối cùng đã thu thập ---")
        print(json.dumps(self.collected_data, indent=2, ensure_ascii=False))

    def _normalize_input_with_llm(self, user_input, tool_def):
        valid_values = tool_def.get("valid_values", [])
        print(f"DEBUG: Valid values for normalization: {valid_values}")
        if not valid_values:
            print("DEBUG: Không có valid_values -> bỏ qua normalize")
            return {"status": "raw", "value": user_input}

        conversation_str = "\n".join([f"{m['role']}: {m['content']}" for m in self.step_conversation])

        prompt = f"""
    Bạn là bot chuẩn hóa dữ liệu.
    Danh sách giá trị hợp lệ: {valid_values}
    Hội thoại:
    {conversation_str}

    Khách hàng vừa nhập: "{user_input}"

    Hãy quyết định:
    - Nếu chắc chắn đây là một lỗi đánh máy (ví dụ 366 -> 365) thì trả về "normalized"
    - Nếu cần hỏi lại thì trả về "confirm"
    - Nếu giá trị hợp lệ thì trả về "raw"

    Chỉ trả về JSON với cấu trúc:
    {{"status": "...", "value": "..."}}"""

        print(f"\nDEBUG [NORMALIZE]: Prompt gửi LLM:\n{prompt}\n")

        messages = [
            {"role": "system", "content": "Bạn là bot chuẩn hóa dữ liệu, chỉ trả về JSON."},
            {"role": "user", "content": prompt}
        ]
        response = self._call_llm(messages)
        text = response.get('content', '').strip()
        print(f"DEBUG [NORMALIZE]: Raw result từ LLM: {text}")

        # Loại bỏ code fence nếu có
        if text.startswith("```"):
            text = text.strip('`').strip()
            # Nếu bắt đầu bằng json thì bỏ dòng đầu tiên
            if text.lower().startswith("json"):
                text = text[4:].strip()

        try:
            parsed = json.loads(text)
            print(f"DEBUG [NORMALIZE]: JSON parse OK -> {parsed}")
            return parsed
        except json.JSONDecodeError:
            print("DEBUG [NORMALIZE]: Không parse được JSON, trả về raw input")
            return {"status": "raw", "value": user_input}


        
    def _get_extract_and_validate(self, tool_def):
        """
        Luồng mới:
        1. Chuẩn hóa input với LLM (nếu cần)
        2. Nếu cần confirm, hỏi xác nhận một lần
        3. Extract dữ liệu
        4. Validate dựa trên dữ liệu đã extract
        """
        pending_confirm = None  # để lưu giá trị cần confirm

        while True:
            # Nếu đang chờ confirm thì không cần hỏi input mới
            if pending_confirm:
                user_input = input("Bạn: ")
                print(f"DEBUG: Xác nhận từ người dùng -> {user_input}")

                # Kiểm tra khách hàng đồng ý
                if user_input.strip().lower() in ["đúng", "dung", "ok", "chính xác", "đúng rồi", "phải"]:
                    user_input = pending_confirm  # sử dụng giá trị đã gợi ý
                    self.conversation_history.append({"role": "user", "content": f"(Đã xác nhận: {user_input})"})
                    self.step_conversation.append({"role": "user", "content": f"(Đã xác nhận: {user_input})"})
                    print(f"(HỆ THỐNG: Sử dụng giá trị đã confirm '{user_input}')")
                    pending_confirm = None  # reset
                else:
                    print("Bot: Bạn vui lòng nhập lại giúp mình nhé!")
                    pending_confirm = None
                    continue  # quay lại vòng lặp

            else:
                # Nhận input từ người dùng
                user_input = input("Bạn: ")
                print(f"DEBUG: Nhận input từ người dùng -> {user_input}")
                self.conversation_history.append({"role": "user", "content": user_input})
                self.step_conversation.append({"role": "user", "content": user_input})

                # Bước 1: Normalize input
                print(f"DEBUG: Valid values for normalization: {tool_def.get('valid_values', [])}")
                norm_result = self._normalize_input_with_llm(user_input, tool_def)
                print(f"DEBUG: Kết quả normalize -> {norm_result}")

                # Xử lý normalized / confirm
                if norm_result["status"] == "normalized":
                    user_input = norm_result["value"]
                    self.step_conversation[-1]["content"] = user_input
                    print(f"(HỆ THỐNG: Đã tự động chuẩn hóa input thành '{user_input}')")

                elif norm_result["status"] == "confirm":
                    # Hỏi lại xác nhận
                    pending_confirm = norm_result["value"]
                    confirm_msg = f"Mình hiểu ý bạn là '{pending_confirm}', đúng không?"
                    print(f"Bot: {confirm_msg}")
                    self.conversation_history.append({"role": "assistant", "content": confirm_msg})
                    continue

                # Nếu raw thì giữ nguyên

            # Bước 2: Extract dữ liệu từ LLM
            extracted_data = self._extract_with_llm(tool_def)
            print(f"DEBUG: Dữ liệu trích xuất -> {extracted_data}")

            # Bước 3: Validate dựa trên dữ liệu đã extract
            is_valid = self._validate_with_llm(extracted_data, tool_def)
            print(f"DEBUG: Kết quả validate -> {is_valid}")

            # Nếu dữ liệu hợp lệ thì lưu và chuyển bước
            if is_valid and extracted_data:
                save_key = tool_def["save_value"]

                # Nếu là dữ liệu khách hàng JSON, merge trực tiếp vào collected_data
                if save_key == "customer_details" and isinstance(extracted_data, dict):
                    self.collected_data.update(extracted_data)
                else:
                    self.collected_data[save_key] = extracted_data

                print(f"(HỆ THỐNG: Đã lưu {save_key} = {extracted_data})\n")
                self.current_step += 1
                break
            else:
                # Nếu không hợp lệ: reprompt lại dựa trên expected_false_answer
                rejection_instruction = tool_def["expected_false_answer"]
                rejection_instruction_str = "\n- " + "\n- ".join(rejection_instruction)
                reprompt_content = self._get_llm_response(rejection_instruction_str)
                print(f"Bot: {reprompt_content}")
                self.conversation_history.append({"role": "assistant", "content": reprompt_content})





    # def _get_extract_and_validate(self, tool_def):
    #     """
    #     Luồng mới: extract trước -> validate sau
    #     """
    #     while True:
    #         user_input = input("Bạn: ")
    #         self.conversation_history.append({"role": "user", "content": user_input})
    #         self.step_conversation.append({"role": "user", "content": user_input})

    #         # 1. Extract thông tin trước
    #         extracted_data = self._extract_with_llm(tool_def)

    #         # 2. Validate dựa trên dữ liệu đã extract
    #         is_valid = self._validate_with_llm(extracted_data, tool_def)

    #         if is_valid and extracted_data:
    #             save_key = tool_def["save_value"]

    #             # Nếu là dữ liệu khách hàng JSON, merge vào collected_data
    #             if save_key == "customer_details" and isinstance(extracted_data, dict):
    #                 self.collected_data.update(extracted_data)
    #             else:
    #                 self.collected_data[save_key] = extracted_data

    #             print(f"(HỆ THỐNG: Đã lưu {save_key} = {extracted_data})\n")
    #             self.current_step += 1
    #             break
    #         else:
    #             rejection_instruction = tool_def["expected_false_answer"]
    #             rejection_instruction_str = "\n- " + "\n- ".join(rejection_instruction)
    #             reprompt_content = self._get_llm_response(rejection_instruction_str)
    #             print(f"Bot: {reprompt_content}")
    #             self.conversation_history.append({"role": "assistant", "content": reprompt_content})

    def _get_llm_response(self, instruction):
        messages = self.conversation_history + [{"role": "user", "content": f"(Chỉ dẫn: {instruction})"}]
        response = self._call_llm(messages)
        return response.get('content', '').strip()

    def _extract_with_llm(self, tool_def):
        save_key = tool_def["save_value"]
        conversation_str = "\n".join([f"{m['role']}: {m['content']}" for m in self.step_conversation])

        if save_key == "customer_details":
            # Yêu cầu trả về JSON đầy đủ
            prompt = f"""Dựa trên hội thoại:
{conversation_str}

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
            # Mặc định cho các bước khác
            prompt = f"""Dựa trên hội thoại:
{conversation_str}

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
