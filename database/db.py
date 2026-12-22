import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")


def get_setting(key, default=None):
    # First check local environment variables.
    value = os.getenv(key)

    if value:
        return value

    # Then check Streamlit Cloud secrets.
    try:
        import streamlit as st
        value = st.secrets.get(key, default)
        return value
    except Exception:
        return default


def get_connection(database=None):

    host = get_setting("PGHOST")
    port = get_setting("PGPORT", "5432")
    dbname = database or get_setting("PGDATABASE")
    user = get_setting("PGUSER")
    password = get_setting("PGPASSWORD")
    sslmode = get_setting("PGSSLMODE", "require")

    if not all([host, dbname, user, password]):
        raise ValueError(
            "Database configuration is incomplete. "
            "Check your .env file or Streamlit secrets."
        )

    return psycopg.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
        sslmode=sslmode,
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
