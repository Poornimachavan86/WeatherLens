
import streamlit as st

from dashboard_utils import show_table

st.set_page_config(
    page_title="Place Details",
    page_icon="📍",
    layout="wide"
)

st.title("📍 Place Details")

city = st.selectbox(
    "Select city",
    [
        "Hyderabad",
        "Mumbai",
        "Delhi",
        "Chennai"
    ]
)

st.subheader(f"{city} Weather Information")

st.write(
    "Explore available forecast snapshots and "
    "historical weather information."
)

show_table("forecast_snapshots")
