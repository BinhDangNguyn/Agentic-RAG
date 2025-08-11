import sys
import inspect
from dataclasses import dataclass
from typing import Optional, List
import pandas as pd
import os

# Đảm bảo đường dẫn đến tools.py được thêm vào
sys.path.append(os.path.abspath("."))  # hoặc thay "." bằng thư mục chứa tools.py

try:
    import tools
except ImportError:
    print("Không tìm thấy module 'tools.py'. Đảm bảo file nằm cùng thư mục hoặc sửa sys.path.")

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
            result = func()  # GỌI trực tiếp hàm để lấy dict return ra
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


# Gọi và in ra
workflow_steps = extract_tool_steps(tools)

df = pd.DataFrame([{
    "Step": s.name,
    "Prompt": s.prompt,
    "Expected Keywords": ", ".join(s.expected_true_answer),
    "Fallback": s.fallback_prompt,
    "Save Key": s.save_value or "-"
} for s in workflow_steps])

print(df)
# print(df.to_string(index=False))


