import pandas as pd
import streamlit as st

from admin_auth import current_admin_session
from app_pages.shared import page_header
from dashboard_utils import load_processed_csv


admin_session = current_admin_session()
if not admin_session:
    st.error("Weather analytics is available only to an authenticated Admin.")
    st.page_link(
        "app_pages/6_Admin_Login.py",
        label="Go to Admin sign-in",
        icon=":material/login:",
    )
    st.stop()

st.page_link("app_pages/11_Compare.py", label="Compare any city or exact place (live)",
             icon=":material/compare_arrows:")

page_header(
    "Analytics studio",
    "Explore historical climate patterns, forecast performance, and weather signals.",
    ":material/analytics:",
)


def _load_dataset(name, label):
    try:
        return load_processed_csv(name)
    except (FileNotFoundError, OSError, ValueError) as error:
        st.error(f"{label} data is unavailable: {error}")
        return None


def _date_window(frame, key, label):
    timestamps = pd.to_datetime(frame["timestamp"], errors="coerce").dropna()
    if timestamps.empty:
        st.info("This dataset has no valid timestamps to filter.")
        return None

    start = timestamps.min().date()
    end = timestamps.max().date()
    selected = st.date_input(
        label,
        value=(start, end),
        min_value=start,
        max_value=end,
        key=key,
    )
    if not isinstance(selected, (tuple, list)) or len(selected) != 2:
        st.info("Choose both a start and end date.")
        return None

    return pd.Timestamp(selected[0]), pd.Timestamp(selected[1]) + pd.Timedelta(days=1)


def _filter_window(frame, window):
    timestamps = pd.to_datetime(frame["timestamp"], errors="coerce")
    if window is None:
        return frame.iloc[0:0].copy()
    return frame.loc[
        timestamps.ge(window[0]) & timestamps.lt(window[1])
    ].copy()


def _render_trend(
    frame,
    x_column,
    series,
    y_axis,
    alt,
    key,
    chart_type="line",
):
    if frame.empty:
        st.info("There are no records for the selected filters.")
        return

    x_type = (
        "time"
        if pd.api.types.is_datetime64_any_dtype(frame[x_column])
        else "category"
    )
    st.echarts_chart(
        {
            "dataset": {"source": frame},
            "animationDuration": 600,
            "tooltip": {"trigger": "axis"},
            "legend": {},
            "grid": {"left": 58, "right": 22, "top": 38, "bottom": 58},
            "xAxis": {"type": x_type, "axisLabel": {"hideOverlap": True}},
            "yAxis": {"type": "value", "name": y_axis, "scale": True},
            "dataZoom": [
                {"type": "inside"},
                {"type": "slider", "height": 16, "bottom": 8},
            ],
            "series": [
                {
                    "type": chart_type,
                    "name": name,
                    "encode": {"x": x_column, "y": name},
                    **(
                        {"showSymbol": False, "smooth": True}
                        if chart_type == "line"
                        else {}
                    ),
                }
                for name in series
            ],
        },
        height=330,
        key=key,
        alt=alt,
    )


