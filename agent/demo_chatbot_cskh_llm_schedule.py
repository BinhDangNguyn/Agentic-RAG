# coding: utf-8
SCHEDULE_TEXT = '''LỚP 80A: MOS 2019 TA
  - Bài mở đầu : 25/6/2025 | 18h-18h30
  - WORD (WORD 80A): 25/6/2025 | 18h30-20h
  - WORD (WORD 80A): 26/6/2025 | 18h30-20h
  - WORD (WORD 80A): 27/6/2025 | 18h30-20h
  - EXCEL (EXCEL 80A): 25/6/2025 | 20h15-21h45
  - EXCEL (EXCEL 80A): 26/6/2025 | 20h15-21h45
  - EXCEL (EXCEL 80A): 27/6/2025 | 20h15-21h45
  - PPT (PPT 80A): 29/6/2025 | 18h-20h
  - PPT (PPT 80A): 29/6/2025 | 20h-21h30
  - PPT (PPT 80A): 30/6/2025 | 18h-19h30

LỚP 80B: MOS 365 APPS
  - Bài mở đầu : 17/7/2025 | 18h-18h30
  - WORD (WORD 80B): 17/7/2025 | 18h30-20h
  - WORD (WORD 80B): 18/7/2025 | 18h30-20h
  - WORD (WORD 80B): 19/7/2025 | 18h30-20h
  - EXCEL (EXCEL 80B): 17/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80B): 18/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80B): 19/7/2025 | 20h15-21h45
  - PPT (PPT 80B): 21/7/2025 | 18h-20h
  - PPT (PPT 80B): 21/7/2025 | 20h-21h30
  - PPT (PPT 80B): 22/7/2025 | 18h-19h30

LỚP 80C: MOS 2019 TV
  - Bài mở đầu : 14/7/2025 | 18h-18h30
  - WORD (WORD 80C): 14/7/2025 | 18h30-20h
  - WORD (WORD 80C): 15/7/2025 | 18h30-20h
  - WORD (WORD 80C): 16/7/2025 | 18h30-20h
  - EXCEL (EXCEL 80C): 14/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80C): 15/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80C): 16/7/2025 | 20h15-21h45
  - PPT (PPT 80C): 20/7/2025 | 18h-20h
  - PPT (PPT 80C): 20/7/2025 | 20h-21h30
  - PPT (PPT 80C): 21/7/2025 | 18h-19h30

LỚP 80D: MOS 2019 TA
  - Bài mở đầu : 16/7/2025 | 18h-18h30
  - WORD (WORD 80D): 16/7/2025 | 18h30-20h
  - WORD (WORD 80D): 17/7/2025 | 18h30-20h
  - WORD (WORD 80D): 18/7/2025 | 18h30-20h
  - EXCEL (EXCEL 80D): 16/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80D): 17/7/2025 | 20h15-21h45
  - EXCEL (EXCEL 80D): 18/7/2025 | 20h15-21h45
  - PPT (PPT 80D): 21/7/2025 | 18h-20h
  - PPT (PPT 80D): 21/7/2025 | 20h-21h30
  - PPT (PPT 80D): 22/7/2025 | 18h-19h30'''


import importlib.util
import inspect
from dataclasses import dataclass
from typing import Optional, List
import requests

# Load tools.py
tools_path = 'tools.py'
spec = importlib.util.spec_from_file_location("tools", tools_path)
tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tools)

@dataclass
class ToolStep:
    name: str
    prompt: str
    expected_true_answer: List[str]
    fallback_prompt: str
    save_value: Optional[str]

def extract_tool_steps(module) -> List[ToolStep]:
    tool_steps = []
    for name, func in inspect.getmembers(module, inspect.isfunction):
        try:
            result = func()
            if isinstance(result, dict) and "prompt" in result:
                step = ToolStep(
                    name=result.get("name", name),
                    prompt=result["prompt"].strip(),
                    expected_true_answer=result.get("expected_true_answer", []),
                    fallback_prompt="; ".join(result.get("expected_false_answer", [])),
                    save_value=result.get("save_value", None)
                )
                tool_steps.append(step)
        except Exception as e:
            print(f"Lỗi khi xử lý hàm {name}: {e}")
    return tool_steps

class ChatSession:
    def __init__(self, tool_steps):
        self.tool_steps = tool_steps
        self.current_index = 0
        self.memory = {"schedule_text": SCHEDULE_TEXT}
        self.history = [{"role": "system", "content": "Bạn là chuyên viên tư vấn khách hàng TinZ. Hãy làm theo đúng từng bước quy trình."}]

    def current_step(self):
        return self.tool_steps[self.current_index]

    def next_step(self):
        if self.current_index < len(self.tool_steps) - 1:
            self.current_index += 1

    def update_memory(self, key, value):
        if key:
            self.memory[key] = value

    def get_prompt(self):
        step = self.current_step()
        return step.prompt.format(**self.memory)

    def is_valid_response(self, user_reply):
        step = self.current_step()
        return any(keyword.lower() in user_reply.lower() for keyword in step.expected_true_answer)

    def get_fallback(self):
        return self.current_step().fallback_prompt

    def query_llm(self):
        prompt = self.get_prompt()
        self.history.append({"role": "assistant", "content": prompt})

        res = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "gemma3:12b",
                "messages": self.history,
                "stream": False
            }
        )

        result = res.json()
        reply = result.get("message", {}).get("content", "")
        self.history.append({"role": "user", "content": reply})
        return reply

def run_chat():
    steps = extract_tool_steps(tools)
    session = ChatSession(steps)

    print("=== Bắt đầu quy trình chăm sóc khách hàng TinZ ===\n")

    while session.current_index < len(steps):
        prompt = session.get_prompt()
        print(f"[BOT]: {prompt}")
        user_reply = input("[USER]: ")

        session.history.append({"role": "user", "content": user_reply})

        if session.is_valid_response(user_reply):
            step = session.current_step()
            if step.save_value:
                session.update_memory(step.save_value, user_reply)
            session.next_step()
        else:
            fallback = session.get_fallback()
            session.history.append({"role": "assistant", "content": fallback})
            print(f"[BOT]: {fallback}")

    print("\n[BOT]: Quy trình hoàn tất. Cảm ơn bạn!")

if __name__ == "__main__":
    run_chat()
