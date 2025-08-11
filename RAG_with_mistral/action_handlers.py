# action_handlers.py
from state_manager import update_step_flag
from llm_wrapper import get_ollama_response # Import LLM
import re
import json # Import json for parsing LLM output
from logger import log_bot_action

# Combined action: Greet the user and ask for their preferred MOS version.
def greet_and_ask_version(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "greet_and_ask_version", "user_input": user_input})
    update_step_flag(customer_id, "step_1_greeting", "greeted")
    update_step_flag(customer_id, "step_2_version_interest", "asked")
    return {"status": "success"}

# Action: Record version choice and provide schedule.
def record_version_and_provide_schedule(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "record_version_and_provide_schedule", "user_input": user_input})
    version_match = re.search(r"\b(2019|365)\b", user_input)
    if version_match:
        version_choice = version_match.group(1)
        update_step_flag(customer_id, "step_2_version_selected", version_choice)
        log_bot_action(customer_id, "version_selected", {"version": version_choice})
    
    update_step_flag(customer_id, "step_3_schedule_sent", "sent")
    return {"status": "success"}

# Action: Record class choice.
def record_class_choice(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "record_class_choice", "user_input": user_input})
    class_match = re.search(r"\b(80[A-D])\b", user_input, re.IGNORECASE)
    if class_match:
        class_choice = class_match.group(1).upper()
        update_step_flag(customer_id, "step_6_class_choice", class_choice)
        log_bot_action(customer_id, "class_selected", {"class": class_choice})
    else:
        update_step_flag(customer_id, "step_6_class_choice", "asked") # Mark as asked if no class is chosen
        log_bot_action(customer_id, "class_selection_failed", {"user_input": user_input})
    return {"status": "success"}

# --- Remaining original actions ---



def ask_which_subjects(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "ask_which_subjects", "user_input": user_input})
    subjects_chosen = user_input.strip()
    update_step_flag(customer_id, "step_7_subjects_registered", subjects_chosen)
    log_bot_action(customer_id, "subjects_registered", {"subjects": subjects_chosen})
    return {"status": "success"}

def request_customer_info(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "request_customer_info", "user_input": user_input})
    # Prompt the LLM to extract structured information
    extraction_prompt = f"""
    Bạn là một trợ lý trích xuất thông tin. Nhiệm vụ của bạn là trích xuất các thông tin sau từ đoạn văn của khách hàng:
    - Họ và tên (name)
    - Email (email)
    - Số điện thoại (phone)
    - Tên trường (school)
    - Ngày sinh (dob) - định dạng DD/MM/YYYY
    - Số CCCD (cccd)
    - Địa chỉ (address)

    Trả về kết quả dưới dạng đối tượng JSON. Nếu một thông tin không có trong đoạn văn, hãy đặt giá trị là null.
    Đảm bảo đầu ra chỉ là đối tượng JSON, không có văn bản hay ký tự thừa nào khác.

    Đoạn văn của khách hàng: "{user_input}"

    Ví dụ:
    Input: "Tên tôi là Nguyễn Văn A, email nva@example.com, SĐT 0912345678. Tôi học Bách Khoa. Sinh 01/01/2000, CCCD 123456789012. Địa chỉ: Số 1, đường C, Hà Nội."
    Output: {{\"name\": \"Nguyễn Văn A\", \"email\": \"nva@example.com\", \"phone\": \"0912345678\", \"school\": \"Bách Khoa\", \"dob\": \"01/01/2000\", \"cccd\": \"123456789012\", \"address\": \"Số 1, đường C, Hà Nội.\"}}

    Input: "{user_input}"
    Output:
    """
    
    llm_response = get_ollama_response(extraction_prompt)
    log_bot_action(customer_id, "llm_extraction_response", {"prompt": extraction_prompt, "response": llm_response})
    
    # Strip markdown code block if present
    # Use regex to find the JSON object within the response
    json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
    
    if json_match:
        json_string = json_match.group(0)
        try:
            customer_data = json.loads(json_string)
            log_bot_action(customer_id, "customer_info_extracted", {"data": customer_data})
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON from LLM: {json_string}\nError: {e}")
            customer_data = {} # Fallback to empty dict if parsing fails
            log_bot_action(customer_id, "customer_info_extraction_failed", {"error": str(e), "raw_response": llm_response})
    else:
        print(f"No JSON object found in LLM response: {llm_response}")
        customer_data = {} # Fallback if no JSON is found at all
        log_bot_action(customer_id, "customer_info_extraction_failed", {"error": "No JSON found", "raw_response": llm_response})

    # Update the customer_info JSONB column
    update_step_flag(customer_id, "customer_info", customer_data)
    return {"status": "success"}

def explain_deposit(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "explain_deposit", "user_input": user_input})
    update_step_flag(customer_id, "step_9_deposit_explained", "explained")
    return {"status": "success"}

def provide_payment_details(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "provide_payment_details", "user_input": user_input})
    update_step_flag(customer_id, "step_10_payment_details_sent", "sent")
    return {"status": "success"}

def request_sharing_proof(customer_id, user_input):
    log_bot_action(customer_id, "action_handler_start", {"action": "request_sharing_proof", "user_input": user_input})
    update_step_flag(customer_id, "step_11_share_proof_received", "asked")
    return {"status": "success"}

def confirm_registration(customer_id, user_input):
    update_step_flag(customer_id, "step_12_confirmation_sent", "confirmed")
    update_step_flag(customer_id, "purchase_status", "COMPLETED")
    return {"status": "success"}