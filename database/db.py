import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

# Load local credentials from .env
load_dotenv(ROOT / ".env")


def get_database_config():

    # First read local environment variables.
    config = {
        "host": os.getenv("PGHOST"),
        "port": os.getenv("PGPORT", "5432"),
        "dbname": os.getenv("PGDATABASE"),
        "user": os.getenv("PGUSER"),
        "password": os.getenv("PGPASSWORD"),
        "sslmode": os.getenv("PGSSLMODE", "require"),
    }

    # When running on Streamlit Cloud, use Streamlit Secrets.
    try:
        import streamlit as st

        if "postgres" in st.secrets:
            secrets = st.secrets["postgres"]

            for key in config:
                config[key] = secrets.get(
                    key,
                    config[key]
                )

    except Exception:
        # If Streamlit Secrets are unavailable,
        # continue using local .env credentials.
        pass

    return config


def get_connection(database=None):

    config = get_database_config()

    if not config["host"] or not config["user"] or not config["password"]:
        raise ValueError(
            "Database credentials are missing. "
            "Check your .env or Streamlit secrets.toml file."
        )

    if database:
        config["dbname"] = database

    return psycopg.connect(
        **config,
        connect_timeout=20
    )


def test_connection():

    with get_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    current_database(),
                    current_user,
                    version();
            """)

            return cursor.fetchone()


if __name__ == "__main__":

    result = test_connection()

    print("=" * 45)
    print("WEATHERLENS AZURE DATABASE")
    print("=" * 45)

    print("Database:", result[0])
    print("Username:", result[1])
    print("Version:", result[2].split(",")[0])

    print("\nDATABASE CONNECTION SUCCESSFUL!")
