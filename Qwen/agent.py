import requests
import json
import sys
import inspect
import importlib
import logging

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
    """Tự động đọc tất cả các hàm trong file tools_new.py và tạo tool schema cho LLM."""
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
    """Lấy một hàm từ module tools bằng tên."""
    return getattr(tools_module, name, None)

class ChatBot:
    """Lớp ChatBot quản lý logic cốt lõi của agent."""
    def __init__(self):
        self.tools = build_tools_schema()
        self.system_prompt = self._load_system_prompt()
        self.conversation_history = []

    def _load_system_prompt(self):
        try:
            with open("D:/Python3.10/Code/Qwen/New_CSKH.txt", "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            logging.error("Lỗi: Không thể tìm thấy file 'New_CSKH.txt'.")
            sys.exit(1)

    def _augment_prompt_with_state(self, current_state: dict):
        """Thêm thông tin state vào system prompt để LLM biết ngữ cảnh."""
        state_summary = f"\n\n# THÔNG TIN TRẠNG THÁI HIỆN TẠI (DÀNH CHO BOT)\n- Bước hiện tại của quy trình: {current_state.get('current_step', 'chưa xác định')}\n- Các thông tin đã thu thập được: {json.dumps(current_state.get('collected_data', {}), ensure_ascii=False)}\n- Ghi nhớ thông tin này để không hỏi lại người dùng."
        return self.system_prompt + state_summary

    def _parse_llm_response(self, response_content: str):
        """Tách phần <think> ra khỏi nội dung và log nó."""
        if "<think>" in response_content and "</think>" in response_content:
            start = response_content.find("<think>")
            end = response_content.find("</think>")
            think_text = response_content[start+7:end].strip()
            clean_content = response_content[end+8:].strip()
            logging.info(f"[AGENT_THOUGHT] {think_text}")
            return clean_content
        return response_content

    def execute_turn(self, session_id: int, current_state: dict, history: list):
        """Thực hiện một lượt hội thoại hoàn chỉnh."""
        self.conversation_history = history
        tool_calls_this_turn = 0
        last_tool_name = None
        
        state_aware_system_prompt = self._augment_prompt_with_state(current_state)
        if self.conversation_history and self.conversation_history[0]["role"] == "system":
            self.conversation_history[0] = {"role": "system", "content": state_aware_system_prompt}
        else:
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
                return message, last_tool_name

            logging.info(f"--- LLM yêu cầu {len(tool_calls)} tool call ---")
            for call in tool_calls:
                tool_calls_this_turn += 1
                func_info = call.get("function", {})
                tool_name = func_info.get("name")
                last_tool_name = tool_name
                args = func_info.get("arguments", {})

                # Forcefully overwrite session_id to prevent the model from inventing one.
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
        
        logging.warning("Vượt quá số lần gọi công cụ cho phép trong một lượt.")
        return {"role": "assistant", "content": "Lỗi: Vượt quá số lần gọi công cụ cho phép trong một lượt."}, last_tool_name

