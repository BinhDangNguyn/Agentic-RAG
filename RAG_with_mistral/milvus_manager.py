from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility
from config import MILVUS_HOST, MILVUS_PORT, CSKH_PROCESS_COLLECTION, EMBEDDING_MODEL
from llm_wrapper import get_embedding

def connect_milvus():
    connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)

def create_cskh_collection():
    connect_milvus()
    if utility.has_collection(CSKH_PROCESS_COLLECTION):
        print(f"Collection {CSKH_PROCESS_COLLECTION} already exists. Dropping it...")
        utility.drop_collection(CSKH_PROCESS_COLLECTION)

    fields = [
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="step_number", dtype=DataType.INT64),
        FieldSchema(name="step_title", dtype=DataType.VARCHAR, max_length=512),
        FieldSchema(name="agent_action", dtype=DataType.VARCHAR, max_length=4096),
        FieldSchema(name="customer_expected_response", dtype=DataType.VARCHAR, max_length=4096),
        FieldSchema(name="full_content", dtype=DataType.VARCHAR, max_length=8192),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024) # Updated dim for embed-multilingual-v3.0
    ]
    schema = CollectionSchema(fields, "CSKH Process Steps")
    collection = Collection(CSKH_PROCESS_COLLECTION, schema)
    index_params = {
        "metric_type":"COSINE",
        "index_type":"IVF_FLAT",
        "params":{"nlist":128}
    }
    collection.create_index("embedding", index_params)
    print(f"Collection {CSKH_PROCESS_COLLECTION} created successfully.")
    return collection

def insert_cskh_steps(steps: list[dict]):
    collection = Collection(CSKH_PROCESS_COLLECTION)
    
    entities = []
    for step in steps:
        embedding = get_embedding(step["full_content"])
        entities.append({
            "step_number": step["step_number"],
            "step_title": step["step_title"],
            "agent_action": step["agent_action"],
            "customer_expected_response": step["customer_expected_response"],
            "full_content": step["full_content"],
            "embedding": embedding
        })
    
    if entities:
        collection.insert(entities)
        collection.flush()
        print(f"Inserted {len(entities)} steps into {CSKH_PROCESS_COLLECTION}.")

def search_cskh_steps(query_embedding: list[float], top_k: int = 1):
    collection = Collection(CSKH_PROCESS_COLLECTION)
    collection.load()
    
    search_params = {"metric_type": "L2", "params": {"nprobe": 10}}
    results = collection.search(
        data=[query_embedding],
        anns_field="embedding",
        param=search_params,
        limit=top_k,
        output_fields=["step_number", "step_title", "agent_action", "customer_expected_response", "full_content"]
    )
    return results[0]