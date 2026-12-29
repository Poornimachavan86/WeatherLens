import pandas as pd
import requests
import streamlit as st

from accuracy import humidity_from_dewpoint
from insights import air_quality, conditions, find_places, forecast_alerts, nearest_station

st.title("Exact place", anchor=False)
with st.form("explore"):
    query = st.text_input("Area, street, town or city", "Peerzadiguda, Hyderabad")
    st.form_submit_button("Search", type="primary")
try:
    places = find_places(query.strip()) if query.strip() else []
    if not places:
        st.warning("No match. Add the city or state name.")
        st.stop()
    place = st.selectbox("Choose the exact match", places, format_func=lambda p: p["name"])
    data = conditions(place["lat"], place["lon"])
except (requests.RequestException, ValueError, KeyError):
    st.error("Search or weather service is unavailable. Try again shortly.")
    st.stop()

st.map(pd.DataFrame([place]), latitude="lat", longitude="lon", zoom=12, size=80)
st.caption(f"{place['lat']:.4f}, {place['lon']:.4f}. Place search © OpenStreetMap contributors.")

now = data["current"]
st.subheader("Model estimate for this point", anchor=False)
st.caption(f"Local time {now['time'].replace('T', ' ')}")
a, b, c = st.columns(3)
a.metric("Temperature", f"{now['temperature_2m']} °C")
b.metric("Relative humidity", f"{now['relative_humidity_2m']}%", help="Moisture in the air compared "
         "with the most it can hold at this temperature. It can be high below 0 °C.")
c.metric("Dew point", f"{now['dew_point_2m']} °C")
d, e, f = st.columns(3)
d.metric("Pressure", f"{now['pressure_msl']:.0f} hPa")
e.metric("Visibility", "—" if now.get("visibility") is None else f"{now['visibility'] / 1000:.0f} km")
f.metric("Highest UV today", data["daily"]["uv_index_max"][0])
st.caption(f"Sunrise {data['daily']['sunrise'][0][-5:]}, sunset {data['daily']['sunset'][0][-5:]}")

try:
    air = air_quality(place["lat"], place["lon"])
    g, h, i = st.columns(3)
    g.metric("Air quality (US AQI)", air["us_aqi"])
    h.metric("PM2.5 µg/m³", air["pm2_5"])
    i.metric("PM10 µg/m³", air["pm10"])
except (requests.RequestException, ValueError, KeyError):
    st.info("Air quality is unavailable right now.")

st.subheader("Nearest measured reading", anchor=False)
try:
    s = nearest_station(place["lat"], place["lon"])
except (requests.RequestException, ValueError, KeyError):
    s = None
if s:
    x, y = st.columns(2)
    x.metric("Measured temperature", f"{s['temp']} °C")
    y.metric("Measured humidity", f"{humidity_from_dewpoint(s['temp'], s['dewp']):.0f}%")
    st.caption(f"{s.get('name', s['icaoId'])}, {s['km']:.0f} km away, reading at "
               f"{pd.to_datetime(s['obsTime'], unit='s'):%d %b %H:%M} UTC.")
else:
    st.info("No recent airport reading found near this place.")

st.subheader("Alerts for the next 7 days", anchor=False)
alerts = forecast_alerts(data["daily"])
for alert in alerts:
    st.warning(alert)
if not alerts:
    st.success("No alert threshold is crossed in this forecast.")
st.caption("Information only. For official warnings, check IMD or your national weather service.")