def _render_climate_patterns():
    reference = _load_dataset("era5_reference", "Historical climate")
    if reference is None or reference.empty:
        return

    reference["timestamp"] = pd.to_datetime(
        reference["timestamp"], errors="coerce"
    )
    reference = reference.dropna(subset=["timestamp"])
    measures = {
        "Temperature": ("temperature_2m", "°C", "mean"),
        "Humidity": ("relative_humidity_2m", "%", "mean"),
        "Rainfall": ("precipitation", "mm", "sum"),
        "Wind speed": ("wind_speed_10m", "km/h", "mean"),
    }
    city_options = sorted(reference["city"].dropna().unique())
    filters = st.columns([2, 1])
    cities = filters[0].multiselect(
        "Cities",
        city_options,
        default=city_options,
        key="analytics_climate_cities",
    )
    measure = filters[1].selectbox(
        "Climate measure",
        list(measures),
        key="analytics_climate_measure",
    )
    window = _date_window(reference, "analytics_climate_dates", "Date range")
    column, unit, aggregation = measures[measure]
    selected = _filter_window(reference, window)
    selected = selected.loc[selected["city"].isin(cities)].copy()
    selected[column] = pd.to_numeric(selected[column], errors="coerce")
    selected = selected.dropna(subset=[column])
    if selected.empty:
        st.info("No historical readings match these filters.")
        return

    selected["Date"] = selected["timestamp"].dt.floor("D")
    daily = (
        selected.groupby(["Date", "city"], as_index=False)[column]
        .agg(aggregation)
        .rename(columns={column: "Value"})
    )
    average_daily = daily["Value"].mean()
    peak_daily = daily["Value"].max()
    with st.container(horizontal=True):
        st.metric(
            f"Average daily {measure.lower()}",
            f"{average_daily:.1f} {unit}",
            border=True,
        )
        st.metric(
            f"Peak daily {measure.lower()}",
            f"{peak_daily:.1f} {unit}",
            border=True,
        )
        st.metric("Hourly readings", f"{len(selected):,}", border=True)
        st.metric("Cities compared", f"{selected['city'].nunique()}", border=True)

    trend = daily.pivot(index="Date", columns="city", values="Value").reset_index()
    trend.columns.name = None
    with st.card(
        f"Daily {measure.lower()}",
        icon=":material/trending_up:",
        caption="Compare daily ERA5 values; use the chart slider to zoom into dates.",
        elevated=True,
    ):
        _render_trend(
            trend,
            "Date",
            [city for city in cities if city in trend.columns],
            f"{measure} ({unit})",
            f"Daily {measure.lower()} across the selected cities",
            "analytics_climate_daily_trend",
        )

    selected["Hour"] = selected["timestamp"].dt.hour.map(
        lambda value: f"{value:02d}:00"
    )
    hourly = (
        selected.groupby(["Hour", "city"], as_index=False)[column]
        .mean()
        .rename(columns={column: "Value"})
    )
    profile = hourly.pivot(
        index="Hour", columns="city", values="Value"
    ).reset_index()
    profile.columns.name = None
    with st.card(
        "Average daily profile",
        icon=":material/schedule:",
        caption="See how the selected measure changes through a typical day.",
        elevated=True,
    ):
        _render_trend(
            profile,
            "Hour",
            [city for city in cities if city in profile.columns],
            f"{measure} ({unit})",
            f"Average hourly {measure.lower()} profile for selected cities",
            "analytics_climate_hourly_profile",
        )


