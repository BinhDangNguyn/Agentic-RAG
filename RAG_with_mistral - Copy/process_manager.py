

import re
import json
from config import FULL_PROCESS_FILE

def parse_cskh_process_to_json():
    """
    Parses the raw text file of the CSKH process into a structured JSON object.
    This version uses a more robust, multi-pass parsing strategy.
    """
    try:
        with open(FULL_PROCESS_FILE, 'r', encoding='utf-8') as f:
            full_process_text = f.read()
    except Exception as e:
        print(f"Lỗi nghiêm trọng: Không thể đọc file quy trình tại {FULL_PROCESS_FILE}. Lỗi: {e}")
        return None

    steps = []
    step_blocks = full_process_text.split('**BƯỚC ')[1:]

    if not step_blocks:
        print("Lỗi: Không tìm thấy khối '**BƯỚC ' nào trong file quy trình. Kiểm tra lại định dạng file.")
        return {"process_name": "Empty", "version": "0", "steps": [], "schedule_info": ""}

    for i, block in enumerate(step_blocks):
        lines = block.strip().split('\n')
        title_line = lines[0]
        step_title_match = re.search(r'\d+:\s*(.*?)\*\*', title_line)
        step_title = step_title_match.group(1).strip() if step_title_match else f"Step {i + 1}"

        agent_script_match = re.search(r'\*\*Agent nói:\*\*\s*(.*?)(?=\n\*\s+\*\*Khách hàng|\Z)', block, re.DOTALL)
        agent_script = agent_script_match.group(1).strip() if agent_script_match else ""

        customer_response_match = re.search(r'\*\*Khách hàng phản hồi \(dự kiến\):\*\*\s*(.*?)(?=\n\*\*BƯỚC|\Z)', block, re.DOTALL)
        customer_response = customer_response_match.group(1).strip() if customer_response_match else ""

        # Consistent key generation
        step_key = step_title.lower() \
            .replace('đ', 'd') \
            .replace(' ', '_') \
            .replace('(', '') \
            .replace(')', '')
        step_key = re.sub(r'[^a-z0-9_]', '', step_key)

        steps.append({
            "step_id": i + 1,
            "step_key": step_key,
            "title": step_title,
            "agent_script": agent_script,
            "expected_customer_response": customer_response
        })

    schedule_match = re.search(r"--- LỊCH HỌC MOS HIỆN TẠI ---\n(.*?)\n---", full_process_text, re.DOTALL)
    schedule_text = schedule_match.group(1).strip() if schedule_match else "Không tìm thấy lịch học."

    # Extract class names from the schedule text
    class_names = re.findall(r'LỚP (80[A-D])', schedule_text)
    
    process_data = {
        "process_name": "TinZ CSKH Registration",
        "version": "1.3", # Updated version
        "steps": steps,
        "schedule_info": schedule_text,
        "valid_class_names": class_names # New field
    }

    return process_data

if __name__ == '__main__':
    structured_process = parse_cskh_process_to_json()
    if structured_process:
        print(json.dumps(structured_process, indent=4, ensure_ascii=False))

