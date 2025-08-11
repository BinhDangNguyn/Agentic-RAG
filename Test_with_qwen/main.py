import requests
import json
import sys
import inspect
import importlib

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

OLLAMA_API_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "qwen3:8b"

TOOLS_MODULE = "tools"
tools_module = importlib.import_module(TOOLS_MODULE)


def build_tools_schema():
    tool_schemas = []
    for name, func in inspect.getmembers(tools_module, inspect.isfunction):
        if name.startswith("_"):
            continue

        description = (func.__doc__ or "").strip()
        sig = inspect.signature(func)

        params = {"type": "object", "properties": {}, "required": []}

        for param in sig.parameters.values():
            params["properties"][param.name] = {"type": "string"}
            params["required"].append(param.name)

        schema = {"type": "function", "function": {"name": name, "description": description}}

        # Chỉ thêm parameters nếu hàm có tham số
        if params["properties"]:
            schema["function"]["parameters"] = params

        tool_schemas.append(schema)
    return tool_schemas


def get_function(name):
    return getattr(tools_module, name, None)


class ChatBot:
    def __init__(self):
        print("=== DEBUG: Khởi tạo ChatBot ===")
        self.tools = build_tools_schema()
        print(f"DEBUG: Đã load {len(self.tools)} tool từ {TOOLS_MODULE}")
        self.system_prompt = self._load_system_prompt()
        self.conversation_history = [{"role": "system", "content": self.system_prompt}]

    def _load_system_prompt(self):
        print("DEBUG: Đang load system prompt...")
        with open("D:/Python3.10/Code/Test_with_qwen/CSKH.txt", "r", encoding="utf-8") as f:
            content = f.read()

