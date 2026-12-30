from datetime import date, timedelta
import math

import pandas as pd
import requests
import streamlit as st


FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

FEATURED_LOCATIONS = [
    {
        "name": "Hyderabad",
        "country": "India",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "timezone": "Asia/Kolkata",
    },
    {
        "name": "Mumbai",
        "country": "India",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "timezone": "Asia/Kolkata",
    },
    {
        "name": "Delhi",
        "country": "India",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "timezone": "Asia/Kolkata",
    },
    {
        "name": "Chennai",
        "country": "India",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "timezone": "Asia/Kolkata",
    },
]

WORLD_LOCATIONS = [
    {
        "name": "New York",
        "country": "United States",
        "latitude": 40.7128,
        "longitude": -74.0060,
        "timezone": "America/New_York",
    },
    {
        "name": "London",
        "country": "United Kingdom",
        "latitude": 51.5072,
        "longitude": -0.1276,
        "timezone": "Europe/London",
    },
    {
        "name": "Cairo",
        "country": "Egypt",
        "latitude": 30.0444,
        "longitude": 31.2357,
        "timezone": "Africa/Cairo",
    },
    {
        "name": "Nairobi",
        "country": "Kenya",
        "latitude": -1.2921,
        "longitude": 36.8219,
        "timezone": "Africa/Nairobi",
    },
    {
        "name": "Mumbai",
        "country": "India",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "timezone": "Asia/Kolkata",
    },
    {
        "name": "Tokyo",
        "country": "Japan",
        "latitude": 35.6762,
        "longitude": 139.6503,
        "timezone": "Asia/Tokyo",
    },
    {
        "name": "Sao Paulo",
        "country": "Brazil",
        "latitude": -23.5505,
        "longitude": -46.6333,
        "timezone": "America/Sao_Paulo",
    },
    {
        "name": "Sydney",
        "country": "Australia",
        "latitude": -33.8688,
        "longitude": 151.2093,
        "timezone": "Australia/Sydney",
    },
]

REGIONAL_LOCATIONS = {
    "africa": [
        WORLD_LOCATIONS[2],
        {
            "name": "Lagos",
            "country": "Nigeria",
            "latitude": 6.5244,
            "longitude": 3.3792,
            "timezone": "Africa/Lagos",
        },
        WORLD_LOCATIONS[3],
        {
            "name": "Cape Town",
            "country": "South Africa",
            "latitude": -33.9249,
            "longitude": 18.4241,
            "timezone": "Africa/Johannesburg",
        },
    ],
    "asia": [
        WORLD_LOCATIONS[4],
        WORLD_LOCATIONS[5],
        {
            "name": "Singapore",
            "country": "Singapore",
            "latitude": 1.3521,
            "longitude": 103.8198,
            "timezone": "Asia/Singapore",
        },
        {
            "name": "Seoul",
            "country": "South Korea",
            "latitude": 37.5665,
            "longitude": 126.9780,
            "timezone": "Asia/Seoul",
        },
    ],
    "europe": [
        WORLD_LOCATIONS[1],
        {
            "name": "Paris",
            "country": "France",
            "latitude": 48.8566,
            "longitude": 2.3522,
            "timezone": "Europe/Paris",
        },
        {
            "name": "Berlin",
            "country": "Germany",
            "latitude": 52.5200,
            "longitude": 13.4050,
            "timezone": "Europe/Berlin",
        },
        {
            "name": "Madrid",
            "country": "Spain",
            "latitude": 40.4168,
            "longitude": -3.7038,
            "timezone": "Europe/Madrid",
        },
    ],
    "north america": [
        WORLD_LOCATIONS[0],
        {
            "name": "Toronto",
            "country": "Canada",
            "latitude": 43.6532,
            "longitude": -79.3832,
            "timezone": "America/Toronto",
        },
        {
            "name": "Mexico City",
            "country": "Mexico",
            "latitude": 19.4326,
            "longitude": -99.1332,
            "timezone": "America/Mexico_City",
        },
        {
            "name": "Los Angeles",
            "country": "United States",
            "latitude": 34.0522,
            "longitude": -118.2437,
            "timezone": "America/Los_Angeles",
        },
    ],
    "south america": [
        WORLD_LOCATIONS[6],
        {
            "name": "Buenos Aires",
            "country": "Argentina",
            "latitude": -34.6037,
            "longitude": -58.3816,
            "timezone": "America/Argentina/Buenos_Aires",
        },
        {
            "name": "Lima",
            "country": "Peru",
            "latitude": -12.0464,
            "longitude": -77.0428,
            "timezone": "America/Lima",
        },
        {
            "name": "Bogota",
            "country": "Colombia",
            "latitude": 4.7110,
            "longitude": -74.0721,
            "timezone": "America/Bogota",
        },
    ],
    "oceania": [
        WORLD_LOCATIONS[7],
        {
            "name": "Melbourne",
            "country": "Australia",
            "latitude": -37.8136,
            "longitude": 144.9631,
            "timezone": "Australia/Melbourne",
        },
        {
            "name": "Auckland",
            "country": "New Zealand",
            "latitude": -36.8509,
            "longitude": 174.7645,
            "timezone": "Pacific/Auckland",
        },
        {
            "name": "Suva",
            "country": "Fiji",
            "latitude": -18.1248,
            "longitude": 178.4501,
            "timezone": "Pacific/Fiji",
        },
    ],
}

