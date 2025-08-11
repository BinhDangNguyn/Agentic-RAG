import requests
import json
import sys
import inspect
import importlib
import logging
import traceback
import os

# ===============================================
# Cấu hình Logging
# ===============================================
# Thiết lập logger để ghi ra file và console
log_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
log_file = 'D:/Python3.10/Copy/TestQwen/chatbot_debug.log'

# Đảm bảo file log cũ được xóa khi bắt đầu session mới
if os.path.exists(log_file):
    os.remove(log_file)

# File handler
# Chế độ 'w' cũng sẽ ghi đè file, nhưng việc xóa ở trên là để chắc chắn.
file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
file_handler.setFormatter(log_formatter)
file_handler.setLevel(logging.DEBUG)

# Console handler
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(log_formatter)
console_handler.setLevel(logging.INFO) # Chỉ hiển thị INFO trở lên trên console

# Lấy root logger và thêm handlers
logger = logging.getLogger()
logger.setLevel(logging.DEBUG) # Mức thấp nhất để bắt tất cả các level
logger.handlers.clear() # Xóa các handler mặc định nếu có
logger.addHandler(file_handler)
logger.addHandler(console_handler)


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
        self.save_values = {}  # Lưu dữ liệu khách hàng
        self.conversation_history = [
            {"role": "system", "content": self.system_prompt}
        ]
        logging.info("ChatBot đã được khởi tạo.")

    def _load_system_prompt(self):
        try:
            # Sử dụng đường dẫn tương đối
            with open("D:/Python3.10/Copy/TestQwen/New_CSKH.txt", "r", encoding="utf-8") as f:
                prompt = f.read() + '''

QUAN TRỌNG:
1.  **Luồng hội thoại:**
    *   **Bước 1: Gọi Tool:** Dựa vào yêu cầu của khách hàng và quy trình, hãy chọn và gọi tool phù hợp.
    *   **Bước 2: Trình bày kết quả:** Sau khi tool trả về kết quả (dưới dạng `tool_output`), nhiệm vụ của bạn là trình bày thông tin đó cho khách hàng một cách tự nhiên. **Không** gọi lại tool đó ngay lập tức.
    *   **Bước 3: Chờ phản hồi:** Đợi khách hàng trả lời trước khi tiếp tục bước tiếp theo trong quy trình.
2.  **Quy tắc chung:**
    *   Bạn là nhân viên CSKH của TinZ, luôn trả lời bằng tiếng Việt.
    *   Không hỏi lại thông tin đã được cung cấp.
    *   Khi đủ thông tin, hãy gọi tool `finish_session` để kết thúc.
'''
                logging.info("Đã tải system prompt thành công.")
                return prompt
        except FileNotFoundError:
            logging.error("Lỗi: Không tìm thấy file 'New_CSKH.txt'. Vui lòng đảm bảo file tồn tại trong cùng thư mục.")
            sys.exit(1)


    def _call_llm(self, messages):
        """
        Gọi Ollama API, xử lý tool_calls và trả về message cuối cùng
        """
        current_messages = list(messages) # Tạo bản sao để thay đổi

        logging.debug("=== Messages gửi lên model ===\n%s", json.dumps(current_messages, ensure_ascii=False, indent=2))

        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={
                    "model": LLM_MODEL,
                    "messages": current_messages,
                    "tools": self.tools,
                    "stream": False,
                },
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            result = response.json()
            logging.debug("=== Raw result từ model ===\n%s", json.dumps(result, ensure_ascii=False, indent=2))

            message = result.get("message", {})
            
            # Thêm câu trả lời của assistant vào lịch sử (dù có tool hay không)
            current_messages.append(message)

            tool_calls = message.get("tool_calls", [])
            if not tool_calls:
                # Nếu không có tool call, trả về toàn bộ lịch sử đã cập nhật
                return current_messages

            # Nếu có tool calls, xử lý chúng
            for call in tool_calls:
                func_info = call.get("function", {})
                tool_name = func_info.get("name")
                args = func_info.get("arguments", {})

                logging.info(f"Yêu cầu gọi tool: {tool_name} với args: {args}")

                func = get_function(tool_name)
                if not func:
                    tool_result = {"error": f"Không tìm thấy tool {tool_name}"}
                else:
                    try:
                        if tool_name != "finish_session":
                            self.save_values.update(args)
                            logging.debug(f"Đã cập nhật save_values: {self.save_values}")

                        if tool_name == "finish_session":
                            final_data = self.save_values.copy()
                            tool_result = func(**final_data)
                            logging.info("Hoàn thành phiên CSKH.")
                            current_messages.append({
                                "role": "assistant",
                                "content": "Phiên CSKH đã hoàn thành. Cảm ơn bạn!"
                            })
                            return current_messages # Trả về ngay sau khi finish_session

                        tool_result = func(**args) if args else func()
                        logging.debug(f"Kết quả từ tool {tool_name}: {tool_result}")

                    except Exception as e:
                        logging.error(f"Lỗi khi thực thi tool {tool_name}: {e}")
                        logging.error(traceback.format_exc())
                        tool_result = {"error": f"Lỗi khi chạy tool {tool_name}: {str(e)}"}
                
                # Thêm kết quả tool vào messages
                tool_message = {
                    "role": "tool",
                    "tool_call_id": call.get("id"),
                    "name": tool_name,
                    "content": json.dumps(tool_result, ensure_ascii=False)
                }
                current_messages.append(tool_message)
            
            # Sau khi xử lý tất cả tool calls trong một lượt phản hồi của LLM, trả về
            return current_messages

        except requests.exceptions.RequestException as e:
            logging.error(f"Lỗi kết nối đến Ollama API: {e}")
            return {"role": "assistant", "content": "Tôi xin lỗi, hệ thống đang gặp sự cố kết nối."}
        except Exception as e:
            logging.error(f"Lỗi không xác định trong _call_llm: {e}")
            return {"role": "assistant", "content": "Tôi xin lỗi, đã có lỗi không mong muốn xảy ra."}


    def start_chat(self):
        logging.info("--- Bắt đầu phiên Chatbot CSKH TinZ (Tool-Driven) ---")
        
        # Bắt đầu cuộc trò chuyện bằng cách để LLM tự tạo lời chào đầu tiên
        self.conversation_history = self._call_llm(self.conversation_history)
        logging.debug(f"After initial LLM call in start_chat. Last message role: {self.conversation_history[-1].get('role')}, content: {self.conversation_history[-1].get('content')}")

        while True:
            # Process LLM responses and tool calls until a user-facing message is ready
            while self.conversation_history[-1].get("role") != "assistant":
                last_message = self.conversation_history[-1]
                logging.debug(f"Inside inner loop. Last message role: {last_message.get('role')}")
                if last_message.get("role") == "tool":
                    logging.info("Processing tool result, calling LLM again for next turn.")
                    self.conversation_history = self._call_llm(self.conversation_history)
                elif last_message.get("role") not in ["assistant", "tool"]:
                    logging.error(f"Unexpected last message role: {last_message.get('role')}. Breaking inner loop.")
                    return # End the chat session due to unexpected state

            # Now, the last message is an assistant message, ready to be displayed
            content_to_display = self.conversation_history[-1].get("content", "")
            print(f"Bot: {content_to_display}")
            logging.info(f"Bot: {content_to_display}")

            if "Phiên CSKH đã hoàn thành" in content_to_display:
                break # End the chat session

            # After displaying, wait for user input
            user_input = input("Bạn: ")
            if user_input.strip().lower() in ["thoát", "exit", "quit"]:
                logging.info("Người dùng kết thúc phiên chat.")
                break

            logging.info(f"User: {user_input}")
            self.conversation_history.append({"role": "user", "content": user_input})
