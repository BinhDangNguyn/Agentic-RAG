import google.generativeai as genai
import json
import uuid
import requests  # Import requests library

from config import get_db_connection, OLLAMA_URL, GEMINI_API_KEY
from logger import logger
from decimal import Decimal

# --- Constants ---
TOUR_TABLE_SCHEMA = """
Table: tour
Columns:
- id (INTEGER, PRIMARY KEY)
- tour_name (TEXT)
- destination (TEXT)
- duration (TEXT, e.g., '3D2N')
- price_original (INTEGER)
- current_price (INTEGER)
- rating (INTEGER, 1-100, representing 0.1 to 10.0 stars)
- reviews_count (INTEGER)
- includes (TEXT)
- departure_dates (TEXT)
- available_seats (INTEGER)
- suitable_for (TEXT, e.g., 'Families', 'Couples', 'Solo')
- description (TEXT)
- embedding_vector (VECTOR, for semantic search)
"""

# --- Ollama Model Wrapper ---
class OllamaModel:
    """
    A wrapper class for the Ollama API to mimic the Gemini GenerativeModel.
    It is stateless and does not maintain a conversation history.
    """
    def __init__(self, model_name="gemma3"):
        self.model_name = model_name

    def generate_content(self, prompt):
        """
        Generates content using the Ollama API. The 'prompt' is expected
        to be a self-contained string holding the full context.
        """
        # The prompt from the functions already contains the full context.
        # We create a temporary message history for the API call.
        messages = [{"role": "user", "content": prompt}]

        try:
            # Use the OLLAMA_URL from the config file
            res = requests.post(
                OLLAMA_URL,
                json={
                    "model": self.model_name,
                    "messages": messages,
                    "stream": False
                }
            )
            res.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)

            response_data = res.json()
            assistant_reply = response_data.get("message", {}).get("content", "")

            # Mimic the structure of the Gemini response object
            class MockResponse:
                def __init__(self, text):
                    self.text = text

            return MockResponse(assistant_reply)

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to connect to Ollama at {OLLAMA_URL}: {e}")
            class MockResponse:
                def __init__(self, text):
                    self.text = f"Error: Could not connect to Ollama. {e}"
            return MockResponse(f"Error: Could not connect to Ollama. {e}")

def setup_database(conn):
    """Ensures the conversation_log table exists."""
    create_table_query = """
    CREATE TABLE IF NOT EXISTS conversation_log (
        id SERIAL PRIMARY KEY,
        session_id UUID NOT NULL,
        "timestamp" TIMESTAMPTZ DEFAULT NOW(),
        role VARCHAR(10) NOT NULL, -- 'user' or 'gemini'
        content TEXT
    );
    """
    try:
        with conn.cursor() as cur:
            cur.execute(create_table_query)
            conn.commit()
        logger.info("Database ready for logging.")
    except Exception as e:
        logger.error(f"Error setting up database: {e}")
        conn.rollback()

def log_message(conn, session_id, role, content):
    """Logs a message to the conversation_log table."""
    insert_query = """
    INSERT INTO conversation_log (session_id, role, content)
    VALUES (%s, %s, %s);
    """
    try:
        with conn.cursor() as cur:
            cur.execute(insert_query, (session_id, role, content))
            conn.commit()
    except Exception as e:
        logger.error(f"Error logging message: {e}")
        conn.rollback()

def setup_gemini():
    """Configures the Google Generative AI models."""
    if not GEMINI_API_KEY:
        logger.error("Gemini API key not found. Please check your secrets.json file.")
        return None, None
    genai.configure(api_key=GEMINI_API_KEY)
    embedding_model = genai.get_model("text-embedding-004")
    generative_model = genai.GenerativeModel("gemini-1.5-flash")
    logger.info("Using Gemini models for generation and embedding.")
    return embedding_model, generative_model

def setup_ollama():
    """Initializes the Ollama model wrapper for generation and Gemini for embeddings."""
    if not OLLAMA_URL:
        logger.error("Ollama URL not found in secrets.json.")
        return None, None
    if not GEMINI_API_KEY:
        logger.error("Gemini API key not found in secrets.json (required for embeddings).")
        return None, None

    # Configure Gemini for embeddings
    genai.configure(api_key=GEMINI_API_KEY)
    embedding_model = genai.get_model("text-embedding-004")
    
    # Initialize Ollama for generation
    generative_model = OllamaModel()
    
    logger.info("Using Ollama for generation and Gemini for embeddings.")
    return embedding_model, generative_model

