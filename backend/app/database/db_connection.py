
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv


# Locate the backend directory and load its .env file
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE)


def get_connection():
    """
    Establish and return a PostgreSQL connection to Supabase.

    Returns:
        psycopg2.extensions.connection: Active database connection.

    Raises:
        RuntimeError: If DATABASE_URL is not configured.
        psycopg2.Error: If the database connection fails.
    """

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is missing. Check the backend .env file."
        )

    connection = psycopg2.connect(
        database_url,
        connect_timeout=10
    )

    return connection
