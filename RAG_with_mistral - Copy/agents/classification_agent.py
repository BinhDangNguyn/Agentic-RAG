from llm_wrapper import get_ollama_response
from prompts import get_classification_prompt
from logger import log_debug
import json
import re

def classify_user_intent(customer_id: str, user_input: str, chat_history: list, process_steps: list) -> str:
    log_debug(f"[ClassificationAgent] Starting for customer {customer_id}.")
    step_options = [f'{step["step_key"]}: {step["title"]}' for step in process_steps]
    
    system_prompt, user_prompt = get_classification_prompt(
        user_input=user_input,
        chat_history=chat_history,
        step_options=step_options
    )

    llm_response = get_ollama_response(system_prompt, user_prompt)

    for step in process_steps:
        if step["step_key"] in llm_response:
            log_debug(f"[ClassificationAgent] Found step_key: {step['step_key']}")
            return step["step_key"]
    
    fallback_key = process_steps[0]["step_key"]
    log_debug(f"[ClassificationAgent] Could not find a valid step_key in response. Falling back to: {fallback_key}")
    return fallback_key