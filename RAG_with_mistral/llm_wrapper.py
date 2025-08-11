# llm_wrapper.py
import requests, json
from pydantic import BaseModel
from typing import Type, TypeVar, Optional
import cohere
import re
from config import OLLAMA_HOST, OLLAMA_MODEL, COHERE_API_KEY, EMBEDDING_MODEL

T = TypeVar('T', bound=BaseModel)

co = cohere.Client(COHERE_API_KEY)

class LLMResponse(BaseModel):
    # Base model for LLM responses. Specific responses will inherit from this.
    pass

def get_ollama_response(prompt: str, timeout: int = 60, response_model: Optional[Type[T]] = None) -> str | T:
    headers = {"Content-Type": "application/json"}
    messages = [{"role": "user", "content": prompt}]
    
    if response_model:
        # Instruct Ollama to return JSON
        messages.append({"role": "system", "content": f"You are a helpful assistant that outputs JSON. Your response must be a JSON object that conforms to the following schema: {response_model.schema_json()}"})
        
    try:
        resp = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={"model": OLLAMA_MODEL, "messages": messages, "stream": False},
            headers=headers,
            timeout=timeout
        )
        resp.raise_for_status()
        data = resp.json()
        
        llm_content = data["message"]["content"]
        
        if response_model:
            # Attempt to parse and validate JSON response
            try:
                # Extract JSON string from potentially markdown-wrapped response
                json_match = re.search(r'```json\n(.*?)```', llm_content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(1)
                else:
                    json_str = llm_content # Assume it's just JSON if no markdown
                
                return response_model.parse_raw(json_str)
            except Exception as e:
                print(f"Error parsing LLM response into Pydantic model: {e}\nRaw LLM content: {llm_content}")
                raise ValueError(f"Failed to parse LLM response into structured model: {e}")
        else:
            return llm_content
    except Exception as e:
        print(f"An error occurred during Ollama API call: {e}")
        return "Xin lỗi, mình hơi bận, bạn vui lòng thử lại sau nhé."

def get_embedding(text: str) -> list[float]:
    try:
        print(f"DEBUG: Calling co.embed with model={EMBEDDING_MODEL}, input_type='search_document', text_length={len(text)}") # Debug print
        response = co.embed(
            texts=[text],
            model=EMBEDDING_MODEL,
            input_type='search_document'
        )
        return response.embeddings[0]
    except Exception as e:
        print(f"An error occurred during Cohere embedding API call: {e}")
        # Fallback or raise an error depending on desired behavior
        return [0.0] * 1024 # Return a zero vector or handle more gracefully
