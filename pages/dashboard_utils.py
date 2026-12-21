
import streamlit as st
import pandas as pd

from database.db import get_connection


TABLES = [
    "forecast_snapshots",
    "weather_evaluation",
    "weather_alerts",
    "system_runs"
]


def load_table(table_name):

    if table_name not in TABLES:
        raise ValueError("Invalid table")

    connection = get_connection()

    try:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_name = %s
                )
                """,
                (table_name,)
            )

            exists = cursor.fetchone()[0]

            if not exists:
                return pd.DataFrame()

            cursor.execute(
                f'SELECT * FROM "{table_name}" LIMIT 500'
            )

            rows = cursor.fetchall()

            columns = [
                description.name
                for description in cursor.description
            ]

            return pd.DataFrame(rows, columns=columns)

    finally:
        connection.close()


def show_table(table_name):

    try:

        data = load_table(table_name)

        if data.empty:
            st.info(
                f"No records available in {table_name} yet."
            )
        else:
            st.dataframe(
                data,
                use_container_width=True
            )

    except Exception as error:

        st.error(
            f"Unable to load {table_name}: {error}"
        )
