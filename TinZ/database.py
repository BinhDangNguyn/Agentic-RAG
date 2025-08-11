import psycopg2
from psycopg2 import Error
from config import DB_HOST, DB_NAME, DB_USER, DB_PASSWORD
import datetime

def connect_db():
    """
    Establishes a connection to the PostgreSQL database.
    """
    conn = None
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        print("Successfully connected to the database.")
    except Error as e:
        print(f"Error connecting to PostgreSQL database: {e}")
    return conn

def create_conversations_table():
    """
    Creates the conversations table if it doesn't exist.
    """
    conn = connect_db()
    if conn:
        try:
            cursor = conn.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS conversations (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                sender_type VARCHAR(50) NOT NULL, -- 'user' or 'bot'
                message_content TEXT NOT NULL,
                timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """
            cursor.execute(create_table_query)
            conn.commit()
            print("Conversations table checked/created successfully.")
        except Error as e:
            print(f"Error creating conversations table: {e}")
        finally:
            if conn:
                cursor.close()
                conn.close()

def insert_message(user_id, sender_type, message_content):
    """
    Inserts a new message into the conversations table.
    """
    conn = connect_db()
    if conn:
        try:
            cursor = conn.cursor()
            insert_query = """
            INSERT INTO conversations (user_id, sender_type, message_content)
            VALUES (%s, %s, %s);
            """
            cursor.execute(insert_query, (user_id, sender_type, message_content))
            conn.commit()
            print(f"Message from {sender_type} for user {user_id} inserted successfully.")
        except Error as e:
            print(f"Error inserting message: {e}")
        finally:
            if conn:
                cursor.close()
                conn.close()

def get_conversation_history(user_id, limit=10):
    """
    Retrieves the last 'limit' messages for a given user_id.
    """
    conn = connect_db()
    history = []
    if conn:
        try:
            cursor = conn.cursor()
            select_query = """
            SELECT sender_type, message_content
            FROM conversations
            WHERE user_id = %s
            ORDER BY timestamp DESC
            LIMIT %s;
            """
            cursor.execute(select_query, (user_id, limit))
            history = cursor.fetchall()
            history.reverse() # To get messages in chronological order
        except Error as e:
            print(f"Error retrieving conversation history: {e}")
        finally:
            if conn:
                cursor.close()
                conn.close()
    return history

if __name__ == "__main__":
    # This block will run only when database.py is executed directly
    # It's useful for initial setup or testing the database connection/table creation
    create_conversations_table()
    # Example usage:
    # insert_message("test_user_123", "user", "Hello bot!")
    # insert_message("test_user_123", "bot", "Hi there!")
    # history = get_conversation_history("test_user_123")
    # for sender, msg in history:
    #     print(f"{sender}: {msg}")
