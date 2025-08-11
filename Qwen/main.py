import requests
import json
import sys
import inspect
import importlib
import logging
from database_utils import (
    setup_database, 
    create_chat_session, 
    log_message,
    get_session_state,
    get_chat_history
)

# --- Cấu hình Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("D:/Python3.10/Code/Qwen/chatbot_debug.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logging.getLogger("urllib3").setLevel(logging.WARNING)

# --- Cấu hình và Tải resources ---
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

OLLAMA_API_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "qwen3:8b"
TOOLS_MODULE = "tools_new"
MAX_TOOL_CALLS_PER_TURN = 5

try:
    tools_module = importlib.import_module(TOOLS_MODULE)
except ImportError:
    logging.error(f"Lỗi: Không thể tìm thấy file tools '{TOOLS_MODULE}.py'.")
    sys.exit(1)

def build_tools_schema():
    tool_schemas = []
    for name, func in inspect.getmembers(tools_module, inspect.isfunction):
        if name.startswith("_"): continue
        description = (func.__doc__ or "").strip()
        sig = inspect.signature(func)
        params = sig.parameters
        schema_params = {"type": "object", "properties": {}, "required": []}
        for param in params.values():
            if param.name == 'session_id': continue # Bỏ qua session_id
            param_type = "string"
            if param.annotation == int: param_type = "integer"
            elif param.annotation == float: param_type = "number"
            elif param.annotation == bool: param_type = "boolean"
            elif param.annotation == list: param_type = "array"
            schema_params["properties"][param.name] = {"type": param_type}
            if param.default is inspect.Parameter.empty: schema_params["required"].append(param.name)
        schema = {"type": "function", "function": {"name": name, "description": description, "parameters": schema_params}}
        tool_schemas.append(schema)
    return tool_schemas

def get_function(name):
    return getattr(tools_module, name, None)

