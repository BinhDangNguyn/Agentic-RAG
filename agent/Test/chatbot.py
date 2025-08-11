

import os
import inspect
import json
import importlib.util

def get_all_files_in_current_dir():
    return os.listdir()

def read_file_content(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

def get_schedule():
    files = get_all_files_in_current_dir()
    schedule_file = [f for f in files if "Quy_trinh_CSKH_TinZ_FULL.txt" in f]
    if schedule_file:
        return read_file_content(schedule_file[0])
    return ""

def extract_tool_steps(module):
    tool_steps = []
    for name, func in inspect.getmembers(module, inspect.isfunction):
        try:
            result = func()
            if isinstance(result, dict) and "prompt" in result:
                tool_steps.append(result)
        except Exception as e:
            print(f"Error processing function {name}: {e}")
    return tool_steps

def run_chatbot():
    # Get the absolute path of the script's directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Load tools and schedule
    tools_path = os.path.join(script_dir, "tools.py")
    if not os.path.exists(tools_path):
        print(f"Error: tools.py not found at {tools_path}")
        return

    spec = importlib.util.spec_from_file_location("tools", tools_path)
    tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tools)

    tool_steps = extract_tool_steps(tools)
    if not tool_steps:
        print("No valid tool steps found in tools.py.")
        return

    schedule_path = os.path.join(script_dir, "Quy_trinh_CSKH_TinZ_FULL.txt")
    schedule = read_file_content(schedule_path)

    # Initialize conversation state
    session_data = {
        "schedule_text": schedule,
        "current_step_index": 0,
    }

    # Main conversation loop
    while session_data["current_step_index"] < len(tool_steps):
        step_details = tool_steps[session_data["current_step_index"]]
        prompt = step_details.get("prompt", "")

        # Replace placeholders in the prompt with values from session_data
        try:
            prompt = prompt.format(**session_data)
        except KeyError as e:
            print(f"\033[31m[ERROR] Missing key in session_data for prompt formatting: {e}\033[0m")
            prompt = "I'm sorry, there seems to be an issue. Let's move on."

        print(f"[BOT]: {prompt}")

        # Get user input
        user_reply = input("[USER]: ")

        # Check if the response is valid
        expected_answers = step_details.get("expected_true_answer", [])
        is_valid = not expected_answers or any(ans.lower() in user_reply.lower() for ans in expected_answers)

        if is_valid:
            # Save the value to session_data if a save_key is defined
            save_key = step_details.get("save_value")
            if save_key:
                session_data[save_key] = user_reply
                print(f"\033[33m[MEMORY SAVED] '{save_key}': '{user_reply}'\033[0m")

            # Move to the next step
            session_data["current_step_index"] += 1
        else:
            # Handle invalid input
            fallback_prompt = step_details.get("expected_false_answer")
            if fallback_prompt:
                print(f"\033[31m[BOT]: {fallback_prompt}\033[0m")
            else:
                print("\033[31m[BOT]: I'm sorry, I don't understand. Please try again.\033[0m")

        print("-" * 20)

    print("--- Chatbot Session Ended ---")
    print("\nFinal Memory State:")
    # Remove the large schedule text for clean final output
    session_data.pop("schedule_text", None)
    print(json.dumps(session_data, indent=2))

if __name__ == "__main__":
    run_chatbot()
