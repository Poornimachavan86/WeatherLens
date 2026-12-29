import pandas as pd
import requests
import streamlit as st

from accuracy import RH_TOL, STATIONS, TEMP_TOL, load_comparison, score

st.title("Accuracy check", anchor=False)
st.caption("Model estimates against readings measured at the city's airport, last 24 hours.")
city = st.segmented_control("City", list(STATIONS), default="Hyderabad") or "Hyderabad"

try:
    pairs = load_comparison(city)
except (requests.RequestException, ValueError, KeyError):
    st.error("Could not reach the station or forecast service. Try again in a few minutes.")
    st.stop()
if pairs.empty:
    st.info("No station readings are available for this period.")
    st.stop()

result, latest = score(pairs), pairs.iloc[-1]
local = pairs  # times are UTC so that all countries are consistent
now = st.columns(2)
now[0].metric(f"Measured temperature ({STATIONS[city][0]})", f"{latest.station_temp:.0f} °C",
              f"model {latest.model_temp - latest.station_temp:+.1f} °C", delta_color="off")
now[1].metric("Measured humidity", f"{latest.station_rh:.0f}%",
              f"model {latest.model_rh - latest.station_rh:+.0f} points", delta_color="off")
st.caption(f"Reading taken {local.time.iloc[-1]:%d %b, %H:%M} UTC.")

hits = st.columns(4)
hits[0].metric(f"Temperature within ±{TEMP_TOL:.0f} °C", f"{result['temp_hit']:.0f}%")
hits[1].metric("Temperature mean error", f"{result['temp_mae']:.1f} °C")
hits[2].metric(f"Humidity within ±{RH_TOL:.0f} points", f"{result['rh_hit']:.0f}%")
hits[3].metric("Humidity mean error", f"{result['rh_mae']:.1f} points")
st.caption(f"{result['samples']} hourly pairs. These are measured results, not a guarantee.")

st.subheader("Temperature, °C", anchor=False)
st.line_chart(local, x="time", y=["station_temp", "model_temp"])
st.subheader("Relative humidity, %", anchor=False)
st.line_chart(local, x="time", y=["station_rh", "model_rh"])
st.download_button("Download comparison CSV", local.to_csv(index=False),
                   f"{city}_accuracy.csv", "text/csv")
