import psycopg2
import os
from dotenv import load_dotenv
from contextlib import contextmanager


load_dotenv()


DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     os.getenv("DB_PORT", "5432"),
    "dbname":   os.getenv("DB_NAME", "zomato_lens"),
    "user":     os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD")
}


def get_connection():
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        yield conn
    except psycopg2.OperationalError as e:
        raise ConnectionError(f"Could not connect to database: {e}")
    finally:
        if conn:
            conn.close()



