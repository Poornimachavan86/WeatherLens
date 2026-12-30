import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

from weather_service import WORLD_LOCATIONS, locations_for_region, search_locations


def page_header(title, subtitle, icon):
    st.title(title, icon=icon, anchor=False)
    st.caption(subtitle)


def get_selected_location():
    if "selected_weather_location" not in st.session_state:
        st.session_state.selected_weather_location = WORLD_LOCATIONS[0]
    return st.session_state.selected_weather_location


def _apply_location_selection():
    st.session_state.pop("weather_region_query", None)
    matches = st.session_state.get("weather_location_results", [])
    selected_index = st.session_state.get("global_weather_location_match_index")
    if isinstance(selected_index, int) and 0 <= selected_index < len(matches):
        st.session_state.selected_weather_location = matches[selected_index]


def location_option_label(location):
    name = location_label(location)
    return (
        f"{name} · {location['latitude']:.3f}, "
        f"{location['longitude']:.3f}"
    )


def render_location_search():
    """Render a global place search and keep its selected location in session."""

    with st.card(
        "Find a place",
        icon=":material/travel_explore:",
        caption="Search globally; choose the matching region and coordinates.",
        elevated=True,
    ):
        with st.form("global_weather_location_search", border=False):
            query_col, search_col = st.columns(
                [4, 1], vertical_alignment="bottom"
            )
            query = query_col.text_input(
                "City, town, or local place",
                placeholder="Try Tokyo, London, Hyderabad, or a smaller town",
                key="global_weather_location_query",
            )
            submitted = search_col.form_submit_button(
                "Search",
                type="primary",
                icon=":material/search:",
                width="stretch",
            )

    if submitted:
        st.session_state.pop("weather_region_query", None)
        search_failed = False
        try:
            with st.spinner("Finding matching places..."):
                st.session_state.weather_location_results = search_locations(query)
                st.session_state["global_weather_location_match_index"] = 0
                if locations_for_region(query):
                    st.session_state.weather_region_query = query.strip()
                else:
                    st.session_state.pop("weather_region_query", None)
                if st.session_state.weather_location_results:
                    st.session_state.selected_weather_location = (
                        st.session_state.weather_location_results[0]
                    )
        except (requests.RequestException, ValueError) as error:
            st.session_state.weather_location_results = []
            search_failed = True
            st.error(f"Location search failed: {error}")

        if not search_failed and not st.session_state.weather_location_results:
            st.warning("No matching places found. Try a more specific name.")

    matches = st.session_state.get("weather_location_results", [])
    if matches:
        labels = [location_option_label(place) for place in matches]
        st.selectbox(
            "Matching locations · changing this updates the forecast",
            options=range(len(matches)),
            format_func=lambda index: labels[index],
            key="global_weather_location_match_index",
            on_change=_apply_location_selection,
            width="stretch",
        )

    location = get_selected_location()
    if str(location.get("feature_code", "")).startswith(("PCL", "ADM")):
        st.warning("This is the centre of a whole country or region, not a city. "
                   "Search a city name, or use Exact place.")
    if matches:
        st.caption(
            f"Showing {location_label(location)} · local timezone "
            f"{location.get('timezone', 'provider local time')}."
        )
    return location


def location_label(location):
    parts = []
    for key in ("name", "admin2", "admin1", "country"):
        part = location.get(key)
        if part and part.casefold() not in {item.casefold() for item in parts}:
            parts.append(part)
    return ", ".join(parts)


def weather_icon(code):
    try:
        code = int(code)
    except (TypeError, ValueError):
        return ":material/cloud:"

    if code == 0:
        return ":material/wb_sunny:"
    if code in (1, 2):
        return ":material/partly_cloudy_day:"
    if code in (45, 48):
        return ":material/foggy:"
    if code in (51, 53, 55, 61, 63, 65, 80, 81, 82):
        return ":material/rainy:"
    if code in (71, 73, 75):
        return ":material/weather_snowy:"
    if code in (95, 96, 99):
        return ":material/thunderstorm:"
    return ":material/cloud:"


def format_temperature(value, unit):
    if value is None or pd.isna(value):
        return "—"
    temperature = float(value)
    if unit == "°F":
        temperature = temperature * 9 / 5 + 32
    return f"{temperature:.1f} {unit}"


def format_optional_number(value, decimals=0, suffix=""):
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):.{decimals}f}{suffix}"


def format_local_time(value):
    if not value:
        return "time unavailable"
    try:
        timestamp = pd.Timestamp(value)
    except (TypeError, ValueError):
        return str(value)
    return timestamp.strftime("%a, %b %d · %I:%M %p").replace(" 0", " ")


