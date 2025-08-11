

import json
import re
from llm_wrapper import get_ollama_response
from prompt_templates import PROMPT_TEMPLATES

def supervise_input(
    customer_id: str,
    user_input: str,
    journey: dict,
    expected_action_name: str,
    chat_history: str
) -> dict:
    """
    Supervises user input, validating it against the expected next action
    and determining if the user is off-track.
    Returns a dictionary with status (valid, invalid_input, off_track) and a suggested response.
    """

    # Summarize relevant journey flags for the LLM
    journey_summary = {
        "step_1_greeting": journey.get("step_1_greeting"),
        "step_2_version_selected": journey.get("step_2_version_selected"),
        "step_6_class_choice": journey.get("step_6_class_choice"),
        "step_7_subjects_registered": journey.get("step_7_subjects_registered"),
        "customer_info": bool(journey.get("customer_info", {}).get("name")), # True if name exists
        "step_9_deposit_explained": journey.get("step_9_deposit_explained"),
        "step_10_payment_details_sent": journey.get("step_10_payment_details_sent"),
        "step_11_share_proof_received": journey.get("step_11_share_proof_received"),
    }

    prompt = PROMPT_TEMPLATES["supervisor_agent"](
        user_input=user_input,
        journey_summary=journey_summary,
        expected_action_name=expected_action_name,
        chat_history=chat_history
    )

    llm_response = get_ollama_response(prompt)

    # Extract JSON from LLM response
    json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
    if json_match:
        try:
            supervisor_decision = json.loads(json_match.group(0))
            return supervisor_decision
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON from supervisor LLM: {llm_response}\nError: {e}")
            return {"status": "error", "suggested_response": "Xin lỗi, có lỗi xảy ra trong quá trình xử lý. Vui lòng thử lại."}
    else:
        print(f"No JSON object found in supervisor LLM response: {llm_response}")
        return {"status": "error", "suggested_response": "Xin lỗi, tôi không thể hiểu yêu cầu của bạn. Vui lòng thử lại."} 
