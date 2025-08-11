# controller.py
from preprocess import clean_text
from state_manager import get_or_create_customer, append_to_chat_log, update_step_flag
from llm_wrapper import get_ollama_response, get_embedding
from logger import log_interaction, log_bot_action
from milvus_manager import search_cskh_steps
from llm_models import LLMIntentAndEntities, Intent, SelectMOSVersionEntities, SelectClassEntities, AskSubjectsEntities, CustomerInfoEntities
from action_handlers import greet_and_ask_version, record_version_and_provide_schedule, record_class_choice, ask_which_subjects, request_customer_info, explain_deposit, provide_payment_details, request_sharing_proof, confirm_registration
from config import filter_schedule_by_version
import json
import re

from prompt_templates import GREET_AND_ASK_VERSION_RESPONSE, RECORD_VERSION_AND_PROVIDE_SCHEDULE_INTRO, RECORD_VERSION_AND_PROVIDE_SCHEDULE_SINGLE_CLASS_SUFFIX, RECORD_VERSION_AND_PROVIDE_SCHEDULE_MULTIPLE_CLASSES_SUFFIX, RECORD_VERSION_AND_PROVIDE_SCHEDULE_NO_CLASS_FOUND, RECORD_CLASS_CHOICE_RESPONSE, ASK_WHICH_SUBJECTS_RESPONSE, REQUEST_CUSTOMER_INFO_RESPONSE, EXPLAIN_DEPOSIT_RESPONSE, PROVIDE_PAYMENT_DETAILS_RESPONSE, REQUEST_SHARING_PROOF_RESPONSE, CONFIRM_REGISTRATION_RESPONSE, OFF_TOPIC_FALLBACK_RESPONSE, GENERIC_FALLBACK_RESPONSE

