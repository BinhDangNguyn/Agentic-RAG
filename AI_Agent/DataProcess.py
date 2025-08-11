import gspread
import pandas as pd
import json
from oauth2client.service_account import ServiceAccountCredentials

from config import get_db_connection, GOOGLE_CREDS_FILE
from logger import logger

# --- Constants ---
GOOGLE_SHEETS_SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

def get_google_sheet(sheet_name):
    """Connects to Google Sheets and returns a specific sheet."""
    try:
        creds = ServiceAccountCredentials.from_json_keyfile_name(GOOGLE_CREDS_FILE, GOOGLE_SHEETS_SCOPE)
        client = gspread.authorize(creds)
        sheet = client.open(sheet_name).sheet1
        logger.info(f"Successfully connected to Google Sheet: {sheet_name}")
        return sheet
    except Exception as e:
        logger.error(f"Failed to connect to Google Sheets: {e}")
        return None

def sync_data_from_sheet(sheet, conn):
    """Fetches data from the sheet and syncs it with the database."""
    if not sheet or not conn:
        return

    try:
        data = sheet.get_all_records()
        df = pd.DataFrame(data)
        logger.info(f"Fetched {len(df)} records from the Google Sheet.")
    except Exception as e:
        logger.error(f"Failed to fetch data from Google Sheet: {e}")
        return

    with conn.cursor() as cur:
        try:
            cur.execute("SELECT id FROM tour")
            existing_ids = set([row[0] for row in cur.fetchall()])
            logger.info(f"Found {len(existing_ids)} existing tour IDs in the database.")
        except Exception as e:
            logger.error(f"Failed to query existing tour IDs: {e}")
            return

        new_tours_count = 0
        for _, row in df.iterrows():
            tour_id = row['id']
            if tour_id not in existing_ids:
                try:
                    embedding_data = f"Tour: {row['destination']} | Price: {row['current_price']:,}VND | Rating: {row['rating']/10:.1f}* ({row['reviews_count']} reviews) | Duration: {row['duration']} | Seats left: {row['available_seats']}"
                    
                    cur.execute("""
                        INSERT INTO tour (
                            id, tour_name, destination, duration, price_original, current_price, rating, 
                            reviews_count, includes, departure_dates, available_seats, suitable_for, description,
                            metadata, embedding_data
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        row['id'], row['tour_name'], row['destination'], row['duration'],
                        row['price_original'], row['current_price'], row['rating'], row['reviews_count'],
                        row['includes'], row['departure_dates'], row['available_seats'], row['suitable_for'],
                        row['description'], json.dumps(row.to_dict()), embedding_data
                    ))
                    new_tours_count += 1
                except Exception as e:
                    logger.error(f"Failed to insert new tour with ID {tour_id}: {e}")
        
        conn.commit()
        logger.info(f"Successfully added {new_tours_count} new tours to the database.")

def main():
    """Main function to run the data processing script."""
    logger.info("--- Starting Data Processing Job ---")
    
    conn = get_db_connection()
    if not conn:
        logger.error("Could not establish database connection. Exiting.")
        return

    sheet = get_google_sheet("My_Tour_Data")
    if not sheet:
        logger.error("Could not open Google Sheet. Exiting.")
        if conn:
            conn.close()
        return

    sync_data_from_sheet(sheet, conn)

    if conn:
        conn.close()
        logger.info("Database connection closed.")
    
    logger.info("--- Data Processing Job Finished ---")

if __name__ == "__main__":
    main()
