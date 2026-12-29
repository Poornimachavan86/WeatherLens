import requests
import streamlit as st

from app_pages.shared import (
    coverage_frame,
    compass_direction,
    format_optional_number,
    format_temperature,
    format_local_time,
    location_label,
    page_header,
    render_line_chart,
    render_location_search,
    render_weather_map,
    weather_icon,
)
from weather_service import (
    WORLD_LOCATIONS,
    daily_frame,
    fetch_forecast,
    hourly_frame,
    locations_for_region,
    weather_description,
)


def _select_city(city):
    st.session_state.selected_weather_location = city
    st.session_state.global_weather_location_query = city["name"]
    st.session_state.weather_location_results = []
    st.session_state.global_weather_location_match_index = 0
    st.session_state.pop("weather_region_query", None)
    st.switch_page("app_pages/2_Place_Details.py")


page_header(
    "Weather, with a clearer point of view",
    "Live weather around the world, local forecasts, and useful regional comparisons.",
    ":material/partly_cloudy_day:",
)

location = render_location_search()
toolbar = st.columns([1, 5], vertical_alignment="center")
temperature_unit = toolbar[0].segmented_control(
    "Temperature",
    ["°C", "°F"],
    default="°C",
    key="weatherlens_temperature_unit",
)
if toolbar[1].button(
    "Refresh weather",
    icon=":material/refresh:",
    key="refresh_overview_weather",
):
    fetch_forecast.clear()
    st.rerun()

region_name = st.session_state.get("weather_region_query")
regional_locations = locations_for_region(region_name) if region_name else []
display_locations = regional_locations or WORLD_LOCATIONS
forecast_results = {}
forecast_errors = {}
for city in display_locations:
    city_label = location_label(city)
    try:
        forecast_results[city_label] = fetch_forecast(
            city["latitude"], city["longitude"], city["timezone"]
        )
    except (requests.RequestException, ValueError) as error:
        forecast_errors[city_label] = error

if regional_locations:
    st.markdown(f"### Weather across {region_name.title()}")
    st.caption(
        "Regional city snapshots — conditions vary across this large area. "
        "These forecasts represent the cities shown, not the entire continent."
    )
    available_forecasts = {
        label: forecast
        for label, forecast in forecast_results.items()
        if forecast
    }
    if available_forecasts:
        for start in range(0, len(regional_locations), 4):
            city_columns = st.columns(4, gap="medium")
            for column, city in zip(
                city_columns, regional_locations[start : start + 4]
            ):
                label = location_label(city)
                forecast = forecast_results.get(label)
                with column:
                    with st.card(
                        city["name"],
                        icon=weather_icon(
                            forecast.get("current", {}).get("weather_code")
                            if forecast
                            else None
                        ),
                        caption=city["country"],
                        elevated=True,
                    ):
                        if forecast:
                            current = forecast["current"]
                            st.metric(
                                "Now",
                                format_temperature(
                                    current.get("temperature_2m"), temperature_unit
                                ),
                            )
                            st.caption(weather_description(current.get("weather_code")))
                            today = daily_frame(forecast).iloc[0]
                            st.caption(
                                f"Today {format_temperature(today['temperature_2m_min'], temperature_unit)}"
                                f" – {format_temperature(today['temperature_2m_max'], temperature_unit)}"
                            )
                        else:
                            st.warning(
                                f"Live data unavailable: {forecast_errors[label]}"
                            )
                        st.button(
                            "Explore city",
                            key=f"regional_city_{city['name'].lower().replace(' ', '_')}",
                            icon=":material/arrow_forward:",
                            width="stretch",
                            disabled=not forecast,
                            on_click=_select_city,
                            args=(city,),
                        )

        region_daily = None
        region_series = []
        for label, forecast in available_forecasts.items():
            city_daily = daily_frame(forecast)[
                ["date", "temperature_2m_max"]
            ].rename(columns={"temperature_2m_max": label})
            region_daily = (
                city_daily
                if region_daily is None
                else region_daily.merge(city_daily, on="date", how="outer")
            )
            region_series.append((label, label))

        if region_daily is not None:
            if temperature_unit == "°F":
                for column, _ in region_series:
                    region_daily[column] = region_daily[column] * 9 / 5 + 32
            with st.card(
                f"Seven-day high temperatures · {region_name.title()}",
                icon=":material/ssid_chart:",
                caption=f"Daily city forecasts in {temperature_unit}; select or zoom the chart to compare.",
                elevated=True,
            ):
                render_line_chart(
                    region_daily,
                    "date",
                    region_series,
                    temperature_unit,
                    f"Seven-day high temperature comparison across {region_name}",
                    "overview_region_temperature_comparison",
                )

        with st.card(
            f"{region_name.title()} city map",
            icon=":material/map:",
            caption="Hover over a city marker to see its current forecast.",
            elevated=True,
        ):
            render_weather_map(
                coverage_frame(
                    location,
                    forecast_results,
                    locations=regional_locations,
                    include_selected=False,
                )
            )
    else:
        st.error(f"Live regional forecasts are unavailable: {forecast_errors}")