def compass_direction(degrees):
    if degrees is None or pd.isna(degrees):
        return "—"
    directions = (
        "N",
        "NNE",
        "NE",
        "ENE",
        "E",
        "ESE",
        "SE",
        "SSE",
        "S",
        "SSW",
        "SW",
        "WSW",
        "W",
        "WNW",
        "NW",
        "NNW",
    )
    return directions[round(float(degrees) / 22.5) % len(directions)]


def render_line_chart(frame, x_column, series, y_axis, alt, key):
    """Render a themed, interactive ECharts time series."""

    chart_data = frame[[x_column] + [column for column, _ in series]].dropna(
        subset=[x_column]
    )
    if chart_data.empty:
        st.info("There is not enough data to draw this chart.")
        return

    st.echarts_chart(
        {
            "dataset": {"source": chart_data},
            "animationDuration": 700,
            "animationEasing": "cubicOut",
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "cross"}},
            "legend": {"top": 4},
            "grid": {"left": 58, "right": 24, "top": 42, "bottom": 62},
            "xAxis": {"type": "time", "axisLabel": {"hideOverlap": True}},
            "yAxis": {"type": "value", "name": y_axis, "scale": True},
            "dataZoom": [
                {"type": "inside"},
                {"type": "slider", "height": 18, "bottom": 8},
            ],
            "series": [
                {
                    "type": "line",
                    "name": name,
                    "smooth": True,
                    "showSymbol": False,
                    "encode": {"x": x_column, "y": column},
                }
                for column, name in series
            ],
        },
        height=340,
        key=key,
        alt=alt,
    )


def coverage_frame(
    selected_location,
    forecasts=None,
    locations=None,
    include_selected=True,
):
    """Build map points from resolved forecast grid coordinates."""

    forecasts = forecasts or {}
    map_points = []
    map_locations = list(locations or WORLD_LOCATIONS)
    if include_selected:
        selected_coordinates = (
            float(selected_location["latitude"]),
            float(selected_location["longitude"]),
        )
        if not any(
            (
                float(item["latitude"]),
                float(item["longitude"]),
            )
            == selected_coordinates
            for item in map_locations
        ):
            map_locations.append(selected_location)

    for location in map_locations:
        label = location_label(location)
        is_selected = (
            include_selected
            and location.get("name") == selected_location.get("name")
            and location.get("country") == selected_location.get("country")
        )
        forecast = forecasts.get("selected") if is_selected else forecasts.get(label)

        current = forecast.get("current", {}) if forecast else {}
        latitude = (
            forecast.get("latitude", location["latitude"])
            if forecast
            else location["latitude"]
        )
        longitude = (
            forecast.get("longitude", location["longitude"])
            if forecast
            else location["longitude"]
        )
        temperature = current.get("temperature_2m")
        details = (
            f"{temperature:.1f} °C · "
            f"{current.get('relative_humidity_2m', '—')}% humidity"
            if isinstance(temperature, (int, float))
            else "Forecast unavailable"
        )
        map_points.append(
            {
                "name": label,
                "details": details,
                "latitude": float(latitude),
                "longitude": float(longitude),
                "color_r": 52 if not is_selected else 40,
                "color_g": 211 if not is_selected else 213,
                "color_b": 198 if not is_selected else 250,
                "radius_m": 18000 if not is_selected else 26000,
            }
        )

    return (
        pd.DataFrame(map_points)
        .drop_duplicates(subset=["latitude", "longitude"])
        .reset_index(drop=True)
    )


def render_weather_map(locations, height=360):
    if locations.empty:
        st.info("There are no weather locations to display.")
        return

    center_latitude = float(locations["latitude"].mean())
    center_longitude = float(locations["longitude"].mean())
    latitude_span = locations["latitude"].max() - locations["latitude"].min()
    longitude_span = locations["longitude"].max() - locations["longitude"].min()
    span = max(latitude_span, longitude_span)
    zoom = 4.5 if span < 20 else 3.2 if span < 60 else 1.5
    deck = pdk.Deck(
        map_style=None,
        initial_view_state=pdk.ViewState(
            latitude=center_latitude,
            longitude=center_longitude,
            zoom=zoom,
            pitch=0,
        ),
        layers=[
            pdk.Layer(
                "ScatterplotLayer",
                data=locations,
                get_position="[longitude, latitude]",
                get_fill_color="[color_r, color_g, color_b, 220]",
                get_radius="radius_m",
                radius_min_pixels=6,
                radius_max_pixels=24,
                pickable=True,
                auto_highlight=True,
            )
        ],
        tooltip={"text": "{name}\n{details}"},
    )
    st.pydeck_chart(
        deck,
        height=height,
        key="weatherlens_locations_map",
        alt="Interactive map of WeatherLens forecast locations; hover markers for details",
    )
