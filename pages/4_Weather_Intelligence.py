
import streamlit as st

from dashboard_utils import show_table

st.set_page_config(
    page_title="Weather Intelligence",
    page_icon="🚨",
    layout="wide"
)

st.title("🚨 Weather Intelligence & Alerts")

st.markdown("### Weather anomaly information")

st.write(
    "This page presents percentile-based and "
    "Z-score-based weather anomaly detection."
)

st.markdown("### Weather alerts")

show_table("weather_alerts")

st.caption(
    "Alert cooldown target: 180 minutes."
)