FORECAST_MODELS = [
    ("ECMWF IFS", "ecmwf_ifs"),
    ("NOAA GFS Global", "ncep_gfs_global"),
]


def locations_for_region(name):
    """Return representative city forecast points for a searched continent."""

    if not isinstance(name, str):
        return []
    return list(REGIONAL_LOCATIONS.get(name.strip().casefold(), []))


HOURLY_FIELDS = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation_probability",
    "precipitation",
    "wind_speed_10m",
]

DAILY_FIELDS = [
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "precipitation_probability_max",
    "sunrise",
    "sunset",
]
REQUIRED_DAILY_FIELDS = (
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "precipitation_probability_max",
)
HISTORICAL_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
)

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Freezing fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Rain showers",
    81: "Moderate rain showers",
    82: "Heavy rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Severe thunderstorm with hail",
}


def _request_json(url, params, timeout=30):
    response = requests.get(url, params=params, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Weather provider returned an invalid response.")
    return payload


@st.cache_data(ttl="30m", show_spinner=False)
def search_locations(query):
    """Search the global Open-Meteo geocoder for matching places."""

    if not isinstance(query, str):
        raise ValueError("Search text must be a string.")
    query = query.strip()
    if len(query) < 2:
        return []
    if len(query) > 100:
        raise ValueError("Search text must be 100 characters or fewer.")

    payload = _request_json(
        GEOCODING_URL,
        {
            "name": query,
            "count": 10,
            "language": "en",
            "format": "json",
        },
    )

    matches = []
    for result in payload.get("results", []):
        matches.append(
            {
                "name": result["name"],
                "country": result.get("country", ""),
                "country_code": result.get("country_code", ""),
                "admin1": result.get("admin1", ""),
                "admin2": result.get("admin2", ""),
                "latitude": float(result["latitude"]),
                "longitude": float(result["longitude"]),
                "timezone": result.get("timezone", "auto"),
                "population": result.get("population"),
                "elevation": result.get("elevation"),
                "geoname_id": result.get("id"),
                "feature_code": result.get("feature_code", ""),
            }
        )
    return matches


def _validated_coordinates(latitude, longitude):
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError) as error:
        raise ValueError("Latitude and longitude must be numeric.") from error

    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        raise ValueError("Latitude or longitude is outside the valid range.")
    return latitude, longitude


