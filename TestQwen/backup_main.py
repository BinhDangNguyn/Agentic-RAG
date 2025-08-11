# import requests
# import json
# import sys
# import inspect
# import importlib

# if sys.platform == "win32":
#     sys.stdout.reconfigure(encoding='utf-8')

# # --- Cấu hình LLM ---
# OLLAMA_API_URL = "http://localhost:11434/api/chat"
# LLM_MODEL = "qwen3:4b"

# # --- Import tất cả tool từ tools_new.py ---
# TOOLS_MODULE = "tools_new"
# tools_module = importlib.import_module(TOOLS_MODULE)

# # ===============================================
# # Hàm hỗ trợ
# # ===============================================
# def build_tools_schema():
#     """
#     Đọc tất cả hàm trong tools_new.py và tạo schema tool cho LLM
#     """
#     tool_schemas = []
#     for name, func in inspect.getmembers(tools_module, inspect.isfunction):
#         if name.startswith("_"):
#             continue

#         description = (func.__doc__ or "").strip()

#         sig = inspect.signature(func)
#         params = {"type": "object", "properties": {}, "required": []}
#         for param in sig.parameters.values():
#             params["properties"][param.name] = {"type": "string"}
#             params["required"].append(param.name)

#         if len(params["properties"]) == 0:
#             params = {"type": "object", "properties": {}}

#         schema = {
#             "type": "function",
#             "function": {
#                 "name": name,
#                 "description": description,
#                 "parameters": params
#             }
#         }
#         tool_schemas.append(schema)
#     return tool_schemas


# def get_function(name):
#     return getattr(tools_module, name, None)

# # ===============================================
# # ChatBot
# # ===============================================
# class ChatBot:
#     def __init__(self):
#         self.tools = build_tools_schema()
#         self.system_prompt = self._load_system_prompt()
#         self.save_values = {}  # Lưu dữ liệu khách hàng
#         self.conversation_history = [
#             {"role": "system", "content": self.system_prompt}
#         ]

#     def _load_system_prompt(self):
#         with open(
#             "D:/Python3.10/Code/Test_CSKH/Quy_trinh_CSKH_TinZ_FULL.txt",
#             "r",
#             encoding="utf-8"
#         ) as f:
#             return f.read() + """\n\n\n\nQUAN TRỌNG:
# 1. Bạn là nhân viên CSKH của TinZ.
# 2. Bạn phải luôn luôn trả lời bằng tiếng Việt.
# 3. KHÔNG TỰ TRẢ LỜI nếu có tool phù hợp. LUÔN LUÔN gọi tool thay vì trả lời trực tiếp.
# 4. Không hỏi lại thông tin khách hàng đã trả lời đúng.
# 5. Các bước phải được thực hiện tuần tự bằng tool.
# 6. Khi đã đủ thông tin, bạn PHẢI gọi tool "finish_session" kèm toàn bộ thông tin đã lưu.
# 7. Sau khi "finish_session" được gọi, hội thoại sẽ kết thúc.
# """

#     def _call_llm(self, messages):
#         """
#         Gọi Ollama API, xử lý tool_calls và trả về message cuối cùng
#         """
#         try:
#             print("=== DEBUG: Messages gửi lên model ===")
#             for m in messages:
#                 print(m)

#             response = requests.post(
#                 OLLAMA_API_URL,
#                 json={
#                     "model": LLM_MODEL,
#                     "messages": messages,
#                     "tools": self.tools,
#                     "stream": False,
#                 },
#                 headers={"Content-Type": "application/json"}
#             )

#             result = response.json()
#             print("DEBUG raw result:", json.dumps(result, ensure_ascii=False, indent=2))

#             message = result.get("message", {})
#             tool_calls = message.get("tool_calls", [])

#             # ======================
#             # Nếu có tool_calls
#             # ======================
#             if tool_calls:
#                 for call in tool_calls:
#                     func_info = call.get("function", {})
#                     tool_name = func_info.get("name")
#                     raw_args = func_info.get("arguments", {})

#                     # Một số model trả về arguments là string JSON
#                     if isinstance(raw_args, str):
#                         try:
#                             args = json.loads(raw_args)
#                         except:
#                             args = {}
#                     else:
#                         args = raw_args

#                     print(f"SYSTEM: Tool requested -> {tool_name}({args})")

