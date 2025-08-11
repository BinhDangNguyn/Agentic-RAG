import requests
import json
import sys
import os
import inspect
import importlib

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# --- Cấu hình LLM ---
OLLAMA_API_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "qwen3:8b"

# --- Import tất cả tool từ tools.py ---
TOOLS_MODULE = "tools_new"
tools_module = importlib.import_module(TOOLS_MODULE)

def build_tools_schema():
    """
    Đọc tất cả hàm trong tools.py và tạo schema tool
    """
    tool_schemas = []
    for name, func in inspect.getmembers(tools_module, inspect.isfunction):
        # Bỏ qua các hàm bắt đầu bằng _
        if name.startswith("_"):
            continue

        # Lấy mô tả từ docstring
        description = (func.__doc__ or "").strip()
        
        # Kiểm tra hàm có tham số hay không
        sig = inspect.signature(func)
        params = {"type": "object", "properties": {}, "required": []}
        for param in sig.parameters.values():
            params["properties"][param.name] = {"type": "string"}
            params["required"].append(param.name)

        # Nếu không có tham số, để properties rỗng
        if len(params["properties"]) == 0:
            params = {"type": "object", "properties": {}}

        schema = {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": params
            }
        }
        tool_schemas.append(schema)
    return tool_schemas

def get_function(name):
    return getattr(tools_module, name, None)

# --- Lớp ChatBot ---
class ChatBot:
    def __init__(self):
        self.tools = build_tools_schema()
        self.system_prompt = self._load_system_prompt()
        self.conversation_history = [
            {"role": "system", "content": self.system_prompt}
        ]

    def _load_system_prompt(self):
        with open("D:/Python3.10/Code/Test_CSKH/Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f:
                return f.read() + """\n\nQUAN TRỌNG:
                Bạn là nhân viên CSKH của TinZ. 
                Bạn phải luôn luôn trả lời bằng tiếng Việt, 
                bạn không được thay đổi thông tin, 
                không được hỏi lại thông tin khách hàng đã cung cấp. 
                Bạn chỉ được gọi tool để xử lý từng bước,
                Sau khi tool trả về dữ liệu, bạn có thể trả lời tiếp. 
                không tự trả lời khi đã có tool phù hợp"""

    def _call_llm(self, messages):
        """
        Gọi Ollama API, xử lý tool_calls và trả về message cuối cùng
        """
        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={
                    "model": LLM_MODEL,
                    "messages": messages,
                    "tools": self.tools,
                    "stream": False,
                },
                headers={"Content-Type": "application/json"}
            )

            result = response.json()
            print("DEBUG raw result:", json.dumps(result, ensure_ascii=False, indent=2))

            message = result.get("message", {})
            tool_calls = message.get("tool_calls", [])

            # Nếu có tool_calls, thực hiện từng tool theo yêu cầu
            if tool_calls:
                for call in tool_calls:
                    func_info = call.get("function", {})
                    tool_name = func_info.get("name")
                    args = func_info.get("arguments", {})

                    print(f"SYSTEM: Tool requested -> {tool_name}({args})")

                    func = get_function(tool_name)
                    if func:
                        try:
                            # Gọi tool
                            tool_result = func(**args) if args else func()
                        except Exception as e:
                            tool_result = {"error": f"Lỗi khi chạy tool {tool_name}: {str(e)}"}

                        # Thêm tool call và kết quả vào messages
                        messages.append({
                            "role": "tool",
                            "name": tool_name,
                            "content": json.dumps(tool_result, ensure_ascii=False)
                        })

                        # Gọi lại model để tiếp tục hội thoại
                        return self._call_llm(messages)
                    else:
                        return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

            # Nếu không có tool_calls, trả về message bình thường
            return message

        except requests.exceptions.RequestException as e:
            print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
            return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố."}


    # def _call_llm(self, messages):
    #     """
    #     Gọi Ollama API và xử lý nếu mô hình yêu cầu tool
    #     """
    #     response = requests.post(
    #         OLLAMA_API_URL,
    #         json={
    #             "model": LLM_MODEL,
    #             "messages": messages,
    #             "tools": self.tools,
    #             "stream": False,
    #         },
    #         headers={"Content-Type": "application/json"}
    #     )

    #     # result = response.json()
    #     # message = result.get("message", {})
    #     result = response.json()
    #     print("DEBUG raw result:", json.dumps(result, ensure_ascii=False, indent=2))
    #     message = result.get("message", {})


    #     # Nếu mô hình gọi tool
    #     if message.get("role") == "tool":
    #         tool_name = message["tool"]["name"]
    #         args_str = message.get("content", "{}")
    #         try:
    #             args = json.loads(args_str)
    #         except json.JSONDecodeError:
    #             args = {}

    #         print(f"SYSTEM: Tool requested -> {tool_name}({args})")

    #         func = get_function(tool_name)
    #         if func:
    #             # Gọi hàm trong tools.py
    #             tool_result = func(**args) if args else func()
    #             # Gửi kết quả tool vào cuộc hội thoại
    #             messages.append(message)
    #             messages.append({
    #                 "role": "tool",
    #                 "name": tool_name,
    #                 "content": json.dumps(tool_result, ensure_ascii=False)
    #             })
    #             # Gọi lại LLM để tiếp tục
    #             return self._call_llm(messages)
    #         else:
    #             return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

    #     return message

    def start_chat(self):
        print("--- Chatbot CSKH TinZ (Tool-Driven) ---")
        while True:
            user_input = input("Bạn: ")
            if user_input.strip().lower() in ["thoát", "exit", "quit"]:
                break

            self.conversation_history.append({"role": "user", "content": user_input})
            response = self._call_llm(self.conversation_history)
            content = response.get("content", "")

            # Nếu mô hình có phần <think>
            if "<think>" in content:
                think_part, final_part = self._split_think(content)
                print(f"(MÔ HÌNH SUY NGHĨ): {think_part}")
                print(f"Bot: {final_part}")
                self.conversation_history.append({"role": "assistant", "content": final_part})
            else:
                print(f"Bot: {content}")
                self.conversation_history.append({"role": "assistant", "content": content})

    def _split_think(self, content):
        """
        Tách phần <think> ra khỏi nội dung
        """
        start = content.find("<think>")
        end = content.find("</think>")
        if start != -1 and end != -1:
            think_text = content[start+7:end].strip()
            final_text = content[end+8:].strip()
            return think_text, final_text
        else:
            return "", content

if __name__ == "__main__":
    chatbot = ChatBot()
    chatbot.start_chat()
