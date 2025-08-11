

import psycopg2
from psycopg2 import sql
import os
from dotenv import load_dotenv
from config import PG_CONFIG, CUSTOMER_JOURNEY_TABLE

def setup_database():
    """
    Connects to the PostgreSQL database and creates the customer_journey table
    if it doesn't exist.
    """
    conn = None
    try:
        # Connect to the PostgreSQL server
        print("Connecting to the PostgreSQL database...")
        conn = psycopg2.connect(**PG_CONFIG)
        cur = conn.cursor()

        # SQL statement to create the table
        create_table_query = f"""
        CREATE TABLE IF NOT EXISTS {CUSTOMER_JOURNEY_TABLE} (
            customer_id TEXT PRIMARY KEY,
            chat_log JSONB,
            step_1_greeting TEXT,
            step_2_version_interest TEXT,
            step_2_version_selected TEXT,
            step_2_subject_selected TEXT,
            step_3_schedule_sent BOOLEAN DEFAULT FALSE,
            step_4_class_info_sent BOOLEAN DEFAULT FALSE,
            step_5_promo_info_sent BOOLEAN DEFAULT FALSE,
            step_6_class_choice TEXT,
            step_7_subjects_registered TEXT,
            step_8_info_provided TEXT,
            step_9_deposit_explained BOOLEAN DEFAULT FALSE,
            step_10_payment_details_sent BOOLEAN DEFAULT FALSE,
            step_11_share_proof_received TEXT,
            step_12_confirmation_sent BOOLEAN DEFAULT FALSE,
            metadata JSONB,
            purchase_status TEXT DEFAULT 'PENDING',
            last_updated TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """

        print(f"Creating table '{CUSTOMER_JOURNEY_TABLE}' if it doesn't exist...")
        cur.execute(create_table_query)

        # Create a trigger to update the last_updated timestamp
        create_trigger_query = f"""
        CREATE OR REPLACE FUNCTION update_last_updated_column()
        RETURNS TRIGGER AS $$
        BEGIN
           NEW.last_updated = NOW();
           RETURN NEW;
        END;
        $$ language 'plpgsql';

        DROP TRIGGER IF EXISTS update_customer_journey_last_updated ON {CUSTOMER_JOURNEY_TABLE};
        CREATE TRIGGER update_customer_journey_last_updated
        BEFORE UPDATE ON {CUSTOMER_JOURNEY_TABLE}
        FOR EACH ROW
        EXECUTE FUNCTION update_last_updated_column();
        """
        cur.execute(create_trigger_query)

        conn.commit()
        print("✅ Table setup complete.")

    except (Exception, psycopg2.DatabaseError) as error:
        print(f"❌ Error while setting up PostgreSQL database: {error}")
    finally:
        if conn is not None:
            conn.close()
            print("Database connection closed.")

if __name__ == '__main__':
    setup_database()

