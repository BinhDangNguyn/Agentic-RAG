import google.generativeai as genai
import pandas as pd

from config import get_db_connection, GEMINI_API_KEY
from logger import logger

# --- Constants ---
BATCH_SIZE = 100  # Process 100 tours at a time

def setup_gemini():
    """Configures the Google Generative AI model."""
    if not GEMINI_API_KEY:
        logger.error("Gemini API key not found. Please check your secrets.json file.")
        return None
    genai.configure(api_key=GEMINI_API_KEY)
    return genai.get_model("text-embedding-004")

def get_tours_without_embeddings(conn):
    """Fetches all tours that do not have an embedding vector."""
    if not conn:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, tour_name, destination, duration, price_original, current_price,
                       rating, reviews_count, includes, departure_dates, available_seats,
                       suitable_for, description
                FROM tour
                WHERE embedding_vector IS NULL
            """)
            return cur.fetchall()
    except Exception as e:
        logger.error(f"Failed to fetch tours without embeddings: {e}")
        return None

def generate_text_for_embedding(row):
    """Creates a combined text string from a tour's data for embedding."""
    (tour_id, name, dest, duration, price_orig, price_now, rating,
     reviews, includes, dates, seats, target, desc) = row
    return (
        f"Tour: {name}. Destination: {dest}. Duration: {duration}. "
        f"Original Price: {price_orig:,}VND. Current Price: {price_now:,}VND. "
        f"Rating: {rating/10:.1f} stars from {reviews} reviews. "
        f"Includes: {includes}. Departure Dates: {dates}. "
        f"Seats Available: {seats}. Suitable For: {target}. "
        f"Description: {desc}"
    )

def update_embeddings_in_db(conn, tour_ids, embeddings):
    """Updates the database with the newly generated embeddings."""
    if not conn or not tour_ids or not embeddings:
        return
    try:
        with conn.cursor() as cur:
            for tour_id, vector in zip(tour_ids, embeddings):
                cur.execute("UPDATE tour SET embedding_vector = %s WHERE id = %s", (vector, tour_id))
            conn.commit()
            logger.info(f"Successfully updated embeddings for {len(tour_ids)} tours.")
    except Exception as e:
        logger.error(f"Failed to update embeddings in the database: {e}")
        conn.rollback()

def main():
    """Main function to run the data embedding script."""
    logger.info("--- Starting Data Embedding Job ---")

    model = setup_gemini()
    if not model:
        return

    conn = get_db_connection()
    if not conn:
        logger.error("Could not establish database connection. Exiting.")
        return

    rows = get_tours_without_embeddings(conn)
    if not rows:
        logger.info("No tours found without embeddings. Exiting.")
        if conn:
            conn.close()
        return

    logger.info(f"Found {len(rows)} tours to process.")

    for i in range(0, len(rows), BATCH_SIZE):
        batch_rows = rows[i:i + BATCH_SIZE]
        batch_texts = [generate_text_for_embedding(row) for row in batch_rows]
        batch_ids = [row[0] for row in batch_rows]

        try:
            result = genai.embed_content(model="models/text-embedding-004",
                                         content=batch_texts,
                                         task_type="retrieval_document")
            update_embeddings_in_db(conn, batch_ids, result['embedding'])
        except Exception as e:
            logger.error(f"Failed to generate or update embeddings for batch starting at index {i}: {e}")

    if conn:
        conn.close()
        logger.info("Database connection closed.")

    logger.info("--- Data Embedding Job Finished ---")

if __name__ == "__main__":
    main()
