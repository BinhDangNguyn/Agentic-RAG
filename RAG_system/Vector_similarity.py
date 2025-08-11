import cohere
from pymilvus import connections, Collection
import os
from dotenv import load_dotenv
from config import (
    MILVUS_HOST, MILVUS_PORT, CHAT_HISTORY_COLLECTION, EMBEDDING_MODEL, CLASS_INFO_COLLECTION
)

# --- 1. Load Environment Variables & Connect to Services ---
load_dotenv()
COHERE_API_KEY = os.getenv("COHERE_API_KEY")

connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)
co = cohere.Client(COHERE_API_KEY)

def search_similar_conversations(query_text, top_k=1):
    """
    Searches for conversations in Milvus that are semantically similar to the query.

    Args:
        query_text (str): The user's question or message.
        top_k (int): The number of similar conversations to retrieve.

    Returns:
        list[str]: A list of the most similar conversation texts found.
    """
    try:
        # --- 2. Get the Collection ---
        collection = Collection(CLASS_INFO_COLLECTION)
        collection.load()

        # --- 3. Embed the User's Query ---
        # Use 'search_query' for user-facing queries for better performance
        embedding = co.embed(
            texts=[query_text],
            model=EMBEDDING_MODEL,
            input_type="search_query"
        ).embeddings[0]

        # --- 4. Perform the Vector Search ---
        search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}
        results = collection.search(
            data=[embedding],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            output_fields=["text"]  # We only need the original text back
        )
        
        # --- 5. Extract and Return Results ---
        return [hit.entity.get("text") for hit in results[0]]

    except Exception as e:
        print(f"An error occurred during the search: {e}")
        return []

# --- Example Usage ---
if __name__ == "__main__":
    test_query = "Cho em xin thêm thông tin về lớp 80A ạ"
    print(f"Searching for conversations similar to: '{test_query}'\n")
    
    similar_docs = search_similar_conversations(test_query)
    
    if similar_docs:
        print("Found the following similar conversations:")
        for i, doc in enumerate(similar_docs):
            print(f"  {i+1}. {doc}")
    else:
        print("No similar conversations were found.")