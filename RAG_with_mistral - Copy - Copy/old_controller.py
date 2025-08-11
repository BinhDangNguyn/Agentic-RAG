# controller.py
from preprocess import clean_text, validate_step_input
from state_manager import get_or_create_customer, append_to_chat_log
from prompt_templates import PROMPT_TEMPLATES
from action_handlers import *
from llm_wrapper import get_ollama_response
import re

# Updated step order to reflect the new, more efficient flow and logical flag mapping
STEP_ORDER = [
    ("greet_and_ask_version", "step_1_greeting"),
    ("record_version_and_provide_schedule", "step_2_version_selected"),
    ("ask_which_subjects", "step_7_subjects_registered"), # Flag for subjects being registered
    ("request_customer_info", "step_8_info_provided"), # Flag for customer info being provided
    ("explain_promo", "step_5_promo_info_sent"), # Promo can be explained at any point, but let's put it here for now
    ("explain_deposit", "step_9_deposit_explained"), # Flag for deposit being explained
    ("provide_payment_details", "step_10_payment_details_sent"), # Flag for payment details sent
    ("request_sharing_proof", "step_11_share_proof_received"), # Flag for sharing proof requested
    ("confirm_registration", "step_12_confirmation_sent"), # Flag for confirmation sent
]

# Updated tools mapping (no change here)
TOOLS = {
    "greet_and_ask_version": greet_and_ask_version,
    "record_version_and_provide_schedule": record_version_and_provide_schedule,
    # "explain_promo": explain_promo,
    "ask_which_subjects": ask_which_subjects,
    "request_customer_info": request_customer_info,
    "explain_deposit": explain_deposit,
    "provide_payment_details": provide_payment_details,
    "request_sharing_proof": request_sharing_proof,
    "confirm_registration": confirm_registration,
}

def get_next_action(journey: dict) -> str | None:
    # Helper to check if a step is considered 'not completed'
    def is_not_completed(value):
        # For JSONB columns (like step_8_info_provided), check if it's an empty dict or None
        if isinstance(value, dict):
            return not bool(value) # Returns True if dict is empty, False otherwise
        # For VARCHAR columns, check if it's None, empty string, or the string 'false'
        return value is None or value == '' or value == 'false'

    for action_name, flag_name in STEP_ORDER:
        # Special handling for step_8_info_provided as it's a JSONB dict
        if flag_name == "step_8_info_provided":
            # Check if the dict is empty or if the 'name' key is missing/empty
            # We use .get(flag_name, {}) to ensure we don't get an error if the key itself is missing
            if is_not_completed(journey.get(flag_name)) or not journey.get(flag_name, {}).get("name"):
                return action_name
        elif is_not_completed(journey.get(flag_name)):
            return action_name
    return None

def generate_response(action_name: str, user_input: str, journey: dict) -> str:
    template = PROMPT_TEMPLATES[action_name]
    prompt = template(user_input, journey=journey)
    return get_ollama_response(prompt)

def handle_user_message(customer_id: str, raw_message: str) -> str:
    text = clean_text(raw_message)
    journey = get_or_create_customer(customer_id)

    action = get_next_action(journey)
    if not action:
        return "Cảm ơn bạn! Quy trình đã hoàn tất."

    followup = validate_step_input(action, text)
    if followup:
        return followup

    # Execute the action to update the database state
    TOOLS[action](customer_id, text)

    # We need to refetch the journey state after the action has updated it
    journey = get_or_create_customer(customer_id)

    # Generate the bot's response based on the action and the updated journey
    reply = generate_response(action, text, journey)

    append_to_chat_log(customer_id, text, reply)

    return reply
