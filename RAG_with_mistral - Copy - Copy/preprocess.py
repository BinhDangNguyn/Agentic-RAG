# preprocess.py
import re

def clean_text(raw_message: str) -> str:
    """Loại bỏ khoảng trắng thừa, escape ký tự đặc biệt."""
    text = raw_message.strip()
    text = re.sub(r'\s+', ' ', text)
    return text

def validate_step_input(action_name: str, text: str) -> str | None:
    """
    Rule-based kiểm tra xem user_input có đạt yêu cầu cho từng bước hay không.
    Trả về câu hỏi follow-up nếu chưa đạt, hoặc None nếu OK.
    """
    if action_name == "record_version_and_provide_schedule":
        if not re.search(r"\b(2019|365)\b", text):
            return "Bạn quan tâm phiên bản MOS 2019 hay MOS 365?"
    elif action_name == "record_class_choice":
        if not re.search(r"\b(80[A-D])\b", text, re.IGNORECASE):
            return "Vui lòng chọn một mã lớp hợp lệ (ví dụ: 80A, 80B, 80C, 80D)."
    return None