#                     func = get_function(tool_name)
#                     if func:
#                         try:
#                             # Lưu vào save_values nếu không phải là finish_session
#                             if tool_name != "finish_session":
#                                 self.save_values.update(args)

#                             # Nếu tool là finish_session -> kết thúc phiên
#                             if tool_name == "finish_session":
#                                 # Gộp dữ liệu đã thu thập với args
#                                 final_data = {**self.save_values, **args}
#                                 tool_result = func(**final_data) if args else func()
#                                 print("\n===== PHIÊN CSKH HOÀN THÀNH =====")
#                                 print(json.dumps(tool_result, ensure_ascii=False, indent=2))
#                                 return {
#                                     "role": "assistant",
#                                     "content": "Phiên CSKH đã hoàn thành. Cảm ơn bạn!"
#                                 }

#                             # Tool bình thường
#                             tool_result = func(**args) if args else func()
#                         except Exception as e:
#                             tool_result = {"error": f"Lỗi khi chạy tool {tool_name}: {str(e)}"}

#                         # Thêm kết quả tool vào messages
#                         messages.append({
#                             "role": "tool",
#                             "name": tool_name,
#                             "content": json.dumps(tool_result, ensure_ascii=False)
#                         })

#                         # Gọi lại model để tiếp tục hội thoại
#                         return self._call_llm(messages)
#                     else:
#                         return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

#             # Không có tool_calls
#             return message

#         except requests.exceptions.RequestException as e:
#             print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
#             return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố."}

#     def start_chat(self):
#         print("--- Chatbot CSKH TinZ (Tool-Driven) ---")
#         while True:
#             user_input = input("Bạn: ")
#             if user_input.strip().lower() in ["thoát", "exit", "quit"]:
#                 break

#             self.conversation_history.append({"role": "user", "content": user_input})
#             response = self._call_llm(self.conversation_history)
#             content = response.get("content", "")

#             # Nếu mô hình có phần <think>
#             if "<think>" in content:
#                 think_part, final_part = self._split_think(content)
#                 print(f"(MÔ HÌNH SUY NGHĨ): {think_part}")
#                 print(f"Bot: {final_part}")
#                 self.conversation_history.append({"role": "assistant", "content": final_part})
#             else:
#                 print(f"Bot: {content}")
#                 self.conversation_history.append({"role": "assistant", "content": content})

#     def _split_think(self, content):
#         """
#         Tách phần <think> ra khỏi nội dung
#         """
#         start = content.find("<think>")
#         end = content.find("</think>")
#         if start != -1 and end != -1:
#             think_text = content[start+7:end].strip()
#             final_text = content[end+8:].strip()
#             return think_text, final_text
#         else:
#             return "", content


# if __name__ == "__main__":
#     chatbot = ChatBot()
#     chatbot.start_chat()


import requests
import json
import sys
import inspect
import importlib

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# --- Cấu hình LLM ---
OLLAMA_API_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "qwen3:8b"

# --- Import tất cả tool từ tools_new.py ---
TOOLS_MODULE = "tools_new"
tools_module = importlib.import_module(TOOLS_MODULE)


def build_tools_schema():
    """
    Đọc tất cả hàm trong tools_new.py và tạo schema tool cho LLM
    """
    tool_schemas = []
    for name, func in inspect.getmembers(tools_module, inspect.isfunction):
        if name.startswith("_"):
            continue

        description = (func.__doc__ or "").strip()

        sig = inspect.signature(func)
        params = {"type": "object", "properties": {}, "required": []}
        for param in sig.parameters.values():
            # Cho phép mọi tham số là string
            params["properties"][param.name] = {"type": "string"}
            params["required"].append(param.name)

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