#         content += """
# QUAN TRỌNG:
# - Bạn là nhân viên CSKH của TinZ.
# - Luôn trả lời bằng tiếng Việt.
# - Khi gọi tool "ask_for_customer_info", trả về JSON đúng định dạng:
# {
#   "ho_ten": "",
#   "email": "",
#   "so_dien_thoai": "",
#   "ten_truong": "",
#   "ngay_sinh": "",
#   "so_cccd": "",
#   "dia_chi": ""
# }
# - Không trả lời thêm ngoài JSON.
# - Sau confirm_registration → tự động gọi finish_session với tất cả thông tin đã lưu.
# """
        print("DEBUG: Đã load system prompt thành công.")
        return content

    def _prepare_final_data(self):
        print("DEBUG: Đang chuẩn bị dữ liệu cuối cùng để finish_session...")
        final_data = {}

        for m in self.conversation_history:
            if m["role"] == "tool":
                try:
                    content = json.loads(m["content"])
                    if isinstance(content, dict):
                        final_data.update(content)
                except:
                    pass

        print("DEBUG: Dữ liệu cuối cùng:", json.dumps(final_data, ensure_ascii=False, indent=2))
        return final_data

    def _handle_tool_result(self, tool_name, tool_result, messages):
        if isinstance(tool_result, dict) and "prompt" in tool_result:
            # Với ask_for_customer_info → hiển thị ngắn gọn
            if tool_name == "ask_for_customer_info":
                return {"role": "assistant", "content": "Vui lòng cung cấp thông tin cá nhân để hoàn tất đăng ký."}
            return {"role": "assistant", "content": tool_result["prompt"]}

        # Xóa key "prompt" trước khi append vào messages
        cleaned_result = {k: v for k, v in tool_result.items() if k != "prompt"}
        messages.append({"role": "tool", "name": tool_name, "content": json.dumps(cleaned_result, ensure_ascii=False)})
        return self._call_llm(messages)

    def _call_llm(self, messages, depth=0, max_depth=5):
        if depth > max_depth:
            print("DEBUG: Vượt quá số lần gọi tool cho phép.")
            return {"role": "assistant", "content": "Quy trình vượt quá số lần gọi tool cho phép."}

        print(f"\n=== DEBUG: Gọi model (depth={depth}) ===")
        for m in messages:
            print("   ", m)

        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={"model": LLM_MODEL, "messages": messages, "tools": self.tools, "stream": False},
                headers={"Content-Type": "application/json"},
            )

            result = response.json()
            print("DEBUG raw result:", json.dumps(result, ensure_ascii=False, indent=2))

            message = result.get("message", {})
            tool_calls = message.get("tool_calls", [])

            if tool_calls:
                for call in tool_calls:
                    func_info = call.get("function", {})
                    tool_name = func_info.get("name")
                    args = func_info.get("arguments", {})

                    print(f"DEBUG: Model gọi tool -> {tool_name}({args})")

                    func = get_function(tool_name)
                    if not func:
                        print(f"DEBUG: Tool {tool_name} không tồn tại.")
                        return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

                    try:
                        tool_result = func(**args) if args else func()
                        print(f"DEBUG: Tool {tool_name} trả về:", json.dumps(tool_result, ensure_ascii=False, indent=2))
                    except Exception as e:
                        print(f"DEBUG: Lỗi khi chạy tool {tool_name} -> {e}")
                        tool_result = {"error": str(e)}

                    # Sau confirm_registration → tự động gọi finish_session
                    if tool_name == "confirm_registration":
                        print("DEBUG: Xác nhận đăng ký xong, gọi finish_session.")
                        final_data = self._prepare_final_data()
                        finish_func = get_function("finish_session")
                        finish_result = finish_func(**final_data)
                        print("\n===== PHIÊN CSKH HOÀN THÀNH =====")
                        print(json.dumps(finish_result, ensure_ascii=False, indent=2))
                        return {"role": "assistant", "content": "Phiên CSKH đã hoàn thành. Cảm ơn bạn!"}

                    return self._handle_tool_result(tool_name, tool_result, messages)

            return message

        except requests.exceptions.RequestException as e:
            print(f"DEBUG: Lỗi gọi Ollama API -> {e}")
            return {"role": "assistant", "content": "Hệ thống gặp sự cố."}

    def start_chat(self):
        print("\n--- Chatbot CSKH TinZ ---")
        while True:
            user_input = input("Bạn: ")
            if user_input.strip().lower() in ["thoát", "exit", "quit"]:
                print("DEBUG: Người dùng thoát.")
                break

            # Nếu người dùng nhập JSON (ở bước cung cấp thông tin)
            try:
                parsed_json = json.loads(user_input)
                if isinstance(parsed_json, dict) and all(
                    key in parsed_json for key in ["ho_ten", "email", "so_dien_thoai", "ten_truong", "ngay_sinh", "so_cccd", "dia_chi"]
                ):
                    print("DEBUG: Người dùng nhập JSON thông tin hợp lệ.")
                    self.conversation_history.append(
                        {"role": "tool", "name": "ask_for_customer_info", "content": json.dumps({"customer_info": parsed_json}, ensure_ascii=False)}
                    )
                    response = self._call_llm(self.conversation_history)
                    print(f"Bot: {response.get('content', '')}")
                    self.conversation_history.append({"role": "assistant", "content": response.get("content", "")})
                    continue
            except json.JSONDecodeError:
                pass

            # Input bình thường
            self.conversation_history.append({"role": "user", "content": user_input})
            response = self._call_llm(self.conversation_history)
            content = response.get("content", "")

            if "<think>" in content:
                think, final = self._split_think(content)
                print(f"(DEBUG: Model suy nghĩ) {think}")
                print(f"Bot: {final}")
                self.conversation_history.append({"role": "assistant", "content": final})
            else:
                print(f"Bot: {content}")
                self.conversation_history.append({"role": "assistant", "content": content})

    def _split_think(self, content):
        start, end = content.find("<think>"), content.find("</think>")
        if start != -1 and end != -1:
            return content[start + 7:end].strip(), content[end + 8:].strip()
        return "", content


if __name__ == "__main__":
    chatbot = ChatBot()
    chatbot.start_chat()

# import requests
# import json
# import sys
# import inspect
# import importlib

# if sys.platform == "win32":
#     sys.stdout.reconfigure(encoding='utf-8')

# # --- Cấu hình LLM ---
# OLLAMA_API_URL = "http://localhost:11434/api/chat"
# LLM_MODEL = "qwen3:8b"

# # --- Import tất cả tool từ tools_new.py ---
# TOOLS_MODULE = "tools"
# tools_module = importlib.import_module(TOOLS_MODULE)

# def build_tools_schema():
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

#         schema = {
#             "type": "function",
#             "function": {
#                 "name": name,
#                 "description": description
#             }
#         }

#         # Chỉ thêm parameters nếu hàm thực sự có tham số
#         if params["properties"]:
#             schema["function"]["parameters"] = params

#         tool_schemas.append(schema)

#     return tool_schemas


