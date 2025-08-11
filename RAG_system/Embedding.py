import psycopg2
import cohere
from pymilvus import connections, utility, Collection, FieldSchema, CollectionSchema, DataType
import time
import os
from dotenv import load_dotenv
from config import (
    MILVUS_HOST, MILVUS_PORT, CHAT_HISTORY_COLLECTION,
    EMBEDDING_MODEL, PG_TABLE_NAME, PG_TEXT_COLUMN
)

# --- 1. Load Environment Variables & Configuration ---
load_dotenv()
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
PG_CONFIG = {
    "host": os.getenv("PG_HOST", "localhost"),
    "port": int(os.getenv("PG_PORT", 5432)),
    "user": os.getenv("PG_USER", "postgres"),
    "password": os.getenv("PG_PASSWORD"),
    "dbname": os.getenv("PG_DBNAME", "Attu_database")
}

BATCH_SIZE = 100

def connect_services():
    """Establishes connections to Cohere, Milvus, and PostgreSQL."""
    try:
        co = cohere.Client(COHERE_API_KEY)
        connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)
        pg_conn = psycopg2.connect(**PG_CONFIG)
        print("✅ Successfully connected to Cohere, Milvus, and PostgreSQL.")
        return co, pg_conn
    except Exception as e:
        print(f"❌ Error connecting to services: {e}")
        return None, None

def init_milvus_collection():
    """Initializes the Milvus collection for chat history embeddings."""
    if not utility.has_collection(CHAT_HISTORY_COLLECTION):
        print(f"Creating new Milvus collection: {CHAT_HISTORY_COLLECTION}")
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=1000),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
        ]
        schema = CollectionSchema(fields, description="Embeddings of chat history conversations")
        collection = Collection(name=CHAT_HISTORY_COLLECTION, schema=schema)
        collection.create_index(field_name="embedding", index_params={
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 128}
        })
    else:
        print(f"Collection '{CHAT_HISTORY_COLLECTION}' already exists.")
        collection = Collection(CHAT_HISTORY_COLLECTION)
    
    collection.load()
    return collection

def embed_chat_history():
    """Fetches chat data from PostgreSQL, embeds it, and stores it in Milvus."""
    co, pg_conn = connect_services()
    if not co or not pg_conn:
        return

    collection = init_milvus_collection()
    pg_cursor = pg_conn.cursor()

    offset = 0
    while True:
        query = f"""
            SELECT id, {PG_TEXT_COLUMN} 
            FROM {PG_TABLE_NAME}
            ORDER BY id
            LIMIT {BATCH_SIZE} OFFSET {offset}
        """
        try:
            pg_cursor.execute(query)
            rows = pg_cursor.fetchall()
        except psycopg2.Error as e:
            print(f"❌ PostgreSQL query failed: {e}")
            break

        if not rows:
            print("✅ No more data to fetch from PostgreSQL. Process complete.")
            break

        ids, texts = zip(*rows)

        try:
            print(f"Embedding batch {offset // BATCH_SIZE + 1}... ({len(texts)} texts)")
            response = co.embed(
                texts=list(texts),
                model=EMBEDDING_MODEL,
                input_type="search_document"
            )
            embeddings = response.embeddings
            
            # Insert data into Milvus
            collection.insert([list(texts), list(embeddings)])
            print(f"  ✅ Successfully inserted batch into Milvus.")

        except cohere.errors.TooManyRequestsError:
            print("⚠️ Rate limit exceeded. Waiting 60 seconds before retrying...")
            time.sleep(60)
            continue # Retry the same batch
        except Exception as e:
            print(f"❌ An error occurred during embedding or insertion: {e}")
            # Decide if you want to skip this batch or stop
            time.sleep(5)

        offset += BATCH_SIZE
        time.sleep(1)  # Brief pause to avoid overwhelming APIs

    pg_cursor.close()
    pg_conn.close()

if __name__ == "__main__":
    embed_chat_history()