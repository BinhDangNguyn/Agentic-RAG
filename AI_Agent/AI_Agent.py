import json
import psycopg2
import google.generativeai as genai
import uuid

# --- Load configuration ---
with open("D:/Automation/Code/SQLData_Update/secrets.json", "r") as f:
    secrets = json.load(f)

# --- Gemini config ---
genai.configure(api_key=secrets["gemini"]["api_key"])
gemini_model = genai.GenerativeModel("gemini-2.5-flash")

# --- PostgreSQL Connection ---
pg = secrets["postgres"]
conn = psycopg2.connect(
    dbname=pg["database"],
    user=pg["user"],
    password=pg["password"],
    host=pg["host"],
    port=pg["port"]
)
cur = conn.cursor()

# --- Database Setup for Logging ---
def setup_database():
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
        cur.execute(create_table_query)
        conn.commit()
        print("Database ready for logging.")
    except Exception as e:
        print(f"Error setting up database: {e}")
        conn.rollback()

def log_message(session_id, role, content):
    """Logs a message to the conversation_log table."""
    insert_query = """
    INSERT INTO conversation_log (session_id, role, content)
    VALUES (%s, %s, %s);
    """
    try:
        cur.execute(insert_query, (session_id, role, content))
        conn.commit()
    except Exception as e:
        print(f"Error logging message: {e}")
        conn.rollback()

# --- Analyze user prompt -> filter data ---
def find_matching_tours(user_prompt, conversation_history):
    # We'll keep the system prompt simple for now, but you could enhance it
    # to use the full conversation history for more complex context.
    system_prompt = f"""
You are a travel assistant.

The user will describe what kind of tour they are looking for.
Your task is to extract a structured JSON object from their request, based on the following keys:

- destination: string (e.g., "beach", "Hanoi", "mountain")
- max_price: integer (maximum price in VND)
- duration: string (e.g., "3D2N")
- suitable_for: string (e.g., "Families", "Couples", "Solo")

IMPORTANT:
- Return only **pure JSON**, no explanation, no markdown, no extra text.
- If a value is not mentioned by the user, exclude that key from the JSON.

User request: "{user_prompt}"

"""

    try:
        response = gemini_model.generate_content(system_prompt)
        filters = json.loads(response.text.strip())
    except Exception as e:
        print("Error analyzing request from Gemini:", e)
        return []

    # --- Build SQL query ---
    conditions = []
    params = []
    if filters.get("destination"):
        conditions.append("destination ILIKE %s")
        params.append(f"%{filters['destination']}%")
    if filters.get("max_price"):
        conditions.append("current_price <= %s")
        params.append(filters['max_price'])
    if filters.get("duration"):
        conditions.append("duration = %s")
        params.append(filters['duration'])
    if filters.get("suitable_for"):
        conditions.append("suitable_for ILIKE %s")
        params.append(f"%{filters['suitable_for']}%")


    query = "SELECT tour_name, destination, current_price, duration, rating FROM tour"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY rating DESC LIMIT 3"

    try:
        cur.execute(query, tuple(params))
        return cur.fetchall()
    except Exception as e:
        print("SQL Error:", e)
        return []

# --- Generate AI response from query results ---
def generate_response(user_input, tours, conversation_history):
    if not tours:
        return "I couldn't find a tour matching your request. Could you describe it in more detail?"

    # Create a summary of the conversation for the prompt
    history_summary = "\n".join([f"{msg['role']}: {msg['content']}" for msg in conversation_history])

    prompt = f"""
You are a friendly and helpful travel assistant.
Based on the conversation so far and the latest user request, provide a helpful response.

Conversation History:
{history_summary}

User's latest request: "{user_input}"

Here are some tours that match the request:
{json.dumps(tours, indent=2, ensure_ascii=False)}

Please suggest 1-2 of the most suitable tours to the user.
Keep your response concise, clear, and friendly.
"""
    try:
        response = gemini_model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Error generating response from Gemini: {e}"

# --- Main communication loop ---
if __name__ == "__main__":
    try:
        setup_database()
        session_id = str(uuid.uuid4())
        conversation_history = []

        print("Gemini Travel Tour Assistant is ready! Type 'exit' to quit.")
        while True:
            user_input = input("You: ")
            if user_input.lower() == "exit":
                print("Goodbye!")
                break

            # Log user message
            log_message(session_id, 'user', user_input)
            conversation_history.append({"role": "user", "content": user_input})


            tours = find_matching_tours(user_input, conversation_history)
            reply = generate_response(user_input, tours, conversation_history)

            # Log Gemini's response
            log_message(session_id, 'gemini', reply)
            conversation_history.append({"role": "gemini", "content": reply})

            print(f"\nGemini: {reply}\n")
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
        print("Database connection closed.")





# # --- Function to find tours from PostgreSQL based on user request ---
# def find_matching_tours(user_prompt):
#     # Send prompt to Gemini to generate natural language query
#     system_prompt = f"""Below is the user's tour request:
# "{user_prompt}".
# # Please analyze and return a JSON object with the following criteria (if any): 
# # - destination
# # - max_price
# # - duration (e.g., 3D2N)
# # - suitable_for (family, couple, etc)

# # Return a well-structured JSON.
# # """

#     response = genai.generate_text(model="models/gemini-1.0-pro", prompt=system_prompt)
#     try:
#         filters = json.loads(response.text.strip())
#     except Exception as e:
#         print("Error analyzing request:", e)
#         return []

#     # --- Build SQL query from filters ---
#     conditions = []
#     if filters.get("destination"):
#         conditions.append(f"destination ILIKE '%{filters['destination']}%'")
#     if filters.get("max_price"):

#         conditions.append(f"current_price <= {filters['max_price']}")
#     if filters.get("duration"):
#         conditions.append(f"duration = '{filters['duration']}'")
#     if filters.get("suitable_for"):
#         conditions.append(f"suitable_for ILIKE '%{filters['suitable_for']}%'")

#     query = "SELECT tour_name, destination, current_price, duration, rating FROM tour"
#     if conditions:
#         query += " WHERE " + " AND ".join(conditions)

#     query += " ORDER BY rating DESC LIMIT 3"

#     cur.execute(query)
#     results = cur.fetchall()
#     return results

# # --- Function to generate AI response from tour results ---
# def generate_response(user_input, tours):
#     if not tours:
#         return "I couldn't find a suitable tour for your request. Please try to be more specific!"

#     system_prompt = f"""
# You are a travel assistant. The user asks: "{user_input}"
# Below are the 3 most suitable tours found by the system:
# {json.dumps(tours, indent=2, ensure_ascii=False)}

# Please write a friendly response, suggesting 1-2 reasonable, simple, and easy-to-read tours.
# """
#     prompt=system_prompt
#     model = genai.GenerativeModel("gemini-pro")
#     response = model.generate_content(prompt)
#     filters = json.loads(response.text.strip())

#     response = genai.generate_text(model="models/gemini-1.0-pro", )
#     return response.text.strip()

# # --- User communication loop ---
# print("Gemini Travel Tour Assistant. Type 'exit' to quit.")
# while True:
#     user_input = input("You: ")
#     if user_input.lower() == "exit":
#         break

#     print("Processing request...")
#     tours = find_matching_tours(user_input)
#     reply = generate_response(user_input, tours)
#     print(f"\nGemini: {reply}\n")