# # def build_tools_schema():
# #     """
# #     Đọc tất cả hàm trong tools_new.py và tạo schema tool cho LLM
# #     """
# #     tool_schemas = []
# #     for name, func in inspect.getmembers(tools_module, inspect.isfunction):
# #         if name.startswith("_"):
# #             continue

# #         description = (func.__doc__ or "").strip()

# #         sig = inspect.signature(func)
# #         params = {"type": "object", "properties": {}, "required": []}
# #         for param in sig.parameters.values():
# #             # Cho phép mọi tham số là string
# #             params["properties"][param.name] = {"type": "string"}
# #             params["required"].append(param.name)

# #         if len(params["properties"]) == 0:
# #             params = {"type": "object", "properties": {}}

# #         schema = {
# #             "type": "function",
# #             "function": {
# #                 "name": name,
# #                 "description": description,
# #                 "parameters": params
# #             }
# #         }
# #         tool_schemas.append(schema)
# #     return tool_schemas


# def get_function(name):
#     return getattr(tools_module, name, None)


# class ChatBot:
#     def __init__(self):
#         self.tools = build_tools_schema()
#         self.system_prompt = self._load_system_prompt()
#         self.conversation_history = [
#             {"role": "system", "content": self.system_prompt}
#         ]

#     def _load_system_prompt(self):
#         with open("D:/Python3.10/Code/Test_with_qwen/CSKH.txt", "r", encoding="utf-8") as f:
#             return f.read() + """\n\nQUAN TRỌNG:
# 1. Bạn là nhân viên CSKH của TinZ.
# 2. Bạn phải luôn luôn trả lời bằng tiếng Việt.
# 3. Không thay đổi thông tin đã cung cấp.
# 4. Không hỏi lại thông tin khách hàng đã trả lời đúng.
# 5. Chỉ gọi tool để xử lý từng bước, không tự trả lời khi đã có tool phù hợp.
# 6. Khi tool đã trả về kết quả, bạn phải sử dụng kết quả đó để trả lời, không được gọi lại cùng một tool với cùng tham số.
# 7. Nếu bạn đã gọi tool và nhận được dữ liệu chính xác, hãy dừng gọi tool lại.
# 8. Khi một tool trả về dữ liệu, hãy:
# - Sử dụng field "prompt" trong kết quả tool để trả lời khách.
# - Không gọi lại cùng tool với cùng tham số.
# - Chỉ gọi tool khác khi thực sự cần thông tin mới.
# 9. KHI HOÀN THÀNH QUY TRÌNH:
#     - Bạn phải gọi tool "finish_session" với tất cả thông tin đã thu thập (save_value).
#     - Sau khi tool "finish_session" được gọi, cuộc hội thoại sẽ kết thúc.
# """

#     def _call_llm(self, messages, depth=0, max_depth=5):
#         if depth > max_depth:
#             return {"role": "assistant", "content": "Quy trình vượt quá số lần gọi tool cho phép."}

#         try:
#             response = requests.post(
#                 OLLAMA_API_URL,
#                 json={"model": LLM_MODEL, "messages": messages, "tools": self.tools, "stream": False},
#                 headers={"Content-Type": "application/json"}
#             )
#             result = response.json()
#             message = result.get("message", {})
#             tool_calls = message.get("tool_calls", [])

#             if tool_calls:
#                 for call in tool_calls:
#                     func_info = call.get("function", {})
#                     tool_name = func_info.get("name")
#                     args = func_info.get("arguments", {})

#                     func = get_function(tool_name)
#                     if func:
#                         try:
#                             tool_result = func(**args) if args else func()
#                         except Exception as e:
#                             tool_result = {"error": f"Lỗi khi chạy tool {tool_name}: {str(e)}"}

#                         # Xử lý kết thúc phiên sau confirm_registration
#                         if tool_name == "confirm_registration":
#                             print("\n=== Xác nhận đăng ký xong, tự động gọi finish_session ===")
#                             final_data = self._prepare_final_data()  # Hàm gom toàn bộ save_value
#                             finish_result = get_function("finish_session")(**final_data)
#                             print(json.dumps(finish_result, ensure_ascii=False, indent=2))
#                             return {"role": "assistant", "content": "Phiên CSKH đã hoàn thành. Cảm ơn bạn!"}

#                         # Nếu tool trả về prompt thì trả ngay
#                         if isinstance(tool_result, dict) and "prompt" in tool_result:
#                             return {"role": "assistant", "content": tool_result["prompt"]}