def get_query_embedding(model, text):
    """Generates an embedding for the user's query using the Gemini embedding model."""
    try:
        response = genai.embed_content(
            model=model,
            content=text,
            task_type="retrieval_query"
        )
        return response["embedding"]
    except Exception as e:
        logger.error(f"Failed to generate query embedding: {e}")
        return None

def find_similar_tours(conn, query_vector):
    """Finds the top 3 most similar tours using vector similarity search."""
    if not conn or not query_vector:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT tour_name, destination, current_price, duration, rating, description
                FROM tour
                ORDER BY embedding_vector <=> %s
                LIMIT 3;
            """, (str(query_vector),))
            results = cur.fetchall()
            tours = [
                {
                    "name": row[0],
                    "destination": row[1],
                    "price": row[2],
                    "duration": row[3],
                    "rating": row[4],
                    "description": row[5]
                }
                for row in results
            ]
            return tours
    except Exception as e:
        logger.error(f"Failed to perform vector search: {e}")
        logger.error("Please ensure the 'pgvector' extension is enabled in your PostgreSQL database.")
        return []

def determine_intent(generative_model, user_query):
    """Determines the user's intent: vector_search, direct_sql_query, or simple_chat."""
    prompt = f"""
    You are an AI assistant that classifies user queries about travel tours.
    Classify the following user query into one of these categories:
    - 'vector_search': For general, semantic, or descriptive queries (e.g., "I want a relaxing beach vacation", "something for adventure lovers").
    - 'direct_sql_query': For specific, data-driven queries that require filtering, sorting, or calculations based on tour attributes (e.g., "Show me tours under 2,000,000 VND", "Which tour has the highest rating?", "tours with best price per rate").
    - 'simple_chat': For conversational greetings or non-query statements (e.g., "Hi", "Thank you", "What can you do?").

    Return only the category name as a single word.

    User query: "{user_query}"
    Category:
    """
    try:
        response = generative_model.generate_content(prompt)
        return response.text.strip().lower()
    except Exception as e:
        logger.error(f"Failed to determine intent: {e}")
        return "simple_chat" # Default to simple chat if intent detection fails

def generate_sql_query(generative_model, user_query, schema):
    """Generates a PostgreSQL query based on the user's request and table schema."""
    prompt = f"""
    You are an expert PostgreSQL data analyst. Your task is to write a single, efficient SQL query to retrieve data from the 'tour' table.
    The table schema is as follows:

    {schema}

    The user's question is: "{user_query}"

    IMPORTANT:
    - Return ONLY the SQL query, no explanations, no markdown, no extra text.
    - Ensure the query is syntactically correct PostgreSQL.
    - If the user asks for "price per rate", calculate it as current_price / (rating / 10.0) and order by it.
    - Limit the results to 5 tours.
    - Select relevant columns like tour_name, destination, current_price, rating, description.
    - If a calculation like "price per rate" is requested, include it in the SELECT statement.

    SQL Query:
    """
    try:
        response = generative_model.generate_content(prompt)
        sql_query = response.text.strip()
        # Remove markdown code block if present
        if sql_query.startswith("```sql") and sql_query.endswith("```"):
            sql_query = sql_query[len("```sql"): -len("```")].strip()
        elif sql_query.startswith("```") and sql_query.endswith("```"):
            sql_query = sql_query[len("```"): -len("```")].strip()
        return sql_query
    except Exception as e:
        logger.error(f"Failed to generate SQL query: {e}")
        return None

