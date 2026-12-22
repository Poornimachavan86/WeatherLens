from database.db import get_connection
import pandas as pd
import streamlit as st


def load_table(table_name, limit=500):
    """Read records from an approved WeatherLens table."""

    allowed_tables = {
        "forecast_snapshots",
        "weather_evaluation",
        "weather_alerts",
        "system_runs"
    }

    if table_name not in allowed_tables:
        raise ValueError("Invalid table name")

    try:
        with get_connection("weatherlens") as connection:
            query = f"SELECT * FROM {table_name} ORDER BY id DESC LIMIT %s"
            return pd.read_sql_query(
                query,
                connection,
                params=(limit,)
            )

    except Exception as error:
        st.error(f"Unable to load {table_name}: {error}")
        return pd.DataFrame()


def database_status():
    """Check Azure PostgreSQL connection."""

    try:
        with get_connection("weatherlens") as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database()")
                return True, cursor.fetchone()[0]

    except Exception as error:
        return False, str(error)


def show_table(table_name):
    """Render a WeatherLens table with an accessible description."""

    data = load_table(table_name)

    if data.empty:
        st.info(f"No records available in {table_name} yet.")
    else:
        st.dataframe(
            data,
            hide_index=True,
            alt=f"Records from {table_name}",
        )