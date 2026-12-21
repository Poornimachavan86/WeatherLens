
import streamlit as st

st.set_page_config(
    page_title="WeatherLens",
    page_icon="🌦️",
    layout="wide"
)

st.title("🌦️ WeatherLens")

st.subheader(
    "Cloud-Based Real-Time Weather Monitoring "
    "and Forecasting Platform"
)

st.write(
    "Welcome to WeatherLens. "
    "Explore weather forecasts, model evaluation, "
    "anomaly detection and weather alerts."
)

st.info(
    "Dashboard foundation is ready. "
    "Connect the completed project pages and "
    "database queries as they are implemented."
)
import streamlit as st

st.set_page_config(
    page_title="WeatherLens | Weather Intelligence",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🌦️ WeatherLens")
st.subheader("Cloud-Based Real-Time Weather Monitoring and Forecasting Platform")

st.markdown("""
Welcome to **WeatherLens**!

Monitor weather conditions across Indian cities, compare forecast models,
evaluate forecast accuracy, and identify unusual weather conditions.
""")

st.divider()

st.sidebar.title("🌦️ WeatherLens")
st.sidebar.caption("Weather Intelligence Platform")

st.sidebar.info("""
**Monitoring Cities**

- Hyderabad
- Mumbai
- Delhi
- Chennai

**Forecast Models**

- ECMWF IFS
- NOAA GFS Global
""")

st.markdown("### Project Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Cities Monitored", "4")

with col2:
    st.metric("Forecast Models", "2")

with col3:
    st.metric("Forecast Horizon", "48 Hours")

st.markdown("### Dashboard Navigation")

st.write("""
Use the pages in the left sidebar to explore:
""")

st.markdown("""
1. **Overview** – Weather summaries and city comparisons.
2. **Place Details** – Individual city weather forecasts.
3. **Forecast Trust** – ECMWF and NOAA model evaluation.
4. **Weather Intelligence** – Anomaly detection and alerts.
5. **System Health** – Database and collection pipeline status.
""")

st.divider()

st.success("WeatherLens dashboard interface initialized successfully.")

st.caption("Data source: Open-Meteo | Database: Azure PostgreSQL")