def _render_forecast_performance():
    matched = _load_dataset("forecast_era5_matched.csv", "Forecast evaluation")
    if matched is None or matched.empty:
        return

    matched["timestamp"] = pd.to_datetime(matched["timestamp"], errors="coerce")
    matched = matched.dropna(subset=["timestamp"])
    measures = {
        "Temperature": ("temperature_2m", "era5_temperature_2m", "°C", "mean"),
        "Humidity": (
            "relative_humidity_2m",
            "era5_relative_humidity_2m",
            "%",
            "mean",
        ),
        "Rainfall": ("precipitation", "era5_precipitation", "mm", "sum"),
        "Wind speed": (
            "wind_speed_10m",
            "era5_wind_speed_10m",
            "km/h",
            "mean",
        ),
    }
    filters = st.columns([1, 1, 1])
    city = filters[0].selectbox(
        "City",
        sorted(matched["city"].dropna().unique()),
        key="analytics_forecast_city",
    )
    model = filters[1].selectbox(
        "Forecast model",
        sorted(matched["model_name"].dropna().unique()),
        key="analytics_forecast_model",
    )
    measure = filters[2].selectbox(
        "Measure",
        list(measures),
        key="analytics_forecast_measure",
    )
    window = _date_window(
        matched, "analytics_forecast_dates", "Evaluation period"
    )
    forecast_column, reference_column, unit, aggregation = measures[measure]
    selected = _filter_window(matched, window)
    selected = selected.loc[
        selected["city"].eq(city) & selected["model_name"].eq(model)
    ].copy()
    selected["Forecast"] = pd.to_numeric(
        selected[forecast_column], errors="coerce"
    )
    selected["ERA5"] = pd.to_numeric(
        selected[reference_column], errors="coerce"
    )
    selected = selected.dropna(subset=["Forecast", "ERA5"])
    if selected.empty:
        st.info("No matched forecast/reference pairs match these filters.")
        return

    selected["Error"] = selected["Forecast"] - selected["ERA5"]
    absolute_error = selected["Error"].abs()
    with st.container(horizontal=True):
        st.metric("Matched hours", f"{len(selected):,}", border=True)
        st.metric(
            "Mean absolute error",
            f"{absolute_error.mean():.2f} {unit}",
            border=True,
        )
        st.metric(
            "Mean bias",
            f"{selected['Error'].mean():+.2f} {unit}",
            border=True,
        )
        if measure == "Temperature":
            within_tolerance = (absolute_error <= 2).mean() * 100
            st.metric("Within ±2 °C", f"{within_tolerance:.1f}%", border=True)
        else:
            st.metric(
                "Root mean square error",
                f"{(selected['Error'].pow(2).mean() ** 0.5):.2f} {unit}",
                border=True,
            )

    selected["Date"] = selected["timestamp"].dt.floor("D")
    daily = (
        selected.groupby("Date", as_index=False)[["Forecast", "ERA5"]]
        .agg(aggregation)
        .sort_values("Date")
    )
    first, second = st.columns(2)
    with first.card(
        "Forecast vs ERA5",
        icon=":material/show_chart:",
        caption="Daily aggregated model values compared with the ERA5 reference.",
        elevated=True,
    ):
        _render_trend(
            daily,
            "Date",
            ["Forecast", "ERA5"],
            f"{measure} ({unit})",
            f"Daily {measure.lower()} from {model} compared with ERA5",
            "analytics_forecast_daily_comparison",
        )

    scatter_data = selected[["ERA5", "Forecast"]].copy()
    axis_min = float(scatter_data.min().min())
    axis_max = float(scatter_data.max().max())
    if axis_min == axis_max:
        axis_min -= 1
        axis_max += 1
    with second.card(
        "Model agreement",
        icon=":material/scatter_plot:",
        caption="Points closer to the dashed 1:1 line agree more closely with ERA5.",
        elevated=True,
    ):
        st.echarts_chart(
            {
                "dataset": {"source": scatter_data},
                "tooltip": {"trigger": "item"},
                "grid": {"left": 60, "right": 24, "top": 24, "bottom": 50},
                "xAxis": {
                    "type": "value",
                    "name": f"ERA5 ({unit})",
                    "min": axis_min,
                    "max": axis_max,
                },
                "yAxis": {
                    "type": "value",
                    "name": f"Forecast ({unit})",
                    "min": axis_min,
                    "max": axis_max,
                },
                "series": [
                    {
                        "type": "scatter",
                        "name": "Hourly pair",
                        "encode": {"x": "ERA5", "y": "Forecast"},
                        "symbolSize": 7,
                        "markLine": {
                            "silent": True,
                            "symbol": ["none", "none"],
                            "lineStyle": {"type": "dashed"},
                            "data": [
                                [
                                    {"coord": [axis_min, axis_min]},
                                    {"coord": [axis_max, axis_max]},
                                ]
                            ],
                        },
                    }
                ],
            },
            height=330,
            key="analytics_forecast_agreement",
            alt=(
                f"Hourly {model} {measure.lower()} values versus ERA5; "
                "the dashed line marks perfect agreement"
            ),
        )

    with st.expander("View matched hourly records"):
        st.dataframe(
            selected[
                [
                    "timestamp",
                    "Forecast",
                    "ERA5",
                    "Error",
                    "absolute_temperature_error",
                ]
                if measure == "Temperature"
                else ["timestamp", "Forecast", "ERA5", "Error"]
            ].sort_values("timestamp", ascending=False),
            hide_index=True,
            alt=f"Filtered hourly {model} forecast values compared with ERA5",
        )


def _flagged(values):
    return values.astype(str).str.strip().str.casefold().isin(
        {"true", "1", "yes"}
    )


