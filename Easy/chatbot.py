import requests
import json
import inspect
import importlib

OLLAMA_API_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "qwen3:8b"

TOOLS_MODULE = "tools"
tools_module = importlib.import_module(TOOLS_MODULE)


def build_tools_schema():
    tool_schemas = []
    for name, func in inspect.getmembers(tools_module, inspect.isfunction):
        if name.startswith("_"):
            continue
        sig = inspect.signature(func)
        params = {"type": "object", "properties": {}, "required": []}
        for param in sig.parameters.values():
            params["properties"][param.name] = {"type": "string"}
            params["required"].append(param.name)
        schema = {"type": "function", "function": {"name": name, "description": func.__doc__ or ""}}
        if params["properties"]:
            schema["function"]["parameters"] = params
        tool_schemas.append(schema)
    return tool_schemas


def get_function(name):
    return getattr(tools_module, name, None)


class ChatBot:
    def __init__(self):
        self.tools = build_tools_schema()
        with open("D:/Python3.10/Code/Easy/cskh.txt", "r", encoding="utf-8") as f:
            self.system_prompt = f.read()
        self.history = [{"role": "system", "content": self.system_prompt}]

        print("\n=== DEBUG: ChatBot khởi tạo ===")
        print(f"- Model: {LLM_MODEL}")
        print(f"- Tools loaded: {[t['function']['name'] for t in self.tools]}")
        print("================================\n")

    def _call_llm(self, depth=0, max_depth=10):
        if depth > max_depth:
            print("DEBUG: Vượt quá số lần gọi tool!")
            return {"role": "assistant", "content": "Quy trình bị lặp quá nhiều lần."}

        print(f"\n=== DEBUG: Gọi model (Depth {depth}) ===")
        print("Messages gửi lên:")
        for msg in self.history:
            print(f"  {msg}")

        try:
            response = requests.post(
                OLLAMA_API_URL,
                json={"model": LLM_MODEL, "messages": self.history, "tools": self.tools, "stream": False},
                headers={"Content-Type": "application/json"},
            ).json()

            print("\n=== DEBUG RAW RESPONSE ===")
            print(json.dumps(response, ensure_ascii=False, indent=2))

            message = response.get("message", {})
            tool_calls = message.get("tool_calls", [])

            # Nếu model gọi tool
            if tool_calls:
                for call in tool_calls:
                    func_info = call.get("function", {})
                    tool_name = func_info.get("name")
                    args = func_info.get("arguments", {})

                    print(f"\n=== DEBUG: Model yêu cầu gọi tool ===")
                    print(f"- Tool: {tool_name}")
                    print(f"- Args: {args}")

                    func = get_function(tool_name)
                    if not func:
                        print(f"DEBUG: Tool {tool_name} không tồn tại.")
                        return {"role": "assistant", "content": f"Tool {tool_name} không tồn tại."}

                    try:
                        sig = inspect.signature(func)
                        if len(sig.parameters) == 0:
                            result = func()
                        else:
                            result = func(**args)
                    except Exception as e:
                        result = {"error": str(e)}
                        print(f"DEBUG: Lỗi khi chạy tool {tool_name}: {e}")

                    print(f"DEBUG: Kết quả tool {tool_name}:")
                    print(json.dumps(result, ensure_ascii=False, indent=2))

                    self.history.append(
                        {"role": "tool", "name": tool_name, "content": json.dumps(result, ensure_ascii=False)}
                    )

                    # Sau khi confirm_registration → in dữ liệu cuối cùng
                    if tool_name == "confirm_registration":
                        print("\n=== DEBUG: Xác nhận đăng ký xong, chuẩn bị finish_session ===")
                        final_data = self._prepare_final_data()
                        finish_func = get_function("finish_session")
                        finish_result = finish_func(**final_data)
                        print("\n===== PHIÊN CSKH HOÀN THÀNH =====")
                        print(json.dumps(finish_result, ensure_ascii=False, indent=2))
                        return {"role": "assistant", "content": "Phiên CSKH đã hoàn thành. Cảm ơn bạn!"}

                    return self._call_llm(depth + 1, max_depth)

            return message

        except Exception as e:
            print(f"DEBUG: Lỗi khi gọi model -> {e}")
            return {"role": "assistant", "content": "Lỗi hệ thống."}

    def _prepare_final_data(self):
        print("\n=== DEBUG: Đang gom dữ liệu từ conversation_history ===")
        final_data = {}
        for m in self.history:
            if m["role"] == "tool":
                try:
                    content = json.loads(m["content"])
                    if isinstance(content, dict):
                        final_data.update(content)
                except:
                    pass
        print("DEBUG: Final data gom được:")
        print(json.dumps(final_data, ensure_ascii=False, indent=2))
        return final_data

    def chat(self):
        print("=== Chatbot CSKH TinZ ===\n")
        while True:
            user_input = input("Bạn: ")
            if user_input.strip().lower() in ["exit", "quit", "thoát"]:
                print("DEBUG: Người dùng thoát.")
                break
            self.history.append({"role": "user", "content": user_input})
            response = self._call_llm()
            print(f"\nBot: {response.get('content', '')}")


if __name__ == "__main__":
    bot = ChatBot()
    bot.chat()
