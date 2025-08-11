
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
            print(f"Error in function {name}: {e}")
    return tool_steps

class CustomerCareAgent:
    def __init__(self, steps: List[ToolStep]):
        self.steps = steps
        self.index = 0
        self.memory = {}
        self.history = [{"role": "system", "content": "You are a professional customer care agent. Follow the process step by step and validate user inputs based on the defined rules."}]

    def current_step(self) -> ToolStep:
        return self.steps[self.index]

    def is_input_valid(self, user_input: str) -> bool:
        step = self.current_step()
        return any(keyword.lower() in user_input.lower() for keyword in step.expected_true_answer)

    def fill_prompt(self, prompt: str) -> str:
        try:
            return prompt.format(**self.memory)
        except KeyError:
            return prompt

    def handle_user_input(self, user_input: str):
        step = self.current_step()
        if step.save_value:
            if self.is_input_valid(user_input):
                self.memory[step.save_value] = user_input
                self.index += 1
            else:
                self.history.append({"role": "assistant", "content": step.fallback_prompt})
                print(f"[BOT]: {step.fallback_prompt}")
        else:
            self.index += 1  # No save_value required, move to next step

    def run(self):
        while self.index < len(self.steps):
            step = self.current_step()
            prompt = self.fill_prompt(step.prompt)
            self.history.append({"role": "assistant", "content": prompt})
            print(f"[BOT]: {prompt}")

            user_input = input("[USER]: ")
            self.history.append({"role": "user", "content": user_input})
            self.handle_user_input(user_input)

        print("\n[BOT]: Thank you! Your registration process is completed.")

def main():
    steps = extract_tool_steps(tools)
    agent = CustomerCareAgent(steps)
    agent.run()

if __name__ == "__main__":
    main()
