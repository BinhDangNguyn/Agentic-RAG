import glob
import importlib.util
import inspect
import os
import requests

# --- Constants ---
OLLAMA_API_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "gemma3:12b"
SCHEDULE_FILE = "Quy_trinh_CSKH_TinZ_FULL.txt"
TOOLS_FILE = "tools.py"

# --- Helper Functions ---
def get_all_files_in_current_dir():
    return glob.glob("./*")

def read_file_content(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

def get_schedule():
    files = get_all_files_in_current_dir()
    schedule_file = [f for f in files if SCHEDULE_FILE in f]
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

# --- Main Logic ---
def run_chatbot_simulation():
    print("--- Starting Chatbot Simulation ---")

    # Load tools and schedule
    if not os.path.exists(TOOLS_FILE):
        print(f"Error: {TOOLS_FILE} not found.")
        return

    spec = importlib.util.spec_from_file_location("tools", TOOLS_FILE)
    tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tools)

    tool_steps = extract_tool_steps(tools)
    if not tool_steps:
        print("No tool steps found.")
        return

    schedule = get_schedule()

    # Initialize conversation state
    session_data = {
        "schedule_text": schedule,
        "current_step_index": 0,
        "history": [
            {
                "role": "system",
                "content": "You are a potential customer inquiring about a MOS course. Respond naturally to the customer service agent's questions based on the provided context.",
            }
        ],
    }

    # Main conversation loop
    while session_data["current_step_index"] < len(tool_steps):
        step_details = tool_steps[session_data["current_step_index"]]
        prompt = step_details.get("prompt", "")

        # Replace placeholders in the prompt
        try:
            prompt = prompt.format(**session_data)
        except KeyError as e:
            print(f"Missing key in session_data for prompt formatting: {e}")
            # Handle the error gracefully, maybe by skipping the step or using a default prompt
            prompt = "I'm sorry, there seems to be an issue. Let's move on."


        print(f"[BOT]: {prompt}")

        # Get user input from Ollama
        try:
            res = requests.post(
                OLLAMA_API_URL,
                json={
                    "model": OLLAMA_MODEL,
                    "messages": session_data["history"] + [{"role": "user", "content": prompt}],
                    "stream": False,
                },
            )
            res.raise_for_status()
            result = res.json()
            user_reply = result.get("message", {}).get("content", "")
            print(f"[USER (LLM)]: {user_reply}")
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to Ollama: {e}")
            break

        session_data["history"].append({"role": "assistant", "content": prompt})
        session_data["history"].append({"role": "user", "content": user_reply})

        # Check if the response is valid
        expected_answers = step_details.get("expected_true_answer", [])
        is_valid = any(ans.lower() in user_reply.lower() for ans in expected_answers)

        if is_valid or not expected_answers:
            # Save the value if needed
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
                print(f"\033[31m[VALIDATION FAILED] Retrying step with fallback: {fallback_prompt}\033[0m")
                session_data["history"].append({"role": "assistant", "content": fallback_prompt})
            else:
                print("\033[31m[VALIDATION FAILED] No fallback, retrying step.\033[0m")

        print("-" * 20)

    print("--- Chatbot Simulation Ended ---")
    print("\nFinal Memory State:")
    for key, value in session_data.items():
        if key == "schedule_text":
            print(f"  - {key}: (Loaded)")
        else:
            print(f"  - {key}: {value}")


if __name__ == "__main__":
    # Change directory to the script's location to ensure file paths are correct
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    run_chatbot_simulation()