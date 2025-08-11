import os
from config import CLASSES_IMAGE_PATH

def get_new_facebook_messages():
    """
    Gets a message from the command line for a single simulated user.
    """
    print("\n--- Enter your message (or 'exit' to quit) ---")
    user_input = input("You: ")
    if user_input.lower() == 'exit':
        return []
    return [{"user_id": "cli_user", "text": user_input}]

def send_facebook_message(user_id, text, image_path=None):
    """
    Prints the bot's response to the command line.
    """
    print(f"Bot ({user_id}): {text}")
    if image_path:
        print(f"[Bot attached image: {os.path.basename(image_path)}]")