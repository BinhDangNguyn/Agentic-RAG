import requests
import json
import importlib
import inspect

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

    def call_llm(self):
        response = requests.post(
            OLLAMA_API_URL,
            json={"model": LLM_MODEL, "messages": self.history, "tools": self.tools, "stream": False},
            headers={"Content-Type": "application/json"},
        ).json()

        message = response.get("message", {})
        tool_calls = message.get("tool_calls", [])

        if tool_calls:
            for call in tool_calls:
                tool_name = call["function"]["name"]
                args = call["function"].get("arguments", {})
                func = get_function(tool_name)
                if func:
                    result = func(**args) if args else func()
                    self.history.append({"role": "tool", "name": tool_name, "content": json.dumps(result, ensure_ascii=False)})
                    return self.call_llm()
        return message

    def chat(self):
        print("=== Chatbot CSKH TinZ ===")
        while True:
            user_input = input("Bạn: ")
            if user_input.lower() in ["exit", "quit", "thoát"]:
                break
            self.history.append({"role": "user", "content": user_input})
            reply = self.call_llm()
            print(f"Bot: {reply.get('content', '')}")

if __name__ == "__main__":
    ChatBot().chat()
