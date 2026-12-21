
import streamlit as st

from dashboard_utils import show_table

st.set_page_config(
    page_title="System Health",
    page_icon="⚙️",
    layout="wide"
)

st.title("⚙️ System Health")

st.markdown("### Azure PostgreSQL")

try:

    from database.db import get_connection

    connection = get_connection()

    with connection.cursor() as cursor:

        cursor.execute(
            "SELECT current_database(), version()"
        )

        result = cursor.fetchone()

    connection.close()

    st.success("Database connected")

    st.write("Database:", result[0])
    st.write("Version:", result[1])

except Exception as error:

    st.error(f"Database connection failed: {error}")

st.markdown("### Pipeline execution history")

show_table("system_runs")
