# tool_schema_generator.py
import inspect
import importlib
from typing import get_type_hints

def generate_tools_schema(module_name: str):
    module = importlib.import_module(module_name)
    tools = []

    for name, func in inspect.getmembers(module, inspect.isfunction):
        if name.startswith("_"):
            continue

        sig = inspect.signature(func)
        doc = inspect.getdoc(func) or ""
        params = sig.parameters
        properties = {}
        required = []
        type_hints = get_type_hints(func)

        for pname, p in params.items():
            if pname in ["self", "cls"]:
                continue

            param_type = type_hints.get(pname, str).__name__
            json_type = "string"
            if param_type in ["int", "float"]:
                json_type = "number"
            elif param_type == "bool":
                json_type = "boolean"

            properties[pname] = {
                "type": json_type,
                "description": f"Parameter {pname}"
            }

            if p.default == inspect.Parameter.empty:
                required.append(pname)

        tool_schema = {
            "name": name,
            "description": doc,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required
            }
        }

        tools.append(tool_schema)

    return tools


# # tool_schema_generator.py
# import inspect
# import importlib
# from typing import get_type_hints

# def generate_tools_schema(module_name: str):
#     module = importlib.import_module(module_name)
#     tools = []
    
#     for name, func in inspect.getmembers(module, inspect.isfunction):
#         # Bỏ qua hàm private (bắt đầu bằng _)
#         if name.startswith("_"):
#             continue

#         sig = inspect.signature(func)
#         doc = inspect.getdoc(func) or ""
#         params = sig.parameters

#         # Chuẩn bị phần "properties"
#         properties = {}
#         required = []
#         type_hints = get_type_hints(func)

#         for pname, p in params.items():
#             # Nếu là self hoặc cls thì bỏ qua (class method)
#             if pname in ["self", "cls"]:
#                 continue

#             param_type = type_hints.get(pname, str).__name__

#             properties[pname] = {
#                 "type": "string" if param_type == "str" else "number",
#                 "description": f"Parameter {pname}"
#             }

#             if p.default == inspect.Parameter.empty:
#                 required.append(pname)

#         tool_schema = {
#             "name": name,
#             "description": doc,
#             "parameters": {
#                 "type": "object",
#                 "properties": properties,
#                 "required": required
#             }
#         }

#         tools.append(tool_schema)

#     return tools

# if __name__ == "__main__":
#     # Ví dụ: module tools.py
#     schemas = generate_tools_schema("tools")
#     import json
#     print(json.dumps(schemas, ensure_ascii=False, indent=2))
