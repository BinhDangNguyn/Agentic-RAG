import re
import os
from config import FULL_PROCESS_FILE

def parse_cskh_process(file_path: str) -> list[dict]:
    """
    Parses the CSKH process document into a list of structured steps.
    Each step includes its number, content, and type (Agent/Customer).
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    steps = []
    # Regex to find each BƯỚC (step)
    # It captures the step number, title, and the content until the next BƯỚC or end of file.
    step_pattern = re.compile(r'\*\*BƯỚC (\d+):\s*(.*?)\*\*\n(.*?)(?=\n\*\*BƯỚC \d+:|\Z)', re.DOTALL)
    
    matches = step_pattern.finditer(content)
    
    for match in matches:
        step_number = int(match.group(1))
        step_title = match.group(2).strip()
        step_content = match.group(3).strip()

        # Further parse step_content into Agent and Customer parts
        agent_part_match = re.search(r'\*\*Agent nói:\*\*(.*?)(?=\n\*\*Khách hàng phản hồi|\Z)', step_content, re.DOTALL)
        customer_part_match = re.search(r'\*\*Khách hàng phản hồi \(dự kiến\):\*\*(.*)', step_content, re.DOTALL)

        agent_content = agent_part_match.group(1).strip() if agent_part_match else ""
        customer_content = customer_part_match.group(1).strip() if customer_part_match else ""

        steps.append({
            "step_number": step_number,
            "step_title": step_title,
            "agent_action": agent_content,
            "customer_expected_response": customer_content,
            "full_content": step_content # Keep full content for embedding
        })
    return steps

if __name__ == '__main__':
    # Example usage:
    parsed_steps = parse_cskh_process(FULL_PROCESS_FILE)
    for step in parsed_steps:
        print(f"--- Step {step['step_number']} ---")
        print(f"Title: {step['step_title']}")
        print(f"Agent Action: {step['agent_action']}")
        print(f"Customer Expected Response: {step['customer_expected_response']}")
        print(f"Full Content (for embedding):\n{step['full_content']}\n")