class ChatBot:
    def __init__(self):
        self.tools = build_tools_schema()
        self.system_prompt = self._load_system_prompt()
        self.conversation_history = [
            {"role": "system", "content": self.system_prompt}
        ]

    def _load_system_prompt(self):
        with open("D:/Python3.10/Copy/Test_CSKH copy/New_CSKH.txt", "r", encoding="utf-8") as f:
            return f.read() + """\n\nQUAN TRỌNG:
            
1. Bạn là nhân viên CSKH của TinZ.
2. Bạn phải luôn luôn trả lời bằng tiếng Việt.
3. Không thay đổi thông tin đã cung cấp.
4. Không hỏi lại thông tin khách hàng đã trả lời đúng.
5. Chỉ gọi tool để xử lý từng bước, không tự trả lời khi đã có tool phù hợp.
6. KHI HOÀN THÀNH QUY TRÌNH:
    - Bạn phải gọi tool "finish_session" với tất cả thông tin đã thu thập (save_value).
    - Sau khi tool "finish_session" được gọi, cuộc hội thoại sẽ kết thúc.
"""

    def _call_llm(self, messages):
        """
        Gọi Ollama API, xử lý tool_calls và trả về message cuối cùng
        """
        try:
            print("=== DEBUG: Messages gửi lên model ===")
            for m in messages:
                print(m)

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

            # Nếu có tool_calls
            if tool_calls:
                for call in tool_calls:
                    func_info = call.get("function", {})
                    tool_name = func_info.get("name")
                    args = func_info.get("arguments", {})

                    print(f"SYSTEM: Tool requested -> {tool_name}({args})")

                    func = get_function(tool_name)
                    if func:
                        try:
                            # Nếu tool là finish_session -> kết thúc
                            if tool_name == "finish_session":
                                tool_result = func(**args) if args else func()
                                print("\n===== PHIÊN CSKH HOÀN THÀNH =====")
                                print(json.dumps(tool_result, ensure_ascii=False, indent=2))
                                return {
                                    "role": "assistant",
                                    "content": "Phiên CSKH đã hoàn thành. Cảm ơn bạn!"
                                }

                            # Tool bình thường
                            tool_result = func(**args) if args else func()
                        except Exception as e:
                            tool_result = {"error": f"Lỗi khi chạy tool {tool_name}: {str(e)}"}

                        # Thêm kết quả tool vào messages
                        messages.append({
                            "role": "tool",
                            "name": tool_name,
                            "content": json.dumps(tool_result, ensure_ascii=False)
                        })

                        # Gọi lại model để tiếp tục hội thoại
                        return self._call_llm(messages)
                    else:
                        return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

            # Không có tool_calls
            return message

        except requests.exceptions.RequestException as e:
            print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
            return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố."}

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



# import requests
# import json
# import sys
# import inspect
# import importlib

# # --- Xử lý encoding cho Windows ---
# if sys.platform == "win32":
#     sys.stdout.reconfigure(encoding='utf-8')

# # --- Cấu hình LLM ---
# OLLAMA_API_URL = "http://localhost:11434/api/chat"
# LLM_MODEL = "qwen3:8b"

# # --- Import tất cả tool từ file tools_new.py ---
# TOOLS_MODULE = "tools_new"
# tools_module = importlib.import_module(TOOLS_MODULE)

# # =================================================================
# # Xây dựng schema tool từ file tools_new
# # =================================================================
# def build_tools_schema():
#     """
#     Đọc tất cả hàm trong tools_new.py và tạo schema tool theo định dạng Ollama
#     """
#     tool_schemas = []

#     for name, func in inspect.getmembers(tools_module, inspect.isfunction):
#         if name.startswith("_"):
#             continue

#         # Mô tả từ docstring (nếu có)
#         description = (func.__doc__ or "").strip()

#         # Xác định tham số của hàm
#         sig = inspect.signature(func)
#         params = {"type": "object", "properties": {}, "required": []}

#         for param in sig.parameters.values():
#             params["properties"][param.name] = {"type": "string"}
#             params["required"].append(param.name)

#         # Nếu hàm không có tham số
#         if not params["properties"]:
#             params = {"type": "object", "properties": {}}

#         schema = {
#             "type": "function",
#             "function": {
#                 "name": name,
#                 "description": description,
#                 "parameters": params
#             }
#         }
#         tool_schemas.append(schema)

#     return tool_schemas

# def get_function(name):
#     """Lấy function từ module tools_new"""
#     return getattr(tools_module, name, None)

# # =================================================================
# # Lớp ChatBot
# # =================================================================
# class ChatBot:
#     def __init__(self):
#         self.tools = build_tools_schema()
#         self.system_prompt = self._load_system_prompt()
#         self.conversation_history = [
#             {"role": "system", "content": self.system_prompt}
#         ]