def execute_sql_query(conn, sql_query):
    """Executes a given SQL query and returns the results."""
    if not conn or not sql_query:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute(sql_query)
            # Fetch column names for better result formatting
            col_names = [desc[0] for desc in cur.description]
            results = cur.fetchall()
            # Convert results to a list of dictionaries
            formatted_results = []
            for row in results:
                formatted_row = {}
                for i, col_name in enumerate(col_names):
                    value = row[i]
                    if isinstance(value, Decimal):
                        formatted_row[col_name] = float(value) # Convert Decimal to float
                    else:
                        formatted_row[col_name] = value
                formatted_results.append(formatted_row)
            return formatted_results
    except Exception as e:
        logger.error(f"Failed to execute SQL query: {sql_query}\nError: {e}")
        return []

def generate_final_response(generative_model, user_query, data_results, intent):
    """Generates a natural language response based on the search results and intent."""
    if not data_results:
        return "I'm sorry, but I couldn't find any tours that match your request. Could you try asking in a different way?"

    if intent == "simple_chat":
        return data_results # In this case, data_results is the direct chat response

    prompt = f"""
You are a helpful and friendly travel agent.

A user has asked the following question: "{user_query}"

Based on their question, I have found the following information:

{json.dumps(data_results, indent=2, ensure_ascii=False)}

Please synthesize this information into a friendly and helpful response. 
Suggest one or two of the most relevant tours or provide the requested data clearly.
Be conversational and explain why the tours are a good fit or present the data in an easy-to-understand manner.
"""
    try:
        response = generative_model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        logger.error(f"Failed to generate final response: {e}")
        return "I'm having a little trouble formulating a response right now. Please try again shortly."

def main():
    """Main loop to run the tour query agent."""
    logger.info("--- Starting Tour Query Agent ---")

    # --- Model Selection ---
    model_choice = ""
    while model_choice not in ["1", "2"]:
        model_choice = input("Choose a model to use:\n1. Gemini (Cloud)\n2. Ollama (Local)\nEnter choice (1 or 2): ")

    embedding_model, generative_model = None, None
    if model_choice == "1":
        embedding_model, generative_model = setup_gemini()
    else:
        embedding_model, generative_model = setup_ollama()

    if not generative_model or not embedding_model:
        logger.error("Failed to initialize models. Exiting.")
        return

    conn = get_db_connection()
    if not conn:
        logger.error("Could not establish database connection. Exiting.")
        return

    setup_database(conn)
    session_id = str(uuid.uuid4())

    print("\n🤖 Hello! I am your AI Travel Agent. How can I help you plan your next trip?")
    print("   Type 'exit' to end the conversation.")

    try:
        while True:
            user_query = input("\n🧑 You: ")
            if user_query.lower() == 'exit':
                print("\n🤖 Goodbye! Happy travels!")
                break

            log_message(conn, session_id, 'user', user_query)
            logger.info(f"User query: {user_query}")
            print("\n🤖 Thinking...")

            intent = determine_intent(generative_model, user_query)
            logger.info(f"Detected intent: {intent}")

            data_results = []
            final_response_text = ""

            if intent == "vector_search":
                query_vector = get_query_embedding(embedding_model, user_query)
                if query_vector:
                    data_results = find_similar_tours(conn, query_vector)
                final_response_text = generate_final_response(generative_model, user_query, data_results, intent)

            elif intent == "direct_sql_query":
                sql_query = generate_sql_query(generative_model, user_query, TOUR_TABLE_SCHEMA)
                if sql_query:
                    logger.info(f"Generated SQL: {sql_query}")
                    data_results = execute_sql_query(conn, sql_query)
                final_response_text = generate_final_response(generative_model, user_query, data_results, intent)

            elif intent == "simple_chat":
                # For simple chat, just respond directly using the generative model
                try:
                    # The prompt is simple, just the user query.
                    response = generative_model.generate_content(f"User says: {user_query}. Respond as a friendly travel agent.")
                    final_response_text = response.text.strip()
                except Exception as e:
                    logger.error(f"Simple chat response failed: {e}")
                    final_response_text = "I'm not sure how to respond to that. Can you ask about tours?"

            else:
                final_response_text = "I didn't understand your request. Can you please rephrase it?"

            print(f"\n🤖 AI Agent: {final_response_text}")
            log_message(conn, session_id, 'gemini', final_response_text)

    finally:
        if conn:
            conn.close()
            logger.info("Database connection closed.")
        logger.info("--- Tour Query Agent Shut Down ---")

if __name__ == "__main__":
    main()
