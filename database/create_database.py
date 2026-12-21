
from database.db import get_connection


DATABASE_NAME = "weatherlens"


def main():

    # Connect to the default PostgreSQL database
    with get_connection(database="postgres") as connection:

        connection.autocommit = True

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT 1
                FROM pg_database
                WHERE datname = %s;
                """,
                (DATABASE_NAME,)
            )

            exists = cursor.fetchone()

            if exists:

                print("WeatherLens database already exists.")

            else:

                cursor.execute(
                    f'CREATE DATABASE "{DATABASE_NAME}";'
                )

                print("WeatherLens database created successfully!")


if __name__ == "__main__":
    main()
