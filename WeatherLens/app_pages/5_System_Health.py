from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

from admin_auth import current_admin_session
from admin_audit import recent_events
from app_pages.shared import page_header
from dashboard_utils import (
    database_status,
    database_table_counts,
    load_processed_csv,
    show_table,
)
from weather_service import FEATURED_LOCATIONS, fetch_forecast

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"

admin_session = current_admin_session()
if not admin_session:
    st.error("This page is available only to an authenticated WeatherLens Admin.")
    st.page_link(
        "app_pages/6_Admin_Login.py",
        label="Go to Admin sign-in",
        icon=":material/login:",
    )
    st.stop()

page_header(
    "System health",
    "A private operations view of the weather data pipeline and application health.",
    ":material/settings:",
)
st.caption(f"Authenticated administrator: {admin_session['username']}")
st.info(
    "Dashboard database access uses a restricted read-only role. Data collection "
    "and table setup use separate server-side credentials.",
    icon=":material/security:",
)

database_ok, database_message = database_status()
try:
    fetch_forecast(
        FEATURED_LOCATIONS[0]["latitude"],
        FEATURED_LOCATIONS[0]["longitude"],
        FEATURED_LOCATIONS[0]["timezone"],
    )
    weather_api_ok = True
    weather_api_message = "Open-Meteo forecast endpoint responded."
except (requests.RequestException, ValueError) as error:
    weather_api_ok = False
    weather_api_message = str(error)

status_columns = st.columns(3)
status_columns[0].metric(
    "PostgreSQL",
    "Connected" if database_ok else "Unavailable",
    border=True,
)
status_columns[1].metric(
    "Weather API",
    "Responding" if weather_api_ok else "Unavailable",
    border=True,
)
status_columns[2].metric(
    "Processed datasets",
    str(len(list(PROCESSED_DIR.glob("*.csv")))),
    border=True,
)

if database_ok:
    st.success(f"Database connection established: {database_message}")
else:
    st.error(f"Database is unavailable: {database_message}")
st.caption(weather_api_message)

with st.card(
    "Cloud database records",
    icon=":material/database:",
    caption="Counts use the restricted read-only app connection.",
    elevated=True,
):
    if database_ok:
        try:
            counts = database_table_counts()
        except Exception as error:
            st.error(f"Could not read database table counts: {error}")
        else:
            with st.grid(4):
                for table_name, count in counts.items():
                    st.metric(
                        table_name.replace("_", " ").title(),
                        f"{count:,}",
                        border=True,
                    )
    else:
        st.info(
            "Database row counts are unavailable. Configure the "
            "weatherlens_reader role and APP_PGUSER / APP_PGPASSWORD."
        )

with st.card(
    "Recent pipeline runs",
    icon=":material/sync:",
    caption="Latest collection and processing activity.",
    elevated=True,
):
    if database_ok:
        show_table("system_runs", limit=20)
    else:
        st.info("Pipeline run history is unavailable until the read-only app connection is configured.")

with st.card(
    "Local data freshness",
    icon=":material/folder_open:",
    caption="Processed datasets available to this application instance.",
    elevated=True,
):
    files = sorted(
        PROCESSED_DIR.glob("*.csv"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not files:
        st.info("No local processed CSV files are present.")
    else:
        freshness_rows = []
        for path in files:
            modified = datetime.fromtimestamp(path.stat().st_mtime).astimezone()
            freshness_rows.append(
                {
                    "Dataset": path.name,
                    "Last modified": modified.strftime("%Y-%m-%d %H:%M %Z"),
                    "Size (KB)": round(path.stat().st_size / 1024, 1),
                }
            )
        st.dataframe(
            pd.DataFrame(freshness_rows),
            hide_index=True,
            alt="Processed local datasets with last modified time and file size",
        )

with st.expander("Download project datasets"):
    for filename in (
        "forecast_era5_matched.csv",
        "forecast_metrics.csv",
        "weather_anomalies.csv",
        "weather_alerts.csv",
    ):
        try:
            dataset = load_processed_csv(filename)
        except (FileNotFoundError, ValueError, OSError) as error:
            st.caption(f"{filename}: {error}")
            continue
        st.download_button(
            f"Download {filename}",
            data=dataset.to_csv(index=False),
            file_name=filename,
            mime="text/csv",
            key=f"download_{filename}",
        )


with st.card(
    "Administrator audit trail",
    icon=":material/history:",
    caption="Recent successful and failed sign-ins and sign-outs recorded by this app instance.",
    elevated=True,
):
    events = recent_events(200)
    if events:
        st.dataframe(pd.DataFrame(events), hide_index=True, width="stretch")
        st.download_button(
            "Export audit events (CSV)",
            data=pd.DataFrame(events).to_csv(index=False),
            file_name="weatherlens_admin_audit.csv",
            mime="text/csv",
        )
    else:
        st.info("No administrator events have been recorded on this app instance yet.")
    st.warning("Deployment note: this lightweight audit store is local SQLite. Streamlit Community Cloud storage can be ephemeral; use a managed persistent audit store before treating this as a compliance-grade log.")
