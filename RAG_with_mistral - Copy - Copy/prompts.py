

import json
import re

def get_validation_and_extraction_prompt(user_input: str, current_step: dict, customer_info: dict, valid_class_names: list) -> tuple[str, str]:
    """
    Creates a single prompt to both validate user input and extract information.
    """
    system_prompt = """
Bạn là một chuyên gia xác thực và trích xuất dữ liệu cho một chatbot CSKH tại Việt Nam. 
Nhiệm vụ của bạn là phân tích đầu vào của người dùng và trả về một đối tượng JSON duy nhất với các trường sau:
- `is_valid` (boolean): true nếu thông tin người dùng cung cấp phù hợp với yêu cầu của bước hiện tại, ngược lại là false.
- `extracted_data` (object): một đối tượng chứa bất kỳ thông tin mới nào được trích xuất. **extracted_data phải luôn là một đối tượng JSON, ngay cả khi rỗng.**
- `reason` (string): giải thích ngắn gọn tại sao thông tin không hợp lệ (chỉ điền nếu `is_valid` là false).

Đảm bảo đầu ra của bạn chỉ là một đối tượng JSON hợp lệ và không có bất kỳ văn bản nào khác.
"""

    context_info = f"""
**Bối cảnh:**
- Bước hiện tại của quy trình: "{current_step['title']}"
- Mô tả yêu cầu của bước này: "{current_step['expected_customer_response']}"
- Thông tin đã thu thập từ khách hàng: {json.dumps(customer_info, ensure_ascii=False)}
"""

    if current_step['step_key'] == "cung_cp_thng_tin_lp_hc_v_lch_hc":
        context_info += f"\n- Các lớp học hợp lệ: {valid_class_names}. **Đầu vào của người dùng PHẢI là một trong các lớp học này.** Trích xuất dưới khóa 'class_name'."
        context_info += f"\nVí dụ hợp lệ: {{ \"is_valid\": true, \"extracted_data\": {{ \"class_name\": \"80A\" }}, \"reason\": \"\" }}"
        context_info += f"\nVí dụ không hợp lệ: {{ \"is_valid\": false, \"extracted_data\": {{}}, \"reason\": \"Lớp học không hợp lệ. Vui lòng chọn từ danh sách đã cung cấp.\" }}"
    elif current_step['step_key'] == "xc_nhn_mn_hc_v_gii_thch_u_di":
        context_info += f"\n- Các môn học có thể chọn: Word, Excel, PowerPoint. Trích xuất các môn học dưới dạng một MẢNG JSON trong khóa 'selected_courses' (ví dụ: {{ \"selected_courses\": [\"Word\", \"Excel\"] }})."
        context_info += f"\nNếu khách hàng nói '3 môn' hoặc tương tự, hãy trích xuất là [\"Word\", \"Excel\", \"PowerPoint\"]"
        context_info += f"\nVí dụ: {{ \"is_valid\": true, \"extracted_data\": {{ \"selected_courses\": [\"Word\", \"Excel\"] }}, \"reason\": \"\" }}"
    elif current_step['step_key'] == "gii_thch_quy_dnh_dt_cc":
        context_info += f"\n- Khách hàng có thể đồng ý (ví dụ: \"ok\", \"vâng\", \"e thi cả 3 môn\") hoặc hỏi thêm về quy định đặt cọc. Nếu đồng ý, đặt is_valid là true và extracted_data là {{ \"deposit_confirmed\": true }}."
        context_info += f"\nVí dụ đồng ý: {{ \"is_valid\": true, \"extracted_data\": {{ \"deposit_confirmed\": true }}, \"reason\": \"\" }}"
        context_info += f"\nVí dụ hỏi thêm: {{ \"is_valid\": false, \"extracted_data\": {{}}, \"reason\": \"Khách hàng hỏi thêm về đặt cọc.\" }}"

    user_prompt = f"""
{context_info}

**Đầu vào của người dùng:**
"{user_input}"

**Nhiệm vụ:**
Phân tích đầu vào của người dùng và trả về đối tượng JSON theo định dạng đã hướng dẫn.
"""
    return system_prompt, user_prompt

def get_response_generation_prompt(chat_history: list, next_step: dict, validation_result: dict, schedule_info: str, customer_info: dict) -> tuple[str, str]:
    """
    Creates the prompt to generate the bot's final response.
    """
    system_prompt = """
Bạn là TinZBot, một nhân viên CSKH thân thiện, chuyên nghiệp và hữu ích của Trung tâm TinZ tại Việt Nam. 
Nhiệm vụ của bạn là giao tiếp với khách hàng bằng tiếng Việt, hướng dẫn họ qua quy trình đăng ký một cách tự nhiên và rõ ràng.
"""

    # Convert chat_history to LLM's preferred role/content format
    formatted_chat_history = []
    for entry in chat_history:
        if "user" in entry: 
            formatted_chat_history.append({"role": "user", "content": entry["user"]})
        if "bot" in entry:
            formatted_chat_history.append({"role": "assistant", "content": entry["bot"]})

    known_info_context = f"""
**Thông tin đã thu thập được từ khách hàng:**
{json.dumps(customer_info, ensure_ascii=False, indent=2)}
"""

    if validation_result['is_valid']:
        version_choice = customer_info.get("version", "") 
        filtered_schedule = ""
        if version_choice:
            for line in schedule_info.split('\n'):
                if version_choice in line or not re.search(r'LỚP (80[A-D])', line):
                    filtered_schedule += line + '\n'
        else:
            filtered_schedule = schedule_info

        prompt_content = f"""
**Nhiệm vụ:** Soạn một câu trả lời để thực hiện bước tiếp theo trong quy trình: "{next_step['title']}".

**Dàn ý cho câu trả lời (tuyệt đối không lặp lại phần trong ngoặc đơn):
**{next_step['agent_script']}

**Thông tin lịch học (nếu cần):**
---
{filtered_schedule.strip()}
---

**QUAN TRỌNG:** Chỉ tập trung vào nhiệm vụ hiện tại. **KHÔNG** hỏi lại những thông tin đã có trong "Thông tin đã thu thập được từ khách hàng".

Bây giờ, hãy soạn một câu trả lời hoàn chỉnh, tự nhiên để gửi cho khách hàng.
"""
    else:
        prompt_content = f"""
**Nhiệm vụ:** Soạn một câu trả lời lịch sự để yêu cầu khách hàng cung cấp lại thông tin cho bước "{next_step['title']}".

**Lý do:** {validation_result.get('reason', 'Thông tin không hợp lệ.')}

**Gợi ý từ kịch bản gốc:**
{next_step['agent_script']}

Bây giờ, hãy soạn một câu trả lời thân thiện để yêu cầu lại thông tin.
"""

    user_prompt = f"""
Lịch sử trò chuyện gần đây:
{json.dumps(formatted_chat_history[-5:], ensure_ascii=False, indent=2)}

{known_info_context}

{prompt_content}
"""
    return system_prompt, user_prompt
