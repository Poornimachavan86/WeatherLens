
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")


def get_connection(database=None):

    return psycopg.connect(
        host=os.getenv("PGHOST"),
        port=os.getenv("PGPORT", "5432"),
        dbname=database or os.getenv("PGDATABASE"),
        user=os.getenv("PGUSER"),
        password=os.getenv("PGPASSWORD"),
        sslmode=os.getenv("PGSSLMODE", "require"),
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
