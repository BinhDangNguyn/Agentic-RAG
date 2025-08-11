import cohere
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility
import re
import os
from dotenv import load_dotenv
from config import (
    MILVUS_HOST, MILVUS_PORT,
    CSKH_PROCESS_COLLECTION, CLASS_INFO_COLLECTION,
    EMBEDDING_MODEL, FULL_PROCESS_FILE
)

# --- 1. Load Environment Variables & Connect to Services ---
# Load variables from .env file (e.g., COHERE_API_KEY)
load_dotenv()
COHERE_API_KEY = os.getenv("COHERE_API_KEY")

# Connect to Cohere and Milvus
connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)
co = cohere.Client(COHERE_API_KEY)

def init_collection(name, description, fields):
    """A helper function to initialize a Milvus collection if it doesn't exist."""
    if not utility.has_collection(name):
        print(f"Creating new Milvus collection: {name}")
        schema = CollectionSchema(fields, description=description)
        collection = Collection(name=name, schema=schema)
        # Create an index for the embedding field for efficient searching
        collection.create_index("embedding", {"index_type": "IVF_FLAT", "metric_type": "COSINE", "params": {"nlist": 128}})
    else:
        print(f"Collection '{name}' already exists. Will use the existing one.")
        collection = Collection(name)
    
    collection.load()
    return collection

def init_collection_cskh():
    """Initializes the collection for the customer support process (CSKH)."""
    fields = [
        FieldSchema(name="step_id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="step_number", dtype=DataType.INT64),
        FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=2000),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024)
    ]
    return init_collection(CSKH_PROCESS_COLLECTION, "Các bước quy trình CSKH của TinZ", fields)

def init_collection_classes():
    """Initializes the collection for class information."""
    fields = [
        FieldSchema(name="class_id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=2000),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024)
    ]
    return init_collection(CLASS_INFO_COLLECTION, "Thông tin lớp học", fields)

def process_and_embed_data():
    """
    Main function to read the source text file, process the two main sections 
    (CSKH workflow and Class schedule), and embed them into their respective 
    Milvus collections.
    """
    coll_cskh = init_collection_cskh()
    coll_class = init_collection_classes()

    # --- 2. Read and Split Content from File ---
    try:
        with open(FULL_PROCESS_FILE, "r", encoding="utf-8") as f:
            full_text = f.read()
    except FileNotFoundError:
        print(f"Error: The file was not found at {FULL_PROCESS_FILE}")
        return

    split_marker = "--- LỊCH HỌC MOS HIỆN TẠI ---"
    split_point = full_text.find(split_marker)
    if split_point == -1:
        print(f"Error: Split marker '{split_marker}' not found in the file.")
        return
        
    process_text = full_text[:split_point].strip()
    class_text = full_text[split_point:].replace(split_marker, "").strip()

    # --- 3. Process, Embed, and Insert CSKH Steps ---
    # Use regex to find all numbered steps in the workflow
    step_pattern = r"\d+\.\n?(.*?)(?=\n\d+\.|\Z)"
    process_steps = re.findall(step_pattern, process_text, re.DOTALL)
    
    print("\n🧾 Processing and embedding Customer Support Steps...")
    for idx, step in enumerate(process_steps, 1):
        step_text = step.strip().replace("\n", " ")
        if len(step_text) < 5:  # Skip very short or empty steps
            continue

        # Get embedding vector from Cohere
        emb = co.embed(
            texts=[step_text],
            model=EMBEDDING_MODEL,
            input_type="search_document"
        ).embeddings[0]
        
        # Insert the step number, text, and embedding into the CSKH collection
        coll_cskh.insert([[idx], [step_text], [emb]])
        print(f"  ✅ Embedded and saved step {idx}")

    # --- 4. Process, Embed, and Insert Class Information ---
    # Use regex to split the text into blocks for each class
    class_blocks = re.split(r"\nLỚP\s+([\w\d]+):", class_text)
    
    print("\n📚 Processing and embedding Class Information...")
    for i in range(1, len(class_blocks), 2):
        class_name = class_blocks[i].strip()
        content = class_blocks[i + 1].strip()
        
        # Combine the class name and its content into a single text block
        full_text_cleaned = f"LỚP {class_name}:\n{content}".replace("\n", " ").strip()

        # Get embedding vector from Cohere
        emb = co.embed(
            texts=[full_text_cleaned],
            model=EMBEDDING_MODEL,
            input_type="search_document"
        ).embeddings[0]
        
        # Insert the text and embedding into the class info collection
        coll_class.insert([[full_text_cleaned], [emb]])
        print(f"  ✅ Embedded and saved class: {class_name}")

    print("\n✨ Data processing and embedding complete.")

if __name__ == "__main__":
    process_and_embed_data()