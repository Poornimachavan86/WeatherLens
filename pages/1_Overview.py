
import streamlit as st

from dashboard_utils import show_table

st.set_page_config(
    page_title="WeatherLens Overview",
    page_icon="🌦️",
    layout="wide"
)

st.title("🌦️ WeatherLens")
st.subheader("Weather Monitoring Overview")

st.write(
    "Monitoring Hyderabad, Mumbai, Delhi and Chennai."
)

st.markdown("### Cities monitored")

cols = st.columns(4)

for col, city in zip(
    cols,
    ["Hyderabad", "Mumbai", "Delhi", "Chennai"]
):
    col.metric("City", city)

st.markdown("### Forecast snapshots")

show_table("forecast_snapshots")

st.markdown("### Weather evaluations")

show_table("weather_evaluation")