#                         # Append nhưng bỏ key "prompt" để tránh model học nhầm
#                         cleaned_result = {k: v for k, v in tool_result.items() if k != "prompt"}
#                         messages.append({"role": "tool", "name": tool_name, "content": json.dumps(cleaned_result, ensure_ascii=False)})

#                         return self._call_llm(messages, depth+1, max_depth)

#                     else:
#                         return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

#             return message
#         except requests.exceptions.RequestException as e:
#             return {"role": "assistant", "content": "Hệ thống gặp sự cố."}

#     # def _call_llm(self, messages, depth=0, max_depth=5):
#     #     """
#     #     Gọi Ollama API, xử lý tool_calls và trả về message cuối cùng.
#     #     Ưu tiên trả prompt trực tiếp nếu tool trả về.
#     #     Có giới hạn số vòng gọi tool để tránh lặp vô hạn.
#     #     """
#     #     if depth > max_depth:
#     #         return {
#     #             "role": "assistant",
#     #             "content": "Quy trình đã vượt quá số lần gọi tool cho phép (có thể bị vòng lặp)."
#     #         }

#     #     try:
#     #         print(f"=== DEBUG: Messages gửi lên model (depth={depth}) ===")
#     #         for m in messages:
#     #             print(m)

#     #         response = requests.post(
#     #             OLLAMA_API_URL,
#     #             json={
#     #                 "model": LLM_MODEL,
#     #                 "messages": messages,
#     #                 "tools": self.tools,
#     #                 "stream": False,
#     #             },
#     #             headers={"Content-Type": "application/json"}
#     #         )

#     #         result = response.json()
#     #         print("DEBUG raw result:", json.dumps(result, ensure_ascii=False, indent=2))

#     #         message = result.get("message", {})
#     #         tool_calls = message.get("tool_calls", [])

#     #         # Nếu có tool_calls
#     #         if tool_calls:
#     #             for call in tool_calls:
#     #                 func_info = call.get("function", {})
#     #                 tool_name = func_info.get("name")
#     #                 args = func_info.get("arguments", {})

#     #                 print(f"SYSTEM: Tool requested -> {tool_name}({args})")

#     #                 func = get_function(tool_name)
#     #                 if func:
#     #                     try:
#     #                         tool_result = func(**args) if args else func()
#     #                     except Exception as e:
#     #                         tool_result = {"error": f"Lỗi khi chạy tool {tool_name}: {str(e)}"}

#     #                     # Nếu tool là finish_session -> kết thúc luôn
#     #                     if tool_name == "finish_session":
#     #                         print("\n===== PHIÊN CSKH HOÀN THÀNH =====")
#     #                         print(json.dumps(tool_result, ensure_ascii=False, indent=2))
#     #                         return {
#     #                             "role": "assistant",
#     #                             "content": "Phiên CSKH đã hoàn thành. Cảm ơn bạn!"
#     #                         }

#     #                     # Nếu tool trả về dict có "prompt" thì trả ngay prompt, không đệ quy
#     #                     if isinstance(tool_result, dict) and "prompt" in tool_result:
#     #                         prompt_text = tool_result.get("prompt", "")
#     #                         return {
#     #                             "role": "assistant",
#     #                             "content": prompt_text
#     #                         }

#     #                     # Ngược lại (tool không có prompt), thêm vào messages và gọi lại model
#     #                     messages.append({
#     #                         "role": "tool",
#     #                         "name": tool_name,
#     #                         "content": json.dumps(tool_result, ensure_ascii=False)
#     #                     })
#     #                     return self._call_llm(messages, depth=depth+1, max_depth=max_depth)

#     #                 else:
#     #                     return {"role": "assistant", "content": f"Không tìm thấy tool {tool_name}"}

#     #         # Không có tool_calls, trả lại message cuối cùng
#     #         return message

#     #     except requests.exceptions.RequestException as e:
#     #         print(f"SYSTEM: Lỗi khi gọi Ollama API - {e}")
#     #         return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố."}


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
#     def _prepare_final_data(self):
#         final_data = {}
#         for m in self.conversation_history:
#             if m["role"] == "tool":
#                 try:
#                     content = json.loads(m["content"])
#                     if "save_value" in content:
#                         final_data[content["save_value"]] = content.get("value", "")
#                 except:
#                     pass
#         return final_data



# if __name__ == "__main__":
#     chatbot = ChatBot()
#     chatbot.start_chat()