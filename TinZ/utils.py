import os

def load_instructions(path):
    """
    Loads and parses the instruction file into a dictionary.
    """
    instructions = {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Simple parsing based on numbered steps
        steps = content.split('\n\n')
        for step_text in steps:
            step_text = step_text.strip()
            if not step_text:
                continue
            
            if '.' in step_text:
                key = step_text.split('.')[0].strip()
                value = '.'.join(step_text.split('.')[1:]).strip()
                instructions[key] = value
    except FileNotFoundError:
        print(f"ERROR: Instruction file not found at {path}")
        return None
    return instructions