else:
    selected_label = next(
        (
            location_label(city)
            for city in WORLD_LOCATIONS
            if city["name"].casefold() == location.get("name", "").casefold()
            and city["country"].casefold()
            == location.get("country", "").casefold()
        ),
        None,
    )
    selected_forecast = forecast_results.get(selected_label) if selected_label else None
    if selected_forecast is None:
        try:
            selected_forecast = fetch_forecast(
                location["latitude"],
                location["longitude"],
                location.get("timezone", "auto"),
            )
        except (requests.RequestException, ValueError) as error:
            selected_forecast = None
            st.error(
                f"Could not load live weather for {location_label(location)}: {error}"
            )

    if selected_forecast:
        current = selected_forecast["current"]
        timezone = selected_forecast.get(
            "timezone", location.get("timezone", "local time")
        )
        with st.card(
            f"{location_label(location)} · right now",
            icon=weather_icon(current.get("weather_code")),
            caption=(
                f"{weather_description(current.get('weather_code'))} · "
                f"Local time {format_local_time(current.get('time'))} · {timezone}"
            ),
            elevated=True,
        ):
            st.metric(
                "Temperature",
                format_temperature(current.get("temperature_2m"), temperature_unit),
                border=True,
            )
            metric_columns = st.columns(5)
            metric_columns[0].metric(
                "Feels like",
                format_temperature(
                    current.get("apparent_temperature"), temperature_unit
                ),
                border=True,
            )
            humidity = current.get("relative_humidity_2m")
            humidity_valid = isinstance(humidity, (int, float)) and 0 <= humidity <= 100
            metric_columns[1].metric(
                "Relative humidity",
                f"{humidity:.0f}%" if humidity_valid else "Unavailable",
                border=True,
                help="Relative humidity is the percentage of moisture in the air compared with the maximum possible at the same temperature. It can be high even when the air temperature is below 0°C.",
            )
            metric_columns[2].metric(
                "Wind",
                f"{current.get('wind_speed_10m', '—')} km/h "
                f"{compass_direction(current.get('wind_direction_10m'))}",
                border=True,
            )
            metric_columns[3].metric(
                "Wind gusts",
                f"{current.get('wind_gusts_10m', '—')} km/h",
                border=True,
            )
            metric_columns[4].metric(
                "Rain now",
                f"{current.get('precipitation', '—')} mm",
                border=True,
            )
        st.caption(
            "Data source: Open-Meteo forecast model · Current-condition timestamp is shown above. "
            "Relative humidity is not a temperature reading and is not expected to fall when temperature is below 0°C."
        )
        st.caption(
            f"Forecast grid point: {float(selected_forecast.get('latitude', location['latitude'])):.3f}, "
            f"{float(selected_forecast.get('longitude', location['longitude'])):.3f}. "
            "Grid-based forecast, not a street-level sensor."
        )

        chart_column, map_column = st.columns([1.2, 1], gap="large")
        with chart_column:
            with st.card(
                "Next 24 hours",
                icon=":material/timeline:",
                caption=f"Hourly temperature · {temperature_unit}",
                elevated=True,
            ):
                hourly = hourly_frame(selected_forecast).head(24).copy()
                if temperature_unit == "°F":
                    hourly["temperature_2m"] = (
                        hourly["temperature_2m"] * 9 / 5 + 32
                    )
                render_line_chart(
                    hourly,
                    "time",
                    [("temperature_2m", "Temperature")],
                    temperature_unit,
                    f"Next 24-hour temperature trend for {location_label(location)}",
                    "overview_selected_location_temperature",
                )
        with map_column:
            with st.card(
                "Weather around the world",
                icon=":material/map:",
                caption="Explore live forecasts for representative cities on every inhabited continent.",
                elevated=True,
            ):
                map_forecasts = dict(forecast_results)
                map_forecasts["selected"] = selected_forecast
                render_weather_map(coverage_frame(location, map_forecasts))
    else:
        with st.card(
            "Weather unavailable",
            icon=":material/cloud_off:",
            elevated=True,
        ):
            st.info("Try refreshing or choose another location.")

    if selected_forecast:
        with st.card(
            "The week ahead",
            icon=":material/calendar_month:",
            caption="Seven-day outlook · daily high, low, and precipitation",
            elevated=True,
        ):
            days = daily_frame(selected_forecast)
            day_columns = st.columns(len(days))
            for column, day in zip(day_columns, days.itertuples(index=False)):
                with column:
                    day_name = day.date.strftime("%a")
                    with st.card(
                        day_name,
                        icon=weather_icon(day.weather_code),
                        caption=f"{day.date.strftime('%b')} {day.date.day}",
                        border=False,
                    ):
                        st.metric(
                            "High",
                            format_temperature(
                                day.temperature_2m_max, temperature_unit
                            ),
                        )
                        st.caption(
                            f"Low {format_temperature(day.temperature_2m_min, temperature_unit)}"
                        )
                        st.caption(
                            f"Rain {format_optional_number(day.precipitation_probability_max, suffix='%')} · "
                            f"{format_optional_number(day.precipitation_sum, 1, ' mm')}"
                        )

    st.markdown("### Around the world")
    st.caption(
        "A live snapshot from representative cities—not a complete global observation network."
    )
    for start in range(0, len(WORLD_LOCATIONS), 4):
        city_columns = st.columns(4, gap="medium")
        for column, city in zip(city_columns, WORLD_LOCATIONS[start : start + 4]):
            label = location_label(city)
            forecast = forecast_results.get(label)
            with column:
                with st.card(
                    city["name"],
                    icon=weather_icon(
                        forecast.get("current", {}).get("weather_code")
                        if forecast
                        else None
                    ),
                    caption=city["country"],
                    elevated=True,
                ):
                    if forecast:
                        current = forecast["current"]
                        st.metric(
                            "Temperature",
                            format_temperature(
                                current.get("temperature_2m"), temperature_unit
                            ),
                        )
                        st.caption(weather_description(current.get("weather_code")))
                        st.caption(
                            f"Humidity {current.get('relative_humidity_2m', '—')}% · "
                            f"Wind {current.get('wind_speed_10m', '—')} km/h"
                        )
                    else:
                        st.warning(f"Live data unavailable: {forecast_errors[label]}")
                    st.button(
                        "Explore city",
                        key=f"overview_city_{city['name'].lower().replace(' ', '_')}",
                        icon=":material/arrow_forward:",
                        width="stretch",
                        disabled=not forecast,
                        on_click=_select_city,
                        args=(city,),
                    )

st.caption(
    "Live forecasts: Open-Meteo · Forecast values describe model grid cells, "
    "not exact street conditions. WeatherLens does not issue official warnings."
)