class ChatBot:
    def __init__(self):
        self.tools = build_tools_schema()
        self.system_prompt = self._load_system_prompt()
        self.conversation_history = []

    def _load_system_prompt(self):
        try:
            with open("D:/Python3.10/Code/Qwen/New_CSKH.txt", "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            logging.error("Lỗi: Không tìm thấy file 'New_CSKH.txt'.")
            sys.exit(1)

    def _augment_prompt_with_state(self, current_state: dict):
        state_summary = f"\n\n# THÔNG TIN TRẠNG THÁI HIỆN TẠI (DÀNH CHO BOT)\n- Bước hiện tại của quy trình: {current_state.get('current_step', 'chưa xác định')}\n- Các thông tin đã thu thập được: {json.dumps(current_state.get('collected_data', {}), ensure_ascii=False)}\n- Ghi nhớ thông tin này và tuân thủ quy trình để không hỏi lại thông tin đã có."
        return self.system_prompt + state_summary

    def _parse_llm_response(self, response_content: str, log_thought: bool = True):
        if "<think>" in response_content and "</think>" in response_content:
            start = response_content.find("<think>")
            end = response_content.find("</think>")
            think_text = response_content[start+7:end].strip()
            clean_content = response_content[end+8:].strip()
            if log_thought:
                logging.info(f"[AGENT_THOUGHT] {think_text}")
            return clean_content
        return response_content

    def execute_turn(self, session_id: int, current_state: dict, history: list):
        # Lọc bỏ <think> tags từ lịch sử trước khi gửi cho LLM
        cleaned_history = []
        for msg in history:
            if msg["role"] == "assistant":
                cleaned_history.append({"role": msg["role"], "content": self._parse_llm_response(msg["content"], log_thought=False)})
            else:
                cleaned_history.append(msg)
        self.conversation_history = cleaned_history

        tool_calls_this_turn = 0
        last_tool_name = None
        
        state_aware_system_prompt = self._augment_prompt_with_state(current_state)
        self.conversation_history.insert(0, {"role": "system", "content": state_aware_system_prompt})

        while tool_calls_this_turn < MAX_TOOL_CALLS_PER_TURN:
            logging.info("--- Gọi LLM ---")
            response = requests.post(
                OLLAMA_API_URL,
                json={"model": LLM_MODEL, "messages": self.conversation_history, "tools": self.tools, "stream": False},
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            message = response.json().get("message", {})
            self.conversation_history.append(message)

            tool_calls = message.get("tool_calls", [])
            if not tool_calls:
                self.conversation_history.pop(0)
                return message, last_tool_name

            logging.info(f"--- LLM yêu cầu {len(tool_calls)} tool call ---")
            for call in tool_calls:
                tool_calls_this_turn += 1
                func_info = call.get("function", {})
                tool_name = func_info.get("name")
                args = func_info.get("arguments", {})
                last_tool_name = tool_name

                # Tiêm session_id vào các tool cần nó
                if tool_name in ['complete_registration', 'update_conversation_state']:
                    logging.info(f"[DEBUG] Before overwrite, session_id from LLM: {args.get('session_id')}, correct session_id: {session_id}")
                    args['session_id'] = session_id
                    logging.info(f"[DEBUG] After overwrite, session_id in args: {args.get('session_id')}")

                logging.info(f"Thực thi tool: {tool_name}({json.dumps(args, ensure_ascii=False)})")
                func = get_function(tool_name)
                if not func:
                    tool_result = {"error": f"Không tìm thấy công cụ tên '{tool_name}'."}
                else:
                    try:
                        tool_result = func(**args)
                    except Exception as e:
                        logging.error(f"Lỗi khi chạy tool {tool_name}: {e}", exc_info=True)
                        tool_result = {"error": f"Lỗi khi chạy công cụ {tool_name}: {str(e)}"}
                
                logging.info(f"Kết quả từ tool {tool_name}: {tool_result}")
                self.conversation_history.append({"role": "tool", "content": tool_result})
        
        self.conversation_history.pop(0)
        logging.warning("Vượt quá số lần gọi công cụ cho phép trong một lượt.")
        return {"role": "assistant", "content": "Lỗi: Vượt quá số lần gọi công cụ cho phép trong một lượt."}, last_tool_name

    @staticmethod
    def start_chat():
        try:
            setup_database()
            customer_id = input("Vui lòng nhập Customer ID (ví dụ: facebook_12345): ")
            if not customer_id: return
            
            session_id = create_chat_session(customer_id)
            chatbot = ChatBot()

            logging.info(f"--- Chatbot đã khởi động cho session {session_id} ---")
            print("--- Chatbot CSKH TinZ (Stateful Agent - Agent-led State) ---")
            print("Nhập 'thoát' để kết thúc.")
            
            initial_greeting = "Xin chào! Tôi là trợ lý ảo của TinZ, tôi có thể giúp gì cho bạn hôm nay?"
            print(f"Bot: {initial_greeting}")
            log_message(session_id, "assistant", initial_greeting)

            while True:
                user_input = input("Bạn: ")
                log_message(session_id, "user", user_input)

                if user_input.strip().lower() in ["thoát", "bye"]: break
                
                current_state = get_session_state(session_id)
                history = get_chat_history(session_id)
                history.append({"role": "user", "content": user_input})
                
                response_message, last_tool_name = chatbot.execute_turn(session_id, current_state, history)
                
                raw_content = response_message.get("content", "(Lỗi: Không có nội dung trả lời)")
                log_message(session_id, "assistant", raw_content)
                
                clean_content = chatbot._parse_llm_response(raw_content, log_thought=True)
                print(f"Bot: {clean_content}")

                if last_tool_name == 'finish_session':
                    logging.info(f"--- Phiên đăng ký {session_id} hoàn tất ---")
                    print("Bot: Đăng ký của bạn đã được ghi nhận. Cảm ơn bạn!")
                    break
            
            logging.info(f"--- Người dùng kết thúc session {session_id} ---")
            print("Bot: Cảm ơn bạn đã sử dụng dịch vụ! Hẹn gặp lại!")

        except Exception as e:
            logging.error(f"Đã có lỗi không mong muốn xảy ra: {e}", exc_info=True)
            print(f"Đã có lỗi không mong muốn xảy ra. Vui lòng kiểm tra file chatbot_debug.log")

if __name__ == "__main__":
    ChatBot.start_chat()
