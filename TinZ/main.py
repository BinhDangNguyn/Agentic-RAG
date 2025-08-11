import time
import os

from config import INSTRUCTIONS_PATH, CLASSES_IMAGE_PATH
from llm_integration import get_llm_response
from facebook_api import get_new_facebook_messages, send_facebook_message
from utils import load_instructions
from database import create_conversations_table, insert_message, get_conversation_history

def main():
    """
    Main function to run the customer care bot with RAG and database integration.
    """
    # Ensure the database table exists
    create_conversations_table()

    instructions_content = load_instructions(INSTRUCTIONS_PATH)
    if not instructions_content:
        print("Error: Could not load instructions. Exiting.")
        return
    
    # Convert instructions dictionary to a more readable string for the LLM
    instructions_string = ""
    for key, value in instructions_content.items():
        instructions_string += f"Step {key}: {value}\n"

    print("Customer Care Bot started. Type 'exit' to stop.")

    while True:
        try:
            messages = get_new_facebook_messages()

            for msg in messages:
                user_id = msg["user_id"]
                user_message = msg["text"].strip()

                # Store user message in DB
                insert_message(user_id, "user", user_message)

                # Get conversation history from DB
                history = get_conversation_history(user_id, limit=20) # Get last 20 messages
                
                # Prepare prompt for LLM
                # The prompt includes instructions, conversation history, and the current user message
                prompt = f"""
                You are a customer care bot for TinZ, a center offering free MOS courses.
                Your goal is to guide users through the registration process based on the following instructions.
                Always be polite, helpful, and concise.

                Instructions for the registration process:
                {instructions_string}

                Conversation History (most recent last):
                """
                for sender, content in history:
                    prompt += f"{sender.capitalize()}: {content}\n"
                
                prompt += f"User: {user_message}\n"
                prompt += "\nBased on the instructions and the conversation history, what should be the bot's next response?"
                
                # Get response from LLM
                bot_response = get_llm_response(prompt)

                # Send bot response to user
                send_facebook_message(user_id, bot_response)

                # Store bot message in DB
                insert_message(user_id, "bot", bot_response)

        except KeyboardInterrupt:
            print("\nBot stopped by user.")
            break
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            # In CLI mode, we might want to exit on error or handle it differently
            break # Exit on error for CLI for now

if __name__ == "__main__":
    main()