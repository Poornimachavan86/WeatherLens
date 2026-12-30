import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from insights import conditions, find_places

CITIES = ["Hyderabad", "Mumbai", "Delhi", "Chennai", "Bengaluru", "Kolkata", "Pune", "Jaipur",
          "Shimla", "Guwahati", "Seoul", "Tokyo", "London", "New York", "Dubai", "Singapore",
          "Sydney", "Cairo", "Moscow", "Sao Paulo"]

st.title("Compare places", anchor=False)
chosen = st.multiselect("Indian and world places (type to add any other)", CITIES,
                        ["Hyderabad", "Delhi", "Seoul", "London"], max_selections=6,
                        accept_new_options=True)
if not chosen:
    st.info("Choose at least one place.")
    st.stop()

hourly, daily = [], []
for city in chosen:
    try:
        place = find_places(city)[0]
        data = conditions(place["lat"], place["lon"])
    except (requests.RequestException, ValueError, KeyError, IndexError):
        st.warning(f"Could not load {city}.")
        continue
    hourly.append(pd.DataFrame(data["hourly"]).assign(place=city))
    daily.append(pd.DataFrame(data["daily"]).assign(place=city))
if not hourly:
    st.stop()
h, d = pd.concat(hourly), pd.concat(daily)
names = {"temperature_2m": "Temperature °C", "relative_humidity_2m": "Humidity %",
         "precipitation_sum": "Rain mm", "temperature_2m_max": "Daily high °C"}


def show(figure):
    st.plotly_chart(figure, width="stretch")


st.download_button("Download comparison CSV", h.to_csv(index=False), "comparison.csv", "text/csv")
trend, humid, rain, heat, relation = st.tabs(
    ["Temperature", "Humidity", "Rain", "Heatmap", "Temperature and humidity"])
with trend:
    show(px.line(h, x="time", y="temperature_2m", color="place", labels=names))
    st.caption("Times are local to each place.")
with humid:
    show(px.line(h, x="time", y="relative_humidity_2m", color="place", labels=names))
with rain:
    show(px.bar(d, x="time", y="precipitation_sum", color="place", barmode="group", labels=names))
with heat:
    show(px.imshow(d.pivot(index="place", columns="time", values="temperature_2m_max"),
                   text_auto=".0f", aspect="auto", color_continuous_scale="RdYlBu_r",
                   labels={"color": "High °C"}))
with relation:
    show(px.scatter(h, x="temperature_2m", y="relative_humidity_2m", color="place",
                    labels=names, opacity=0.6))
