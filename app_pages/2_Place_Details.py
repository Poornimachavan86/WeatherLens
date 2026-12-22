import requests
import streamlit as st

from app_pages.shared import (
    compass_direction,
    format_optional_number,
    format_local_time,
    format_temperature,
    location_label,
    page_header,
    render_line_chart,
    render_location_search,
    weather_icon,
)
from weather_service import (
    daily_frame,
    fetch_forecast,
    fetch_historical_weather,
    hourly_frame,
    locations_for_region,
    weather_description,
)


page_header(
    "Place details",
    "A closer look at the current sky, the next week, and recent local weather history.",
    ":material/location_on:",
)
location = render_location_search()
region_query = st.session_state.get("weather_region_query")
regional_locations = locations_for_region(region_query) if region_query else []
if regional_locations:
    city_names = ", ".join(city["name"] for city in regional_locations)
    st.info(
        f"{region_query.title()} covers many climates, so a single forecast "
        f"would be misleading. Regional city snapshots are available for {city_names}."
    )
    st.page_link(
        "app_pages/1_Overview.py",
        label=f"View weather across {region_query.title()}",
        icon=":material/map:",
    )
    st.stop()

temperature_unit = st.segmented_control(
    "Temperature",
    ["°C", "°F"],
    default="°C",
    key="weatherlens_temperature_unit",
)

try:
    forecast = fetch_forecast(
        location["latitude"],
        location["longitude"],
        location.get("timezone", "auto"),
    )
except (requests.RequestException, ValueError) as error:
    st.error(f"Could not load weather for this location: {error}")
    st.stop()

current = forecast["current"]
grid_latitude = float(forecast.get("latitude", location["latitude"]))
grid_longitude = float(forecast.get("longitude", location["longitude"]))
timezone = forecast.get("timezone", location.get("timezone", "local time"))
with st.card(
    f"{location_label(location)} · current conditions",
    icon=weather_icon(current.get("weather_code")),
    caption=(
        f"{weather_description(current.get('weather_code'))} · "
        f"Local time {format_local_time(current.get('time'))} · {timezone}"
    ),
    elevated=True,
):
    metric_columns = st.columns(6)
    metric_columns[0].metric(
        "Temperature",
        format_temperature(current.get("temperature_2m"), temperature_unit),
        border=True,
    )
    metric_columns[1].metric(
        "Feels like",
        format_temperature(current.get("apparent_temperature"), temperature_unit),
        border=True,
    )
    metric_columns[2].metric(
        "Humidity",
        f"{current.get('relative_humidity_2m', '—')}%",
        border=True,
    )
    metric_columns[3].metric(
        "Wind",
        f"{current.get('wind_speed_10m', '—')} km/h "
        f"{compass_direction(current.get('wind_direction_10m'))}",
        border=True,
    )
    metric_columns[4].metric(
        "Wind gusts",
        f"{current.get('wind_gusts_10m', '—')} km/h",
        border=True,
    )
    metric_columns[5].metric(
        "Precipitation",
        f"{current.get('precipitation', '—')} mm",
        border=True,
    )

accuracy_col, timezone_col = st.columns([3, 2])
accuracy_col.caption(
    f"Forecast grid point: {grid_latitude:.3f}, {grid_longitude:.3f}"
)
with accuracy_col.popover("How precise is this location?"):
    st.write(
        "The place name comes from Open-Meteo geocoding. Forecasts are resolved "
        "to a weather-model grid cell near that place; they are not street-level "
        "sensor readings. Coordinates above are the provider's resolved grid point."
    )
timezone_col.caption(f"All chart times use {timezone}.")

hourly = hourly_frame(forecast)
with st.card(
    "72-hour forecast",
    icon=":material/timeline:",
    caption="Choose a variable and time window; hover or drag to inspect details.",
    elevated=True,
):
    control_columns = st.columns([2, 3])
    window = control_columns[0].pills(
        "Forecast window",
        ["24 hours", "72 hours"],
        default="72 hours",
        key="place_forecast_window",
    )
    measure = control_columns[1].pills(
        "Variable",
        [
            "Temperature",
            "Rain chance",
            "Rainfall",
            "Wind speed",
            "Humidity",
        ],
        default="Temperature",
        key="place_forecast_variable",
    )
    forecast_columns = {
        "Temperature": ("temperature_2m", temperature_unit),
        "Rain chance": ("precipitation_probability", "%"),
        "Rainfall": ("precipitation", "mm"),
        "Wind speed": ("wind_speed_10m", "km/h"),
        "Humidity": ("relative_humidity_2m", "%"),
    }
    forecast_column, forecast_unit = forecast_columns[measure]
    forecast_window = 24 if window == "24 hours" else 72
    chart_frame = hourly.head(forecast_window).copy()
    if measure == "Temperature" and temperature_unit == "°F":
        chart_frame[forecast_column] = (
            chart_frame[forecast_column] * 9 / 5 + 32
        )
    render_line_chart(
        chart_frame,
        "time",
        [(forecast_column, measure)],
        forecast_unit,
        f"{window} {measure.lower()} forecast for {location_label(location)}",
        "place_details_forecast",
    )

with st.card(
    "Seven-day outlook",
    icon=":material/calendar_month:",
    caption="Daily highs, lows, and precipitation probability.",
    elevated=True,
):
    days = daily_frame(forecast)
    day_columns = st.columns(len(days))
    for column, day in zip(day_columns, days.itertuples(index=False)):
        with column:
            with st.card(
                day.date.strftime("%a"),
                icon=weather_icon(day.weather_code),
                caption=day.date.strftime("%b %d"),
                border=False,
            ):
                st.metric(
                    "High",
                    format_temperature(day.temperature_2m_max, temperature_unit),
                )
                st.caption(
                    f"Low {format_temperature(day.temperature_2m_min, temperature_unit)}"
                )
                st.caption(
                    f"Rain {format_optional_number(day.precipitation_probability_max, suffix='%')} · "
                    f"{format_optional_number(day.precipitation_sum, 1, ' mm')}"
                )

st.markdown("### Historical context")
history_window = st.pills(
    "Historical window",
    [7, 30, 90, 365],
    format_func=lambda days: f"{days} days",
    default=30,
    key="place_history_window",
)
try:
    historical = fetch_historical_weather(
        location["latitude"],
        location["longitude"],
        location.get("timezone", "auto"),
        days=history_window,
    )
except (requests.RequestException, ValueError) as error:
    st.error(f"Could not load historical weather for this place: {error}")
else:
    history_frame = hourly_frame(historical)
    historical_measure = st.pills(
        "Historical variable",
        ["Temperature", "Rainfall", "Wind speed"],
        default="Temperature",
        key="place_historical_variable",
    )
    history_columns = {
        "Temperature": ("temperature_2m", temperature_unit),
        "Rainfall": ("precipitation", "mm"),
        "Wind speed": ("wind_speed_10m", "km/h"),
    }
    history_column, history_unit = history_columns[historical_measure]
    if historical_measure == "Temperature" and temperature_unit == "°F":
        history_frame[history_column] = (
            history_frame[history_column] * 9 / 5 + 32
        )
    with st.card(
        f"Recent historical archive · {history_window} days",
        icon=":material/history:",
        caption="Archive values may lag current conditions by several days.",
        elevated=True,
    ):
        render_line_chart(
            history_frame,
            "time",
            [(history_column, historical_measure)],
            history_unit,
            f"Historical {historical_measure.lower()} at {location_label(location)}",
            "place_details_archive_history",
        )

st.caption(
    "Sources: Open-Meteo forecasts and historical archive. Forecasts represent "
    "model-grid conditions, not exact street observations."
)
