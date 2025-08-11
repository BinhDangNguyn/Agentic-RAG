from llm_wrapper import get_ollama_response
from prompts import get_validation_prompt
from logger import log_debug
import json
import re

def validate_user_input(customer_id: str, user_input: str, current_step: dict, customer_info: dict) -> dict:
    log_debug(f"[ValidationAgent] Starting for customer {customer_id} at step '{current_step['step_key']}'.")
    system_prompt, user_prompt = get_validation_prompt(
        user_input=user_input,
        step_title=current_step['title'],
        expected_response=current_step['expected_customer_response'],
        current_data=customer_info
    )

    llm_response = get_ollama_response(system_prompt, user_prompt)

    try:
        json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
        if json_match:
            validation_result = json.loads(json_match.group(0))
            log_debug(f"[ValidationAgent] Parsed result: {validation_result}")
        else:
            log_debug(f"[ValidationAgent] Could not parse JSON from response: {llm_response}")
            validation_result = {'is_valid': False, 'reason': 'Không thể xác thực thông tin của bạn lúc này.'}

    except json.JSONDecodeError:
        log_debug(f"[ValidationAgent] Failed to decode JSON: {llm_response}")
        validation_result = {'is_valid': False, 'reason': 'Hệ thống đang gặp sự cố nhỏ, vui lòng thử lại.'}

    return validation_result