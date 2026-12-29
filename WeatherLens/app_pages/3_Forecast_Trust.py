import streamlit as st

from admin_auth import current_admin_session
from app_pages.shared import page_header
from dashboard_utils import calculate_evaluation_metrics, load_processed_csv
from weather_service import FORECAST_MODELS


admin_session = current_admin_session()
if not admin_session:
    st.error("Forecast evaluation is available only to an authenticated Admin.")
    st.page_link(
        "app_pages/6_Admin_Login.py",
        label="Go to Admin sign-in",
        icon=":material/login:",
    )
    st.stop()

page_header(
    "Forecast evaluation",
    "Private model evaluation against the available historical reference data.",
    ":material/monitoring:",
)

with st.popover("How these metrics work"):
    st.markdown(
        """
        **Evaluation category:** agreement with ERA5 reanalysis, not verified
        real-world accuracy or station-observation performance.

        - **MAE:** average absolute temperature difference; lower is closer.
        - **Bias:** average signed difference; positive means forecasts run warmer.
        - **Trust score:** share of valid pairs within the project threshold of ±2°C.
        - **Sample count:** valid forecast-to-reference pairs used.

        A trust score is withheld until a location/model group has at least
        100 valid pairs.
        """
    )

try:
    matched = load_processed_csv("forecast_era5_matched.csv")
    metrics = calculate_evaluation_metrics(matched)
except (FileNotFoundError, ValueError, OSError) as error:
    st.error(f"Could not calculate forecast evaluation metrics: {error}")
    st.stop()

if metrics.empty:
    st.info("There are no valid forecast-to-ERA5 pairs to evaluate yet.")
    st.stop()

st.info(
    "This is forecast evaluation, not model training. The available matched "
    "ERA5 dataset covers the four-city Indian pilot (Hyderabad, Mumbai, Delhi, "
    "and Chennai); global trust scores are not calculated without matched data."
)

cities = sorted(metrics["City"].dropna().unique())
selected_city = st.pills(
    "Location",
    ["All locations"] + cities,
    default="All locations",
    key="trust_location_filter",
)
if selected_city is None:
    selected_city = "All locations"

if selected_city != "All locations":
    selected_metrics = metrics.loc[metrics["City"] == selected_city]
else:
    selected_metrics = metrics

if selected_metrics.empty:
    st.info("No evaluation records are available for this location.")
    st.stop()

st.markdown("### Model scorecards")
scorecard_columns = st.columns(max(1, min(len(FORECAST_MODELS), 2)))
for index, (model_name, _) in enumerate(FORECAST_MODELS):
    rows = selected_metrics.loc[selected_metrics["Model"] == model_name]
    with scorecard_columns[index % len(scorecard_columns)].card(
        model_name,
        icon=":material/insights:",
        caption="Agreement with ERA5 reanalysis",
        elevated=True,
    ):
        if rows.empty:
            st.metric("Trust score", "Not enough data")
            st.caption("No valid forecast-reference pairs for this filter.")
            continue

        sample_count = int(rows["Valid pairs"].sum())
        enough_samples = (
            selected_city != "All locations"
            and len(rows) == 1
            and rows.iloc[0]["Trust status"] == "Available"
        )
        if selected_city == "All locations":
            st.metric("Cities with sufficient data", int(
                (rows["Trust status"] == "Available").sum()
            ))
            st.caption(
                "Choose one location for a location-specific trust score."
            )
        elif enough_samples:
            trust_score = float(rows.iloc[0]["Trust score"])
            st.metric("Trust score", f"{trust_score:.2f}%")
            st.progress(
                trust_score / 100,
                text="Within the project's ±2 °C tolerance",
            )
        else:
            st.metric("Trust score", "Not enough data")
        metric_columns = st.columns(3)
        metric_columns[0].metric(
            "MAE",
            f"{rows['MAE (°C)'].mean():.2f} °C",
            help="Mean absolute temperature difference from ERA5.",
        )
        metric_columns[1].metric(
            "Bias",
            f"{rows['Bias (°C)'].mean():+.2f} °C",
            help="Positive bias means the forecast tends to be warmer.",
        )
        metric_columns[2].metric("Valid pairs", f"{sample_count:,}")

st.markdown("### Location-by-location comparison")
chart_data = selected_metrics.pivot(
    index="City", columns="Model", values="MAE (°C)"
).reset_index()
chart_series = [
    model_name
    for model_name, _ in FORECAST_MODELS
    if model_name in chart_data.columns
]
if chart_series:
    with st.card(
        "Model error by location",
        icon=":material/bar_chart:",
        caption="Lower MAE indicates closer agreement with the ERA5 reference.",
        elevated=True,
    ):
        st.echarts_chart(
            {
                "dataset": {"source": chart_data},
                "animationDuration": 700,
                "animationEasing": "cubicOut",
                "legend": {},
                "tooltip": {"trigger": "axis"},
                "grid": {"left": 58, "right": 22, "top": 36, "bottom": 48},
                "xAxis": {"type": "category"},
                "yAxis": {"type": "value", "name": "MAE (°C)", "scale": True},
                "series": [
                    {
                        "type": "bar",
                        "name": model_name,
                        "encode": {"x": "City", "y": model_name},
                        "barMaxWidth": 36,
                    }
                    for model_name in chart_series
                ],
            },
            height=340,
            key="trust_mae_by_city",
            alt="Mean absolute temperature error by city and forecast model; lower is closer to ERA5",
        )

with st.card(
    "Evaluation records",
    icon=":material/table_view:",
    caption="Every row shows its sample count and whether a trust score is statistically available by the project rule.",
    elevated=True,
):
    st.dataframe(
        selected_metrics,
        hide_index=True,
        column_config={
            "Trust score": st.column_config.NumberColumn(
                "Trust score (%)",
                format="%.2f%%",
            ),
        },
        alt="Forecast model evaluation against ERA5 with valid sample counts, MAE, bias and trust score",
    )
st.caption(
    "Trust score is project-defined: the share of valid temperature pairs "
    "within ±2 °C. It is shown only when a city/model group has at least "
    "100 valid pairs. Lead-time metrics are not reported because the matched "
    "dataset does not currently contain a forecast lead-time field."
)

with st.expander("Station-verified evaluation"):
    st.info(
        "Airport METAR observations are not connected in this project version. "
        "No station-verified metrics are being presented."
    )
