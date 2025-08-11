import glob
import importlib.util
import inspect

def get_all_files_in_current_dir():
    return glob.glob("./*")

def read_file_content(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

def get_schedule():
    files = get_all_files_in_current_dir()
    schedule_file = [f for f in files if "Quy_trinh_CSKH_FULL.txt" in f]
    if schedule_file:
        return read_file_content(schedule_file[0])
    return ""

def run_chat():
    # Load tools and schedule
    tool_files = glob.glob("D:/Python3.10/Code/agent/Test/tools.py")
    if not tool_files:
        print("Error: tools.py not found.")
        return

    spec = importlib.util.spec_from_file_location("tools", tool_files[0])
    tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tools)

    tool_functions = {
        name: func for name, func in inspect.getmembers(tools, inspect.isfunction)
    }

    # Initialize conversation state
    session_data = {
        "schedule_text": get_schedule(),
        "current_step_index": 0,
        "history": [],
    }

    # Main conversation loop
    while session_data["current_step_index"] < len(tool_functions):
        step_name = list(tool_functions.keys())[session_data["current_step_index"]]
        step_function = tool_functions[step_name]

        # Get the prompt from the step function
        try:
            step_output = step_function(session_data)
        except TypeError:
            step_output = step_function()

        prompt = step_output.get("prompt", "")
        print(f"[BOT]: {prompt}")

        # Get user input
        user_input = input("[USER]: ")
        session_data["history"].append({"role": "user", "content": user_input})

        # Check if the response is valid
        expected_answers = step_output.get("expected_true_answer", [])
        is_valid = any(ans.lower() in user_input.lower() for ans in expected_answers)

        if is_valid or not expected_answers:
            # Save the value if needed
            save_key = step_output.get("save_value")
            if save_key:
                session_data[save_key] = user_input

            # Move to the next step
            session_data["current_step_index"] += 1
        else:
            # Handle invalid input
            fallback_prompt = step_output.get("expected_false_answer")
            if fallback_prompt:
                print(f"[BOT]: {fallback_prompt}")
            else:
                print("[BOT]: I'm sorry, I don't understand. Let's try again.")

    print("\n[BOT]: Quy trình hoàn tất. Cảm ơn bạn!")

if __name__ == "__main__":
    run_chat()