def _render_weather_events():
    alerts = _load_dataset("weather_alerts.csv", "Saved alert")
    anomalies = _load_dataset("weather_anomalies.csv", "Anomaly")
    if alerts is None or anomalies is None:
        return

    alerts["timestamp"] = pd.to_datetime(alerts["timestamp"], errors="coerce")
    anomalies["timestamp"] = pd.to_datetime(
        anomalies["timestamp"], errors="coerce"
    )
    available_dates = pd.concat(
        [alerts["timestamp"], anomalies["timestamp"]], ignore_index=True
    ).dropna()
    if available_dates.empty:
        st.info("There are no dated alert or anomaly records to analyze.")
        return

    event_frame = pd.DataFrame({"timestamp": available_dates})
    city_options = sorted(
        set(alerts["city"].dropna()) | set(anomalies["city"].dropna())
    )
    filters = st.columns([2, 1])
    cities = filters[0].multiselect(
        "Cities",
        city_options,
        default=city_options,
        key="analytics_event_cities",
    )
    with filters[1]:
        window = _date_window(event_frame, "analytics_event_dates", "Event period")
    alerts = _filter_window(alerts, window)
    anomalies = _filter_window(anomalies, window)
    alerts = alerts.loc[alerts["city"].isin(cities)].copy()
    anomalies = anomalies.loc[anomalies["city"].isin(cities)].copy()

    high_severity = (
        alerts["severity"]
        .astype(str)
        .str.casefold()
        .isin({"high", "critical"})
        .sum()
        if "severity" in alerts
        else 0
    )
    percentile_flags = (
        _flagged(anomalies["percentile_anomaly"])
        if "percentile_anomaly" in anomalies
        else pd.Series(False, index=anomalies.index)
    )
    z_score_flags = (
        _flagged(anomalies["z_score_anomaly"])
        if "z_score_anomaly" in anomalies
        else pd.Series(False, index=anomalies.index)
    )
    with st.container(horizontal=True):
        st.metric("Saved alerts", f"{len(alerts):,}", border=True)
        st.metric("High/critical alerts", f"{high_severity:,}", border=True)
        st.metric("Anomaly records", f"{len(anomalies):,}", border=True)
        st.metric(
            "Cities with signals",
            f"{len(set(alerts['city']) | set(anomalies['city'])):,}",
            border=True,
        )

    first, second = st.columns(2)
    if alerts.empty:
        with first:
            st.info("No saved alerts match these filters.")
    else:
        alerts["Day"] = alerts["timestamp"].dt.strftime("%Y-%m-%d")
        alerts["Severity"] = (
            alerts["severity"].fillna("Unspecified").astype(str).str.title()
        )
        alert_trend = (
            alerts.groupby(["Day", "Severity"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
        )
        with first.card(
            "Alerts over time",
            icon=":material/notifications_active:",
            caption="Daily saved alerts, grouped by severity.",
            elevated=True,
        ):
            _render_trend(
                alert_trend,
                "Day",
                [column for column in alert_trend.columns if column != "Day"],
                "Alert count",
                "Saved daily alerts by severity",
                "analytics_alert_trend",
                chart_type="bar",
            )

    if anomalies.empty:
        with second:
            st.info("No anomaly records match these filters.")
    else:
        anomaly_counts = anomalies.assign(
            Percentile=percentile_flags.astype(int),
            **{"Z-score": z_score_flags.astype(int)},
        ).groupby("city", as_index=False)[["Percentile", "Z-score"]].sum()
        with second.card(
            "Anomaly signals by city",
            icon=":material/monitoring:",
            caption="Percentile and z-score flags from the ERA5 baseline.",
            elevated=True,
        ):
            _render_trend(
                anomaly_counts,
                "city",
                ["Percentile", "Z-score"],
                "Signal count",
                "Percentile and z-score anomaly signals by city",
                "analytics_anomaly_counts",
                chart_type="bar",
            )

    if not alerts.empty:
        with st.card(
            "Recent alert records",
            icon=":material/table_view:",
            caption="Use the filters above to narrow the events shown.",
            elevated=True,
        ):
            table = (alerts.sort_values("timestamp", ascending=False)
                     .drop_duplicates(["city", "model_name", "timestamp", "alert_type"])
                     [["city", "timestamp", "severity", "model_name", "message"]]
                     .rename(columns={"city": "City", "timestamp": "Forecast time",
                                      "severity": "Level", "model_name": "Forecast model",
                                      "message": "What it means"}))
            st.download_button("Download CSV", table.to_csv(index=False), "alerts.csv",
                               "text/csv", key="alerts_csv")
            st.dataframe(
                table,
                hide_index=True,
                alt="Saved weather alerts filtered by city and event period",
            )
    if not anomalies.empty and "z_score" in anomalies:
        anomalies["z_score"] = pd.to_numeric(anomalies["z_score"], errors="coerce")
        score_trend = (
            anomalies.dropna(subset=["z_score"])
            .assign(Day=lambda frame: frame["timestamp"].dt.floor("D"))
            .groupby(["Day", "city"], as_index=False)["z_score"]
            .mean()
        )
        score_pivot = (
            score_trend.pivot(index="Day", columns="city", values="z_score")
            .reset_index()
        )
        score_pivot.columns.name = None
        with st.card(
            "Anomaly z-score trend",
            icon=":material/stacked_line_chart:",
            caption=(
                "Larger absolute values indicate a larger departure from the baseline."
            ),
            elevated=True,
        ):
            _render_trend(
                score_pivot,
                "Day",
                [city for city in cities if city in score_pivot.columns],
                "Mean z-score",
                "Daily mean anomaly z-score by city",
                "analytics_anomaly_zscore_trend",
            )


dashboard = st.segmented_control(
    "Analytics dashboard",
    ["Climate patterns", "Forecast performance", "Weather events"],
    default="Climate patterns",
    key="admin_analytics_dashboard",
)

if dashboard == "Climate patterns":
    _render_climate_patterns()
elif dashboard == "Forecast performance":
    _render_forecast_performance()
else:
    _render_weather_events()
