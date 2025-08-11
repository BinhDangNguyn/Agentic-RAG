import json
import re
from state_manager import get_or_create_customer, update_customer_journey, append_to_chat_log
from process_manager import parse_cskh_process_to_json
from llm_wrapper import get_ollama_response
from prompts import get_validation_and_extraction_prompt, get_response_generation_prompt
from logger import log_interaction, log_bot_action, log_debug

class ChatController:
    def __init__(self):
        log_debug("Initializing Corrected ChatController...")
        self.process_data = parse_cskh_process_to_json()
        if not self.process_data or not self.process_data['steps']:
            log_debug("CRITICAL: Failed to load or parse CSKH process.")
            raise Exception("Không thể tải hoặc phân tích quy trình CSKH.")
        self.process_steps = self.process_data['steps']
        self.schedule_info = self.process_data['schedule_info']
        self.valid_class_names = self.process_data['valid_class_names'] # New: valid class names
        log_debug(f"Successfully loaded {len(self.process_steps)} steps.")
        log_debug(f"Valid class names: {self.valid_class_names}")

    def get_step_by_key(self, step_key):
        for step in self.process_steps:
            if step['step_key'] == step_key:
                return step
        return self.process_steps[0]

    def handle_user_message(self, customer_id: str, user_input: str) -> str:
        log_debug(f"\n--- New Message [Customer: {customer_id}] ---")
        log_debug(f"User Input: {user_input}")

        # 1. Get current state
        journey = get_or_create_customer(customer_id)
        chat_history = journey.get('chat_log', [])
        customer_info = journey.get('customer_info', {})
        current_step_key = journey.get('current_step_key', self.process_steps[0]['step_key'])
        current_step = self.get_step_by_key(current_step_key)
        log_debug(f"Current step: {current_step_key}")

        # 2. On the first message, the bot speaks first. No validation needed.
        if not chat_history:
            log_debug("First message. Bot will greet and ask the first question.")
            validation_result = {"is_valid": False, "reason": "Initial greeting."}
        else:
            # 3. For subsequent messages, validate the user's input against the current step.
            log_debug("Sending to LLM for validation and extraction...")
            system_prompt, user_prompt = get_validation_and_extraction_prompt(user_input, current_step, customer_info, self.valid_class_names)
            llm_response = get_ollama_response(system_prompt, user_prompt)
            try:
                json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
                parsed_llm_response = json.loads(json_match.group(0)) if json_match else {"is_valid": False, "reason": "Invalid JSON response from LLM."}
                
                # Ensure extracted_data is always a dictionary
                if not isinstance(parsed_llm_response.get('extracted_data'), dict):
                    parsed_llm_response['extracted_data'] = {}
                
                validation_result = parsed_llm_response

            except json.JSONDecodeError:
                log_debug(f"ERROR: Could not decode JSON from LLM: {llm_response}")
                validation_result = {"is_valid": False, "reason": "Lỗi hệ thống, không thể phân tích phản hồi."}
        log_debug(f"Validation result: {validation_result}")

        # 4. Determine the step for the bot to talk about.
        step_for_response = current_step
        if validation_result["is_valid"]:
            # If validation passed, update info and advance the state for the *next* turn.
            if validation_result.get('extracted_data'):
                customer_info.update(validation_result['extracted_data'])
                update_customer_journey(customer_id, {"customer_info": customer_info})
            
            current_index = self.process_steps.index(current_step)
            if current_index + 1 < len(self.process_steps):
                next_step_key = self.process_steps[current_index + 1]['step_key']
                update_customer_journey(customer_id, {"current_step_key": next_step_key})
                # The bot will talk about the *next* step now.
                step_for_response = self.get_step_by_key(next_step_key)
            else:
                # Process is complete.
                update_customer_journey(customer_id, {"current_step_key": "PROCESS_COMPLETE"})
                step_for_response = {"step_key": "PROCESS_COMPLETE", "title": "Hoàn thành", "agent_script": "Cảm ơn bạn đã đăng ký!"}
        
        log_debug(f"Step for response generation: {step_for_response['step_key']}")

        # 5. Generate Bot Response.
        system_prompt, user_prompt = get_response_generation_prompt(chat_history, step_for_response, validation_result, self.schedule_info, customer_info)
        bot_response = get_ollama_response(system_prompt, user_prompt)

        # 6. Log and return.
        append_to_chat_log(customer_id, user_input, bot_response)
        log_interaction(customer_id, user_input, bot_response)
        log_debug(f"Final Bot Response: {bot_response}")
        log_debug("--- End Message ---\n")
        return bot_response

# Singleton instance
chat_controller = ChatController()

def handle_user_message(customer_id: str, raw_message: str) -> str:
    return chat_controller.handle_user_message(customer_id, raw_message)