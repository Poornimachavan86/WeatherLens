from ui_blocks import dashboard
from app_pages.shared import get_selected_location, location_label
import requests
import streamlit as st

from admin_auth import current_admin_session
from app_pages.shared import (
    location_label,
    page_header,
    render_location_search,
)
from dashboard_utils import load_processed_csv
from weather_service import fetch_forecast


admin_session = current_admin_session()
if not admin_session:
    st.error("Alerts and intelligence are available only to an authenticated Admin.")
    st.page_link(
        "app_pages/6_Admin_Login.py",
        label="Go to Admin sign-in",
        icon=":material/login:",
    )
    st.stop()

page_header(
    "Alerts & intelligence",
    "Private analysis of seasonal departures, saved alerts, and threshold checks.",
    ":material/warning:",
)
with st.popover("How unusual-weather signals work"):
    st.markdown(
        """
        WeatherLens compares available values with a seasonal historical
        reference using percentile and z-score signals. These are project
        analytics based on reanalysis, **not official severe-weather warnings**.
        For safety decisions, refer to IMD or your national weather service.
        """
    )

location = render_location_search()
with st.card(
    "Check your own thresholds",
    icon=":material/tune:",
    caption="A one-session forecast check; it does not save rules or send notifications.",
    elevated=True,
):
    with st.form("weather_threshold_form"):
        temperature_limit = st.number_input(
            "High-temperature threshold (°C)",
            min_value=-50.0,
            max_value=60.0,
            value=40.0,
            step=1.0,
        )
        rainfall_limit = st.number_input(
            "Daily rainfall threshold (mm)",
            min_value=0.0,
            max_value=1000.0,
            value=50.0,
            step=5.0,
        )
        wind_limit = st.number_input(
            "Wind-speed threshold (km/h)",
            min_value=0.0,
            max_value=300.0,
            value=40.0,
            step=5.0,
        )
        evaluate = st.form_submit_button(
            "Evaluate next 72 hours",
            type="primary",
            icon=":material/search:",
        )

    if evaluate:
        st.session_state.weather_thresholds = {
            "temperature": temperature_limit,
            "rainfall": rainfall_limit,
            "wind": wind_limit,
        }

    thresholds = st.session_state.get("weather_thresholds")
    if thresholds:
        try:
            forecast = fetch_forecast(
                location["latitude"],
                location["longitude"],
                location.get("timezone", "auto"),
            )
        except (requests.RequestException, ValueError) as error:
            st.error(f"Could not evaluate this location's forecast: {error}")
        else:
            daily = forecast.get("daily", {})
            hourly = forecast["hourly"]
            findings = []

            temperature_values = [
                value
                for value in hourly.get("temperature_2m", [])
                if value is not None
            ]
            temperature_peak = max(temperature_values, default=None)
            if (
                temperature_peak is not None
                and temperature_peak >= thresholds["temperature"]
            ):
                findings.append(
                    f"Forecast temperature reaches {temperature_peak:.1f} °C "
                    f"(threshold {thresholds['temperature']:.1f} °C)."
                )

            rain_totals = [
                value
                for value in daily.get("precipitation_sum", [])
                if value is not None
            ]
            if rain_totals and max(rain_totals) >= thresholds["rainfall"]:
                rain_peak = max(rain_totals)
                findings.append(
                    f"Forecast daily rainfall reaches {rain_peak:.1f} mm "
                    f"(threshold {thresholds['rainfall']:.1f} mm)."
                )

            wind_values = [
                value
                for value in hourly.get("wind_speed_10m", [])
                if value is not None
            ]
            if wind_values and max(wind_values) >= thresholds["wind"]:
                wind_peak = max(wind_values)
                findings.append(
                    f"Forecast wind reaches {wind_peak:.1f} km/h "
                    f"(threshold {thresholds['wind']:.1f} km/h)."
                )

            st.markdown(f"**Forecast check: {location_label(location)}**")
            if findings:
                for finding in findings:
                    st.warning(finding)
            else:
                st.success("No configured threshold was crossed in the forecast.")
            st.caption(
                "These project-defined checks are evaluated in this browser "
                "session; they do not send notifications or replace official warnings."
            )
    else:
        st.info("Choose thresholds and run a check to evaluate a location.")

live = get_selected_location()
dashboard(live["latitude"], live["longitude"], location_label(live))

st.markdown("### Recent saved alerts")
st.caption("Saved records from the last pipeline run; they change only when it runs.")
try:
    alerts = load_processed_csv("weather_alerts.csv")
except (FileNotFoundError, ValueError, OSError) as error:
    alerts = None
    st.info(f"Saved alert history is unavailable: {error}")

if alerts is not None:
    if alerts.empty:
        st.info("No alert records are available.")
    else:
        alerts = alerts.sort_values("timestamp", ascending=False).copy()
        viewed = st.session_state.setdefault("weather_viewed_alerts", set())
        alert_keys = []
        alert_labels = []
        for row in alerts.itertuples(index=False):
            key = "|".join(
                str(getattr(row, column, ""))
                for column in ("city", "timestamp", "alert_type", "model_name")
            )
            alert_keys.append(key)
            alert_labels.append(
                f"{row.city} · {row.alert_type} · {row.timestamp}"
            )
        alerts["Status"] = [
            "Viewed" if key in viewed else "New" for key in alert_keys
        ]
        alerts["Location alert"] = alert_labels

        if alert_labels:
            selected_alert_index = st.selectbox(
                "Mark an alert as viewed",
                options=range(len(alert_labels)),
                format_func=lambda index: alert_labels[index],
                key="weather_alert_to_view",
            )
            if st.button(
                "Mark viewed",
                icon=":material/visibility:",
                key="mark_weather_alert_viewed",
            ):
                viewed.add(alert_keys[selected_alert_index])
                st.rerun()

        with st.card(
            "Recent saved alerts",
            icon=":material/notifications:",
            caption="Alert history from the processed project dataset.",
            elevated=True,
        ):
            st.dataframe(
                alerts.drop(columns=["Location alert"]),
                hide_index=True,
                alt="Saved weather alerts with this session's new or viewed status",
            )

st.markdown("### ERA5 seasonal anomaly signals")
try:
    anomalies = load_processed_csv("weather_anomalies.csv")
except (FileNotFoundError, ValueError, OSError) as error:
    st.info(f"Anomaly history is unavailable: {error}")
else:
    if anomalies.empty:
        st.info("No anomaly records are available.")
    else:
        anomaly_columns = [
            column
            for column in (
                "city",
                "model_name",
                "timestamp",
                "forecast_temperature",
                "historical_mean",
                "z_score",
                "percentile_anomaly",
                "z_score_anomaly",
                "baseline_sample_count",
            )
            if column in anomalies.columns
        ]
        with st.card(
            "Seasonal anomaly signals",
            icon=":material/monitoring:",
            caption="Departures from the available historical baseline.",
            elevated=True,
        ):
            st.dataframe(
                anomalies.sort_values("timestamp", ascending=False)[
                    anomaly_columns
                ].head(100),
                hide_index=True,
                alt="Forecast temperatures flagged as unusual relative to seasonal ERA5 history",
            )
            st.caption(
                "Percentile and z-score flags describe departure from the "
                "available historical baseline, not official extreme-weather declarations."
            )
