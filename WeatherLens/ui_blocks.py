"""Shared visual blocks: location map, alerts, charts and audit panel."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

from audit import recent_events
from insights import conditions, forecast_alerts

SATELLITE = ("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/"
             "MapServer/tile/{z}/{y}/{x}")


def focus_map(lat, lon, name):
    """Map centred on the chosen place."""
    view = st.segmented_control("Map view", ["Street", "Satellite"], default="Street",
                                key="focus_view")
    figure = go.Figure(go.Scattermap(lat=[lat], lon=[lon], text=[name], mode="markers",
                                     marker={"size": 18, "color": "#ef4444"}))
    layers = [] if view != "Satellite" else [
        {"sourcetype": "raster", "source": [SATELLITE], "below": "traces",
         "sourceattribution": "Esri World Imagery"}]
    figure.update_layout(
        map={"style": "open-street-map", "center": {"lat": lat, "lon": lon}, "zoom": 13,
             "layers": layers},
        margin={"l": 0, "r": 0, "t": 0, "b": 0}, height=380, uirevision=f"{lat},{lon}")
    st.plotly_chart(figure, width="stretch", key=f"map_{lat}_{lon}_{view}")


def alert_panel(daily, place):
    alerts = forecast_alerts(daily)
    key = f"{place}|{alerts}"
    if alerts and st.session_state.get("alert_seen") != key:
        st.toast(f"{len(alerts)} weather alert(s) for {place}. First: {alerts[0]}", icon="⚠️")
        st.session_state.alert_seen = key
    for alert in alerts[:4]:
        st.warning(alert, icon="⚠️")
    if not alerts:
        st.success("No alert threshold is crossed in the next 7 days.")


def dashboard(lat, lon, place):
    try:
        data = conditions(lat, lon)
        hourly = pd.DataFrame(data["hourly"]).head(48)
        daily = pd.DataFrame(data["daily"])
    except (requests.RequestException, ValueError, KeyError):
        st.info("Live analytics are unavailable right now.")
        return
    st.subheader(f"Weather outlook: {place}", anchor=False)
    alert_panel(data["daily"], place)
    link, rain, week = st.tabs(["Temperature and humidity", "Rain chance", "7-day range"])
    with link:
        figure = go.Figure([
            go.Scatter(x=hourly["time"], y=hourly["temperature_2m"], name="Temperature °C"),
            go.Scatter(x=hourly["time"], y=hourly["relative_humidity_2m"], name="Humidity %",
                       yaxis="y2", line={"dash": "dot"})])
        figure.update_layout(yaxis2={"overlaying": "y", "side": "right", "range": [0, 100]},
                             hovermode="x unified", legend={"orientation": "h"})
        st.plotly_chart(figure, width="stretch")
        st.caption("Humidity is relative: with the same moisture, it usually falls as the "
                   "air warms and rises as it cools.")
    with rain:
        if "precipitation_probability" in hourly:
            st.plotly_chart(px.bar(hourly, x="time", y="precipitation_probability",
                                   labels={"precipitation_probability": "Chance of rain %"}),
                            width="stretch")
    with week:
        span = daily["temperature_2m_max"] - daily["temperature_2m_min"]
        figure = go.Figure(go.Bar(x=daily["time"], y=span, base=daily["temperature_2m_min"],
                                  marker={"color": daily["temperature_2m_max"],
                                          "colorscale": "Turbo"},
                                  customdata=daily["temperature_2m_max"],
                                  hovertemplate="Low %{base} °C, high %{customdata} °C"))
        figure.update_layout(yaxis_title="°C")
        st.plotly_chart(figure, width="stretch")
    st.download_button("Download hourly CSV", hourly.to_csv(index=False),
                       "weather_outlook.csv", "text/csv", key="outlook_csv")


def audit_panel():
    st.subheader("Audit log", anchor=False)
    events, source = recent_events()
    if source == "local":
        st.caption("Saved on this server only (temporary). Run database/audit_setup.sql "
                   "to keep the log in the database.")
    if not events:
        st.info("No events yet. Sign out and sign in again to record one.")
        return
    frame = pd.DataFrame(events)
    st.dataframe(frame, hide_index=True, width="stretch")
    st.download_button("Download audit CSV", frame.to_csv(index=False), "audit_log.csv",
                       "text/csv", key="audit_csv")
