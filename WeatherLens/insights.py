"""Precise place search, live conditions, nearest station and forecast alerts."""
import math

import requests
import streamlit as st

HEADERS = {"User-Agent": "WeatherLens-student-project/1.0"}


def _get(url, **params):
    response = requests.get(url, params=params, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl="1d", show_spinner=False)
def find_places(query):
    """OpenStreetMap search: finds localities and streets, not only cities."""
    rows = _get("https://nominatim.openstreetmap.org/search", q=query, format="jsonv2", limit=5)
    return [{"name": r["display_name"], "lat": float(r["lat"]), "lon": float(r["lon"])} for r in rows]


@st.cache_data(ttl="10m", show_spinner=False)
def conditions(lat, lon):
    weather = _get(
        "https://api.open-meteo.com/v1/forecast", latitude=lat, longitude=lon, timezone="auto",
        current="temperature_2m,relative_humidity_2m,dew_point_2m,pressure_msl,visibility,wind_speed_10m",
        hourly="temperature_2m,relative_humidity_2m,precipitation,precipitation_probability",
        daily="weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_gusts_10m_max,"
              "uv_index_max,sunrise,sunset")
    return weather


@st.cache_data(ttl="30m", show_spinner=False)
def air_quality(lat, lon):
    return _get("https://air-quality-api.open-meteo.com/v1/air-quality", latitude=lat,
                longitude=lon, current="us_aqi,pm2_5,pm10", timezone="auto")["current"]


def distance_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 12742 * math.asin(math.sqrt(a))


@st.cache_data(ttl="10m", show_spinner=False)
def nearest_station(lat, lon):
    """Closest airport reading from the last 2 hours, or None."""
    rows = _get("https://aviationweather.gov/api/data/metar", format="json", hours=2,
                bbox=f"{lat - 1},{lon - 1},{lat + 1},{lon + 1}")
    rows = [r for r in rows if r.get("temp") is not None and r.get("dewp") is not None]
    if not rows:
        return None
    best = min(rows, key=lambda r: (distance_km(lat, lon, r["lat"], r["lon"]), -r["obsTime"]))
    return {**best, "km": distance_km(lat, lon, best["lat"], best["lon"])}


RULES = [("temperature_2m_max", ">=", 40, "Heat", "°C"),
         ("temperature_2m_min", "<=", 5, "Cold", "°C"),
         ("precipitation_sum", ">=", 64.5, "Heavy rain", "mm"),
         ("wind_gusts_10m_max", ">=", 50, "Strong wind", "km/h"),
         ("uv_index_max", ">=", 8, "High UV", "")]


def forecast_alerts(daily):
    found = []
    for i, day in enumerate(daily.get("time", [])):
        for field, op, limit, label, unit in RULES:
            value = (daily.get(field) or [])
            value = value[i] if i < len(value) else None
            if value is not None and (value >= limit if op == ">=" else value <= limit):
                found.append(f"{day}: {label}, {value} {unit}".strip())
        code = (daily.get("weather_code") or [])
        if i < len(code) and code[i] is not None and code[i] >= 95:
            found.append(f"{day}: Thunderstorm expected")
    return found