@st.cache_data(ttl="5m", show_spinner=False)
def fetch_forecast(latitude, longitude, timezone="auto"):
    """Fetch current conditions and a seven-day general forecast."""

    latitude, longitude = _validated_coordinates(latitude, longitude)

    payload = _request_json(
        FORECAST_URL,
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "precipitation,weather_code,wind_speed_10m,wind_direction_10m,"
                "wind_gusts_10m"
            ),
            "hourly": ",".join(HOURLY_FIELDS),
            "daily": ",".join(DAILY_FIELDS),
            "forecast_days": 7,
            "timezone": timezone,
            "wind_speed_unit": "kmh",
        },
    )
    hourly = payload.get("hourly")
    daily = payload.get("daily")
    if (
        not payload.get("current")
        or not isinstance(hourly, dict)
        or not hourly.get("time")
        or not isinstance(daily, dict)
        or not daily.get("time")
    ):
        raise ValueError("Weather provider returned incomplete forecast data.")
    missing_hourly = [
        field for field in HOURLY_FIELDS if field not in hourly
    ]
    if missing_hourly:
        raise ValueError(
            "Weather provider omitted forecast fields: "
            + ", ".join(missing_hourly)
        )
    hourly_frame(payload)
    daily_frame(payload)
    return payload


@st.cache_data(ttl="30m", show_spinner=False)
def fetch_model_forecast(latitude, longitude, model_id, timezone="auto"):
    """Fetch a model-specific hourly forecast for model comparison."""

    latitude, longitude = _validated_coordinates(latitude, longitude)
    payload = _request_json(
        FORECAST_URL,
        {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": (
                "temperature_2m,precipitation_probability,"
                "precipitation,wind_speed_10m"
            ),
            "models": model_id,
            "forecast_days": 7,
            "timezone": timezone,
            "wind_speed_unit": "kmh",
        },
    )
    hourly = payload.get("hourly")
    if (
        not isinstance(hourly, dict)
        or not hourly.get("time")
        or "temperature_2m" not in hourly
    ):
        raise ValueError(f"{model_id} returned no hourly forecast data.")
    hourly_frame(payload)
    return payload


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_historical_weather(latitude, longitude, timezone="auto", days=30):
    """Fetch a recent ERA5 archive window, which may lag current conditions."""

    latitude, longitude = _validated_coordinates(latitude, longitude)
    if not isinstance(days, int) or days not in (7, 30, 90, 365):
        raise ValueError("Historical window must be 7, 30, 90, or 365 days.")
    end_date = date.today() - timedelta(days=5)
    start_date = end_date - timedelta(days=days - 1)
    payload = _request_json(
        ARCHIVE_URL,
        {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "hourly": ",".join(HISTORICAL_FIELDS),
            "timezone": timezone,
            "wind_speed_unit": "kmh",
        },
        timeout=60,
    )
    hourly = payload.get("hourly")
    if (
        not isinstance(hourly, dict)
        or not hourly.get("time")
        or any(field not in hourly for field in HISTORICAL_FIELDS)
    ):
        raise ValueError("Historical weather data is not available for this place.")
    hourly_frame(payload)
    return payload


def hourly_frame(payload):
    """Convert provider hourly arrays into a validated dataframe."""

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict) or not hourly.get("time"):
        raise ValueError("Hourly weather data is missing.")

    timestamps = hourly["time"]
    columns = {"time": pd.to_datetime(timestamps)}
    for field in HOURLY_FIELDS:
        values = hourly.get(field)
        if values is not None:
            if len(values) != len(timestamps):
                raise ValueError(f"Hourly values for {field} are incomplete.")
            columns[field] = values

    return pd.DataFrame(columns)


def daily_frame(payload):
    """Convert provider daily arrays into a validated dataframe."""

    daily = payload.get("daily")
    if not isinstance(daily, dict) or not daily.get("time"):
        raise ValueError("Daily weather data is missing.")

    timestamps = daily["time"]
    missing_fields = [
        field for field in REQUIRED_DAILY_FIELDS if field not in daily
    ]
    if missing_fields:
        raise ValueError(
            "Daily weather data is missing required fields: "
            + ", ".join(missing_fields)
        )
    columns = {"date": pd.to_datetime(timestamps)}
    for field in DAILY_FIELDS:
        values = daily.get(field)
        if values is not None:
            if len(values) != len(timestamps):
                raise ValueError(f"Daily values for {field} are incomplete.")
            columns[field] = values

    return pd.DataFrame(columns)


def weather_description(code):
    """Map a WMO weather code to a concise human-readable condition."""

    if code is None:
        return "Condition unavailable"
    try:
        return WEATHER_CODES.get(int(code), "Variable conditions")
    except (TypeError, ValueError):
        return "Condition unavailable"