def handle_user_message(customer_id: str, raw_message: str) -> str:
    text = clean_text(raw_message)
    journey = get_or_create_customer(customer_id)

    # Format chat history for LLM context
    chat_history_formatted = ""
    if journey.get('chat_log'):
        for entry in journey['chat_log']:
            if 'user' in entry:
                chat_history_formatted += f"User: {entry['user']}\n"
            if 'bot' in entry:
                chat_history_formatted += f"Bot: {entry['bot']}\n"

    # Format current journey state for LLM context
    journey_state_formatted = ""
    for key, value in journey.items():
        if key not in ['customer_id', 'chat_log', 'customer_info'] and value is not None:
            journey_state_formatted += f"Current State - {key}: {value}\n"

    # 1. Intent Recognition and Entity Extraction
    # This prompt instructs the LLM to identify the intent and extract entities in JSON format.
    intent_recognition_prompt = f"""
    Bạn là một trợ lý AI có khả năng nhận diện ý định và trích xuất thông tin từ cuộc trò chuyện.
    Dựa vào lịch sử trò chuyện, trạng thái hiện tại của khách hàng và tin nhắn mới nhất, hãy xác định ý định của khách hàng và trích xuất các thực thể liên quan.

    Lịch sử trò chuyện:
    {chat_history_formatted}

    Trạng thái hiện tại của khách hàng:
    {journey_state_formatted}

    Tin nhắn mới nhất của khách hàng: "{text}"

    Các ý định có thể có:
    - greet: Khách hàng chào hỏi hoặc bắt đầu cuộc trò chuyện.
    - select_mos_version: Khách hàng chọn phiên bản MOS (2019 hoặc 365).
    - select_class: Khách hàng chọn một lớp học cụ thể (ví dụ: 80A, 80B).
    - ask_subjects: Khách hàng hỏi hoặc chọn các môn học (Word, Excel, PowerPoint).
    - provide_customer_info: Khách hàng cung cấp thông tin cá nhân (tên, email, SĐT, trường, ngày sinh, CCCD, địa chỉ). Chỉ nhận diện ý định này khi có ít nhất 2 thông tin cá nhân được cung cấp hoặc có câu hỏi rõ ràng về việc cung cấp thông tin.
    - confirm_deposit: Khách hàng xác nhận đồng ý đặt cọc.
    - confirm_payment: Khách hàng xác nhận đã chuyển khoản.
    - confirm_sharing: Khách hàng xác nhận đã chia sẻ dự án.
    - initiate_registration: Khách hàng muốn bắt đầu quá trình đăng ký (ví dụ: "Cho em đăng ký học", "Em muốn đăng ký thi").
    - complete_registration: Khách hàng xác nhận đã hoàn tất tất cả các bước đăng ký (đã chuyển khoản, đã chia sẻ dự án, v.v.). Chỉ nhận diện ý định này nếu các bước trước đó (cung cấp thông tin, đặt cọc, chuyển khoản, chia sẻ dự án) đã hoàn thành.
    - off_topic: Khách hàng nói về chủ đề không liên quan.
    - unknown: Không thể xác định ý định.

    Các thực thể cần trích xuất (nếu có và liên quan đến ý định):
    - select_mos_version: version (2019, 365)
    - select_class: class_code (ví dụ: 80A, 80B, 80C, 80D)
    - ask_subjects: subjects (ví dụ: 3 môn, Word, Excel, PowerPoint)
    - provide_customer_info: name, email, phone, school, dob (DD/MM/YYYY), cccd, address

    Trả về kết quả dưới dạng JSON tuân thủ schema sau:
    {LLMIntentAndEntities.schema_json()}

    Lưu ý quan trọng: Luôn ưu tiên các ý định theo trình tự tự nhiên của quy trình đăng ký. Ví dụ, nếu khách hàng chưa cung cấp thông tin cá nhân, thì "provide_customer_info" sẽ có ưu tiên cao hơn "confirm_deposit" ngay cả khi tin nhắn có thể gợi ý cả hai. "complete_registration" chỉ được nhận diện khi tất cả các bước trước đó đã hoàn tất hoặc được xác nhận.
    """
    
    try:
        llm_structured_response: LLMIntentAndEntities = get_ollama_response(
            prompt=intent_recognition_prompt,
            response_model=LLMIntentAndEntities
        )
        log_bot_action(customer_id, "llm_intent_recognition", {
            "intent": llm_structured_response.intent.name,
            "confidence": llm_structured_response.intent.confidence,
            "entities": llm_structured_response.entities
        })
    except Exception as e:
        log_bot_action(customer_id, "llm_intent_recognition_error", {"error": str(e)})
        # Fallback if LLM fails to provide structured output
        return "Xin lỗi, tôi đang gặp vấn đề trong việc hiểu yêu cầu của bạn. Vui lòng thử lại."

    # Supervisor Agent (simplified for initial RAG integration)
    # In a full RAG system, the supervisor might analyze the structured intent/entities.
    # For now, we'll use it to catch 'off_topic' or 'unknown' intents.
    if llm_structured_response.intent.name in ["off_topic", "unknown"]:
        log_bot_action(customer_id, "supervisor_intervention", {"reason": "off_topic_or_unknown_intent"})
        append_to_chat_log(customer_id, text, OFF_TOPIC_FALLBACK_RESPONSE)
        return OFF_TOPIC_FALLBACK_RESPONSE

    # 2. RAG for Context (Retrieve relevant CSKH step)
    # Embed the user's input to find the most relevant step in Milvus
    query_embedding = get_embedding(text)
    
    # Search for the most relevant step in the CSKH process
    # We assume the most relevant step is the one the bot should be addressing
    # In a more complex system, this might involve a more sophisticated step selection logic
    try:
        milvus_results = search_cskh_steps(query_embedding, top_k=1)
        if milvus_results and milvus_results.ids:
            # Get the details of the most relevant step
            relevant_step = {
                "step_number": milvus_results[0].entity.get("step_number"),
                "step_title": milvus_results[0].entity.get("step_title"),
                "agent_action": milvus_results[0].entity.get("agent_action"),
                "customer_expected_response": milvus_results[0].entity.get("customer_expected_response"),
                "full_content": milvus_results[0].entity.get("full_content")
            }
            log_bot_action(customer_id, "milvus_search_result", {"relevant_step": relevant_step["step_title"]})
        else:
            relevant_step = None
            log_bot_action(customer_id, "milvus_search_no_result", {"query": text})
    except Exception as e:
        log_bot_action(customer_id, "milvus_search_error", {"error": str(e)})
        relevant_step = None # Fallback if Milvus search fails

    # 3. Action Execution & Response Generation
    bot_response = ""
    action_executed = False

    # Map intents to action handlers and generate response
    if llm_structured_response.intent.name == "greet":
        greet_and_ask_version(customer_id, text)
        bot_response = GREET_AND_ASK_VERSION_RESPONSE
        action_executed = True
    elif llm_structured_response.intent.name == "select_mos_version":
        version = llm_structured_response.entities.get("version") if llm_structured_response.entities else None
        if version:
            record_version_and_provide_schedule(customer_id, version)
            filtered_schedule_text = filter_schedule_by_version(version)
            
            bot_response = RECORD_VERSION_AND_PROVIDE_SCHEDULE_INTRO.format(version_selected=version)
            bot_response += filtered_schedule_text
            update_step_flag(customer_id, "last_sent_schedule", filtered_schedule_text) # Store the sent schedule
            update_step_flag(customer_id, "step_2_version_selected", version) # Ensure version is stored

            if filtered_schedule_text.count('LỚP') == 1:
                bot_response += RECORD_VERSION_AND_PROVIDE_SCHEDULE_SINGLE_CLASS_SUFFIX.format(version_selected=version)
            else:
                bot_response += RECORD_VERSION_AND_PROVIDE_SCHEDULE_MULTIPLE_CLASSES_SUFFIX
            action_executed = True
        else:
            bot_response = GENERIC_FALLBACK_RESPONSE # Fallback if version not recognized
    elif llm_structured_response.intent.name == "select_class":
        class_code = llm_structured_response.entities.get("class_code") if llm_structured_response.entities else None
        
        # If LLM didn't extract a specific class_code, try to infer from last_sent_schedule
        if not class_code and journey.get('last_sent_schedule') and journey.get('step_2_version_selected'):
            last_schedule = journey['last_sent_schedule']
            selected_version = journey['step_2_version_selected']

            # Regex to find class codes for the selected version in the last sent schedule
            # This assumes class codes are like '80A', '80B' and are followed by MOS version
            class_code_pattern = re.compile(r'LỚP\s+(80[A-D]):\s+MOS\s+' + re.escape(selected_version))
            matches = class_code_pattern.findall(last_schedule)

            if len(matches) == 1: # If only one class for that version was sent, assume that one
                class_code = matches[0]
            elif len(matches) > 1: # If multiple classes, try to find a match in the user's raw message
                for code in matches:
                    if code.lower() in text.lower():
                        class_code = code
                        break
                if not class_code: # If still no specific class, default to the first one or ask for clarification
                    class_code = matches[0] # Fallback to the first class found

        if class_code:
            record_class_choice(customer_id, class_code)
            # Fetch updated journey to get the selected class for the response
            journey = get_or_create_customer(customer_id) 
            bot_response = RECORD_CLASS_CHOICE_RESPONSE.format(class_choice=journey.get('step_6_class_choice', 'chưa rõ'))
            action_executed = True
        else:
            bot_response = GENERIC_FALLBACK_RESPONSE # Fallback if class_code not recognized
    elif llm_structured_response.intent.name == "ask_subjects":
        subjects = llm_structured_response.entities.get("subjects") if llm_structured_response.entities else None
        if isinstance(subjects, list):
            subjects = ", ".join(subjects) # Convert list to string
        ask_which_subjects(customer_id, subjects if subjects else text) # Pass extracted subjects or raw text
        journey = get_or_create_customer(customer_id) # Re-fetch journey for updated subjects
        bot_response = ASK_WHICH_SUBJECTS_RESPONSE.format(subjects_registered=journey.get('step_7_subjects_registered', 'chưa rõ'))
        action_executed = True
    elif llm_structured_response.intent.name == "initiate_registration":
        # If the user wants to initiate registration, ask for customer info
        # Validate if preceding steps are completed before asking for customer info
        if journey.get('step_7_subjects_registered'): # Assuming subjects are the last required step before customer info
            customer_info_data = llm_structured_response.entities if llm_structured_response.entities else {}
            request_customer_info(customer_id, json.dumps(customer_info_data)) # Pass extracted info as JSON string
            
            # Re-fetch journey to check if customer_info was populated
            journey = get_or_create_customer(customer_id)
            if journey.get('customer_info') and any(journey['customer_info'].values()): # Check if customer_info is not empty
                bot_response = CUSTOMER_INFO_CONFIRMATION_RESPONSE
            else:
                bot_response = REQUEST_CUSTOMER_INFO_RESPONSE # Re-prompt if extraction failed or info is empty
            action_executed = True
        else:
            bot_response = "Để đăng ký, bạn cần chọn phiên bản MOS, lớp học và môn học trước nhé."
            action_executed = True
    elif llm_structured_response.intent.name == "provide_customer_info":
        # Validate if preceding steps are completed before accepting customer info
        if journey.get('step_7_subjects_registered'): # Assuming subjects are the last required step before customer info
            customer_info_data = llm_structured_response.entities if llm_structured_response.entities else {}
            request_customer_info(customer_id, json.dumps(customer_info_data)) # Pass extracted info as JSON string
            
            # Re-fetch journey to check if customer_info was populated
            journey = get_or_create_customer(customer_id)
            if journey.get('customer_info') and any(journey['customer_info'].values()): # Check if customer_info is not empty
                bot_response = CUSTOMER_INFO_CONFIRMATION_RESPONSE
            else:
                bot_response = REQUEST_CUSTOMER_INFO_RESPONSE # Re-prompt if extraction failed or info is empty
            action_executed = True
        else:
            bot_response = "Để cung cấp thông tin cá nhân, bạn cần chọn phiên bản MOS, lớp học và môn học trước nhé."
            action_executed = True
    elif llm_structured_response.intent.name == "confirm_deposit":
        explain_deposit(customer_id, text)
        bot_response = EXPLAIN_DEPOSIT_RESPONSE
        action_executed = True
    elif llm_structured_response.intent.name == "confirm_payment":
        provide_payment_details(customer_id, text)
        bot_response = PROVIDE_PAYMENT_DETAILS_RESPONSE
        action_executed = True
    elif llm_structured_response.intent.name == "confirm_sharing":
        request_sharing_proof(customer_id, text)
        bot_response = REQUEST_SHARING_PROOF_RESPONSE
        action_executed = True
    elif llm_structured_response.intent.name == "complete_registration":
        # Validate if all preceding steps are completed before confirming registration
        if journey.get('step_7_subjects_registered') and \
           journey.get('customer_info') and \
           journey.get('step_9_deposit_explained') == 'explained' and \
           journey.get('step_10_payment_details_sent') == 'sent' and \
           journey.get('step_11_share_proof_received') == 'asked':
            confirm_registration(customer_id, text)
            bot_response = CONFIRM_REGISTRATION_RESPONSE
            action_executed = True
        else:
            # If not all steps are complete, guide the user to the next logical step
            if not journey.get('step_7_subjects_registered'):
                bot_response = "Bạn chưa chọn môn học. Vui lòng cho biết bạn muốn đăng ký mấy môn (Word, Excel, PowerPoint)?"
            elif not journey.get('customer_info'):
                bot_response = REQUEST_CUSTOMER_INFO_RESPONSE
            elif journey.get('step_9_deposit_explained') != 'explained':
                bot_response = EXPLAIN_DEPOSIT_RESPONSE
            elif journey.get('step_10_payment_details_sent') != 'sent':
                bot_response = PROVIDE_PAYMENT_DETAILS_RESPONSE
            elif journey.get('step_11_share_proof_received') != 'asked':
                bot_response = REQUEST_SHARING_PROOF_RESPONSE
            else:
                bot_response = GENERIC_FALLBACK_RESPONSE # Fallback if state is unexpected
            action_executed = True
    
    if not action_executed:
        # Fallback if no specific intent is handled
        bot_response = GENERIC_FALLBACK_RESPONSE
    
    return bot_response
