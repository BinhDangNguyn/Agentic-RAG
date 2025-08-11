import requests
import json
import sys
import os

# --- Setup ---
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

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
    confirm_registration,
)

# --- LLM Configuration ---
OLLAMA_API_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "deepseek-r1:8b"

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
        """
        Đọc system prompt từ file quy trình
        """
        try:
            with open(
                "D:/Python3.10/Code/Test_CSKH/New_CSKH.txt",
                "r",
                encoding="utf-8",
            ) as f:
                return f.read() + "\n\nQUAN TRỌNG: Luôn luôn trả lời bằng tiếng Việt. Bạn là nhân viên chăm sóc khách hàng TinZ, hãy phản hồi tự nhiên, giống con người, nhưng phải đảm bảo hỏi đủ thông tin ở từng bước. Khi chưa rõ thông tin, hãy tự động hỏi lại để làm rõ."
        except FileNotFoundError:
            return (
                "Bạn là trợ lý chăm sóc khách hàng của TinZ. Luôn luôn trả lời bằng tiếng Việt. "
                "Bạn phản hồi tự nhiên như người thật nhưng đảm bảo thu thập đủ thông tin theo quy trình."
            )

    # --- Call LLM ---
    def _call_llm(self, messages):
        """
        Gọi DeepSeek R1 API qua Ollama
        """
        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={
                    "model": LLM_MODEL,
                    "messages": messages,
                    "stream": False,
                },
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()
            result = response.json()
            # DeepSeek có thể trả về <think>, cần tách
            message = result.get("message", {"role": "assistant", "content": ""})
            content = message.get("content", "")
            if "<think>" in content:
                think_end = content.find("</think>")
                message["content"] = content[think_end + 8 :].strip()
            return message
        except Exception as e:
            print(f"SYSTEM: Lỗi khi gọi LLM - {e}")
            return {"role": "assistant", "content": "Xin lỗi, hệ thống đang gặp sự cố."}

    def _get_llm_response(self, instruction):
        """
        Thêm instruction như 1 user turn
        """
        messages = self.conversation_history + [
            {"role": "user", "content": f"(Chỉ dẫn: {instruction})"}
        ]
        result = self._call_llm(messages)
        return result.get("content", "").strip()

    # --- Hybrid flow ---
    def start_chat(self):
        print("--- Chatbot CSKH TinZ (Hybrid Mode với DeepSeek) ---")
        while self.current_step < len(self.process_flow):
            self.step_conversation = []
            current_function_name = self.process_flow[self.current_step]
            print(
                f"\n====================\n--- Bước {self.current_step}: {current_function_name} ---\n===================="
            )

            tool_function = get_function(current_function_name)
            tool_def = self._get_tool_def(tool_function, current_function_name)

            print(f"DEBUG: Tool definition -> {json.dumps(tool_def, ensure_ascii=False, indent=2)}")

            # Bot hỏi người dùng
            bot_response = self._get_llm_response(tool_def["prompt"])
            print(f"Bot: {bot_response}")
            self.conversation_history.append({"role": "assistant", "content": bot_response})

            # Nếu bước này không cần lưu dữ liệu
            if tool_def.get("save_value") is None:
                self.current_step += 1
                continue

            self._handle_step_soft(tool_def)

        print("\n--- Dữ liệu thu thập ---")
        print(json.dumps(self.collected_data, indent=2, ensure_ascii=False))

    def _handle_step_soft(self, tool_def):
        """
        Bước xử lý theo cơ chế hội thoại tự nhiên:
        - Cho phép hội thoại tự do
        - DeepSeek sẽ tự reasoning và hỏi lại
        - Sau mỗi lần người dùng trả lời, bot thử extract dữ liệu
        """
        while True:
            user_input = input("Bạn: ")
            self.conversation_history.append({"role": "user", "content": user_input})
            self.step_conversation.append({"role": "user", "content": user_input})

            # Bot phản hồi tự nhiên
            follow_up = self._get_llm_response(
                f"Hãy tiếp tục hội thoại một cách tự nhiên và thu thập đủ thông tin cho bước '{tool_def['name']}'. Nếu thông tin đã rõ thì chỉ xác nhận và không hỏi thêm."
            )
            print(f"Bot: {follow_up}")
            self.conversation_history.append({"role": "assistant", "content": follow_up})
            self.step_conversation.append({"role": "assistant", "content": follow_up})

            # Thử extract thông tin
            extracted = self._extract_summary_for_step(tool_def)
            if extracted:
                save_key = tool_def["save_value"]
                if save_key == "customer_details" and isinstance(extracted, dict):
                    self.collected_data.update(extracted)
                else:
                    self.collected_data[save_key] = extracted
                print(f"(HỆ THỐNG: Đã lưu {save_key} = {extracted})\n")
                self.current_step += 1
                break

    def _extract_summary_for_step(self, tool_def):
        """
        Sử dụng DeepSeek để extract thông tin sau một vài lượt hội thoại
        """
        save_key = tool_def["save_value"]
        conversation_str = "\n".join(
            [f"{m['role']}: {m['content']}" for m in self.step_conversation]
        )

        if save_key == "customer_details":
            prompt = f"""Dựa vào đoạn hội thoại sau:
{conversation_str}

Trích xuất thông tin khách hàng dưới dạng JSON với đầy đủ các trường:
{{
  "ho_ten": "",
  "email": "",
  "so_dien_thoai": "",
  "ten_truong": "",
  "ngay_sinh": "",
  "so_cccd": "",
  "dia_chi": ""
}}
Nếu chưa đủ thông tin để điền tất cả các trường, chỉ trả về chuỗi "rỗng"."""
        else:
            prompt = f"""Dựa vào hội thoại sau:
{conversation_str}

Hãy trích xuất giá trị duy nhất cho '{save_key}'. Nếu chưa rõ thì trả về "rỗng"."""

        print(f"\nDEBUG [SOFT EXTRACT]: Prompt ->\n{prompt}\n")
        messages = [
            {"role": "system", "content": "Bạn là bot chuyên trích xuất dữ liệu."},
            {"role": "user", "content": prompt},
        ]
        result = self._call_llm(messages)
        content = result.get("content", "").strip()

        if content.lower() == "rỗng":
            return None

        if save_key == "customer_details":
            try:
                data = json.loads(content)
                return data if any(data.values()) else None
            except json.JSONDecodeError:
                return None
        else:
            return content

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
