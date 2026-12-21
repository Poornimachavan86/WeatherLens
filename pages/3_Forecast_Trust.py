
import streamlit as st

from dashboard_utils import show_table

st.set_page_config(
    page_title="Forecast Trust",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Forecast Trust")

st.write(
    "Compare ECMWF IFS and NOAA GFS Global "
    "against ERA5 reference observations."
)

st.markdown("### Forecast evaluation records")

show_table("weather_evaluation")

st.info(
    "MAE, bias and model trust scores will be "
    "displayed using the stored evaluation results."
)