#     def _load_system_prompt(self):
#         """
#         Đọc system prompt từ file
#         """
#         with open("D:/Python3.10/Code/Test_CSKH/Quy_trinh_CSKH_TinZ_FULL.txt", "r", encoding="utf-8") as f:
#             return f.read() + """\n\nQUAN TRỌNG:
#             Bạn là nhân viên CSKH của TinZ. 
#             Bạn phải luôn luôn trả lời bằng tiếng Việt, 
#             bạn không được thay đổi thông tin, 
#             không được hỏi lại thông tin khách hàng đã cung cấp. 
#             Bạn chỉ được gọi tool để xử lý từng bước,
#             Sau khi tool trả về dữ liệu, bạn có thể trả lời tiếp. 
#             Không tự trả lời khi đã có tool phù hợp"""

#     # =================================================================
#     # Gọi API Ollama và xử lý tool_calls
#     # =================================================================
#     def _call_llm(self, messages):
#         """
#         Gọi Ollama API, xử lý tool_calls và trả về message cuối cùng
#         """
#         try:
#             response = requests.post(
#                 OLLAMA_API_URL,
#                 json={
#                     "model": LLM_MODEL,
#                     "messages": messages,
#                     "tools": self.tools,
#                     "stream": False,
#                 },
#                 headers={"Content-Type": "application/json"}
#             )
#             result = response.json()

#             print("DEBUG raw result:", json.dumps(result, ensure_ascii=False, indent=2))

#             # Lấy message chính
#             message = result.get("message", {})
#             tool_calls = message.get("tool_calls", [])

#             # --- Nếu LLM yêu cầu gọi tool ---
#             if tool_calls:
#                 for call in tool_calls:
#                     func_info = call.get("function", {})
#                     tool_name = func_info.get("name")
#                     args = func_info.get("arguments", {})

#                     print(f"SYSTEM: Tool requested -> {tool_name}({args})")

#                     func = get_function(tool_name)
#                     if func:
#                         try:
#                             # Nếu có args thì gọi với kwargs
#                             tool_result = func(**args) if args else func()
#                         except Exception as e:
#                             tool_result = {"error": f"Lỗi khi chạy tool {tool_name}: {str(e)}"}

#                         # Thêm kết quả tool vào messages
#                         messages.append({
#                             "role": "tool",
#                             "name": tool_name,
#                             "content": json.dumps(tool_result, ensure_ascii=False)
#                         })

#                         # Gọi lại API để tiếp tục hội thoại sau khi tool đã trả kết quả
#                         return self._call_llm(messages)
#                     else:
#                         return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

#             # --- Không có tool_calls: trả về kết quả bình thường ---
#             return message

#         except requests.exceptions.RequestException as e:
#             print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
#             return {"role": "assistant", "content": "Xin lỗi, hệ thống đang gặp sự cố kết nối."}

#     # =================================================================
#     # Chạy chat
#     # =================================================================
#     def start_chat(self):
#         print("--- Chatbot CSKH TinZ (Tool-Driven) ---")
#         while True:
#             user_input = input("Bạn: ")
#             if user_input.strip().lower() in ["thoát", "exit", "quit"]:
#                 break

#             # Ghi lại lịch sử hội thoại
#             self.conversation_history.append({"role": "user", "content": user_input})
#             response = self._call_llm(self.conversation_history)
#             content = response.get("content", "")

#             # Nếu có <think> thì tách ra để hiển thị đẹp
#             if "<think>" in content:
#                 think_part, final_part = self._split_think(content)
#                 print(f"(MÔ HÌNH SUY NGHĨ): {think_part}")
#                 print(f"Bot: {final_part}")
#                 self.conversation_history.append({"role": "assistant", "content": final_part})
#             else:
#                 print(f"Bot: {content}")
#                 self.conversation_history.append({"role": "assistant", "content": content})

#     def _split_think(self, content):
#         """Tách phần <think> ra khỏi nội dung trả lời"""
#         start = content.find("<think>")
#         end = content.find("</think>")
#         if start != -1 and end != -1:
#             think_text = content[start+7:end].strip()
#             final_text = content[end+8:].strip()
#             return think_text, final_text
#         else:
#             return "", content

# # =================================================================
# # Chạy chương trình
# # =================================================================
# if __name__ == "__main__":
#     chatbot = ChatBot()
#     chatbot.start_chat()
