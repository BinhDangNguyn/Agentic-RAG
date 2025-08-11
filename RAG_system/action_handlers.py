# action_handlers.py
from state_manager import update_step_flag
import re

def greet_customer(customer_id, user_input):
    update_step_flag(customer_id, "step_1_greeting", True)
    return {"status": "success"}

def ask_for_mos_version(customer_id, user_input):
    update_step_flag(customer_id, "step_2_version_interest", True)
    return {"status": "success"}

def record_version_choice(customer_id, user_input):
    # Ghi nhận version
    m = re.search(r"\b(2019|365)\b", user_input)
    if m:
        update_step_flag(customer_id, "step_2_version_selected", m.group(1))
    return {"status": "success"}

def provide_class_schedule(customer_id, user_input):
    update_step_flag(customer_id, "step_3_schedule_sent", True)
    return {"status": "success"}

def explain_promo(customer_id, user_input):
    update_step_flag(customer_id, "step_5_promo_info_sent", True)
    return {"status": "success"}

def ask_which_class(customer_id, user_input):
    update_step_flag(customer_id, "step_6_class_choice", True)
    return {"status": "success"}

def ask_which_subjects(customer_id, user_input):
    update_step_flag(customer_id, "step_7_subjects_registered", True)
    return {"status": "success"}

def request_customer_info(customer_id, user_input):
    update_step_flag(customer_id, "step_8_info_provided", True)
    return {"status": "success"}

def explain_deposit(customer_id, user_input):
    update_step_flag(customer_id, "step_9_deposit_explained", True)
    return {"status": "success"}

def provide_payment_details(customer_id, user_input):
    update_step_flag(customer_id, "step_10_payment_details_sent", True)
    return {"status": "success"}

def request_sharing_proof(customer_id, user_input):
    update_step_flag(customer_id, "step_11_share_proof_received", True)
    return {"status": "success"}

def confirm_registration(customer_id, user_input):
    update_step_flag(customer_id, "step_12_confirmation_sent", True)
    update_step_flag(customer_id, "purchase_status", "COMPLETED")
    return {"status": "success"}
