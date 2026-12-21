
import streamlit as st

st.set_page_config(
    page_title="WeatherLens",
    page_icon="🌦️",
    layout="wide"
)

st.title("🌦️ WeatherLens")

st.subheader(
    "Cloud-Based Weather Monitoring "
    "and Forecasting Platform"
)

st.write(
    """
    Welcome to WeatherLens.

    Use the sidebar to explore:
    
    1. Overview
    2. Place Details
    3. Forecast Trust
    4. Weather Intelligence & Alerts
    5. System Health
    """
)

st.info(
    "Select a page from the sidebar to begin."
)
