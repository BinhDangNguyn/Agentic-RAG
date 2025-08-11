from cskh_processor import parse_cskh_process
from milvus_manager import create_cskh_collection, insert_cskh_steps, connect_milvus
from config import FULL_PROCESS_FILE

if __name__ == "__main__":
    print("Connecting to Milvus...")
    connect_milvus()
    print("Parsing CSKH process document...")
    cskh_steps = parse_cskh_process(FULL_PROCESS_FILE)
    
    print("Creating Milvus collection...")
    collection = create_cskh_collection()
    
    print("Inserting CSKH steps into Milvus...")
    insert_cskh_steps(cskh_steps)
    
    print("Milvus initialization complete.")
