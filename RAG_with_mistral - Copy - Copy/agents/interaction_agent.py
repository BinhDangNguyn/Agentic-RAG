
from llm_wrapper import get_ollama_response
from prompts import get_interaction_prompt
from logger import log_debug

def generate_bot_response(customer_id: str, chat_history: list, current_step: dict, validation_result: dict, schedule_info: str, customer_info: dict) -> str:
    log_debug(f"[InteractionAgent] Starting for customer {customer_id} for step '{current_step['step_key']}'.")
    log_debug(f"[InteractionAgent] Validation result was: {validation_result}")
    
    system_prompt, user_prompt = get_interaction_prompt(
        chat_history=chat_history,
        step_title=current_step['title'],
        agent_script=current_step['agent_script'],
        validation_result=validation_result,
        schedule_info=schedule_info,
        customer_info=customer_info
    )

    response = get_ollama_response(system_prompt, user_prompt)
    log_debug(f"[InteractionAgent] Generated response: {response}")
    return response
