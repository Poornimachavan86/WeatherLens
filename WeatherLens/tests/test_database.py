
from database.db import get_connection, get_setting


def test_azure_database_connection():
    connection = get_connection()

    assert connection is not None

    connection.close()


def test_database_name():
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("SELECT current_database()")

    database_name = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    assert database_name == get_setting("PGDATABASE")


def test_database_version():
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("SELECT version()")

    version = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    assert "PostgreSQL" in version
