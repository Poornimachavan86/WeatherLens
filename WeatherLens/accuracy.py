"""Compare Open-Meteo estimates with measured airport (METAR) readings."""
import math

import pandas as pd
import requests
import streamlit as st

STATIONS = {  # city: (ICAO code, airport latitude, longitude)
    "Hyderabad": ("VOHS", 17.240, 78.429),
    "Mumbai": ("VABB", 19.089, 72.868),
    "Delhi": ("VIDP", 28.566, 77.103),
    "Chennai": ("VOMM", 12.994, 80.171),
    "Bengaluru": ("VOBL", 13.198, 77.706),
    "Kolkata": ("VECC", 22.655, 88.447),
    "Seoul": ("RKSS", 37.558, 126.791),
    "London": ("EGLL", 51.470, -0.454),
    "New York": ("KJFK", 40.640, -73.779),
    "Singapore": ("WSSS", 1.359, 103.989),
}
TEMP_TOL, RH_TOL = 2.0, 10.0


def humidity_from_dewpoint(temp, dew):
    """Relative humidity (%) by the Magnus formula."""
    gamma = lambda t: 17.625 * t / (243.04 + t)
    return min(100.0, 100 * math.exp(gamma(dew) - gamma(temp)))


def observations_frame(records):
    rows = [
        {"time": pd.to_datetime(r["obsTime"], unit="s"), "station_temp": float(r["temp"]),
         "station_rh": humidity_from_dewpoint(float(r["temp"]), float(r["dewp"]))}
        for r in records
        if r.get("temp") is not None and r.get("dewp") is not None and r.get("obsTime") is not None
    ]
    return pd.DataFrame(rows, columns=["time", "station_temp", "station_rh"]).sort_values("time")


def compare(observed, model):
    """Pair each model hour with the closest reading within 30 minutes."""
    if observed.empty or model.empty:
        return pd.DataFrame()
    left = model.astype({"time": "datetime64[ns]"}).sort_values("time")
    right = observed.astype({"time": "datetime64[ns]"})
    merged = pd.merge_asof(left, right, on="time", direction="nearest",
                           tolerance=pd.Timedelta("30min"))
    return merged.dropna()


def score(pairs):
    t = (pairs["model_temp"] - pairs["station_temp"]).abs()
    h = (pairs["model_rh"] - pairs["station_rh"]).abs()
    return {"samples": len(pairs), "temp_mae": t.mean(), "rh_mae": h.mean(),
            "temp_hit": 100 * (t <= TEMP_TOL).mean(), "rh_hit": 100 * (h <= RH_TOL).mean()}


@st.cache_data(ttl="10m", show_spinner=False)
def load_comparison(city):
    code, lat, lon = STATIONS[city]
    obs = requests.get("https://aviationweather.gov/api/data/metar",
                       params={"ids": code, "format": "json", "hours": 24}, timeout=30)
    obs.raise_for_status()
    res = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": lat, "longitude": lon, "timezone": "UTC", "past_days": 1,
        "forecast_days": 1, "hourly": "temperature_2m,relative_humidity_2m"}, timeout=30)
    res.raise_for_status()
    hourly = res.json()["hourly"]
    model = pd.DataFrame({"time": pd.to_datetime(hourly["time"]),
                          "model_temp": hourly["temperature_2m"],
                          "model_rh": hourly["relative_humidity_2m"]})
    return compare(observations_frame(obs.json()), model)
