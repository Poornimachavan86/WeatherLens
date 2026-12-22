from pathlib import Path

import pandas as pd
import streamlit as st

from database.db import get_read_connection


ROOT = Path(__file__).resolve().parent
PROCESSED_DIR = ROOT / "data" / "processed"
ALLOWED_TABLES = {
    "forecast_snapshots",
    "weather_evaluation",
    "weather_alerts",
    "system_runs",
}
LOCAL_DATA_FILES = {
    "forecast_era5_matched.csv": "forecast_era5_matched.csv",
    "forecast_metrics.csv": "forecast_metrics.csv",
    "weather_anomalies.csv": "weather_anomalies.csv",
    "weather_alerts.csv": "weather_alerts.csv",
}
MIN_TRUST_SAMPLE_COUNT = 100


@st.cache_data(ttl="5m", show_spinner=False)
def load_processed_csv(filename):
    """Load a known project dataset without accepting arbitrary file paths."""

    if filename == "era5_reference":
        files = sorted(PROCESSED_DIR.glob("era5_reference_*.csv"))
        if not files:
            raise FileNotFoundError("No processed ERA5 reference dataset exists.")
        path = files[-1]
    elif filename in LOCAL_DATA_FILES:
        path = PROCESSED_DIR / LOCAL_DATA_FILES[filename]
        if not path.is_file():
            raise FileNotFoundError(f"Processed dataset not found: {filename}")
    else:
        raise ValueError("Unknown processed dataset.")

    return pd.read_csv(path)


def calculate_evaluation_metrics(matched):
    """Calculate model metrics for agreement with ERA5 reanalysis."""

    required = {
        "city",
        "model_name",
        "temperature_2m",
        "era5_temperature_2m",
    }
    missing = required.difference(matched.columns)
    if missing:
        raise ValueError(
            "Matched forecast dataset is missing required columns: "
            + ", ".join(sorted(missing))
        )

    data = matched[
        ["city", "model_name", "temperature_2m", "era5_temperature_2m"]
    ].copy()
    data["temperature_2m"] = pd.to_numeric(
        data["temperature_2m"], errors="coerce"
    )
    data["era5_temperature_2m"] = pd.to_numeric(
        data["era5_temperature_2m"], errors="coerce"
    )
    data = data.dropna(
        subset=["temperature_2m", "era5_temperature_2m"]
    )

    rows = []
    for (city, model), group in data.groupby(
        ["city", "model_name"], sort=True
    ):
        error = group["temperature_2m"] - group["era5_temperature_2m"]
        sample_count = len(error)
        rows.append(
            {
                "City": city,
                "Model": model,
                "Valid pairs": sample_count,
                "MAE (°C)": round(error.abs().mean(), 3),
                "Bias (°C)": round(error.mean(), 3),
                "Trust score": (
                    round((error.abs() <= 2).mean() * 100, 2)
                    if sample_count >= MIN_TRUST_SAMPLE_COUNT
                    else None
                ),
                "Trust status": (
                    "Available"
                    if sample_count >= MIN_TRUST_SAMPLE_COUNT
                    else "Not enough data"
                ),
            }
        )

    return pd.DataFrame(rows)


def load_table(table_name, limit=500):
    """Read recent records from a database table on the allowlist."""

    if table_name not in ALLOWED_TABLES:
        raise ValueError("Invalid table name.")
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Limit must be a positive integer.")

    query = f'SELECT * FROM "{table_name}" ORDER BY id DESC LIMIT %s'
    with get_read_connection(connect_timeout=5) as connection:
        return pd.read_sql_query(query, connection, params=(limit,))


def database_status():
    """Return whether the configured PostgreSQL database is reachable."""

    try:
        with get_read_connection(connect_timeout=5) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database()")
                return True, cursor.fetchone()[0]
    except ValueError:
        return False, "Read-only app database credentials are not configured."
    except Exception as error:
        return False, "Connection failed; technical details are hidden."


def database_table_counts():
    """Return full row counts for the application's approved tables."""

    counts = {}
    with get_read_connection() as connection:
        with connection.cursor() as cursor:
            for table_name in sorted(ALLOWED_TABLES):
                cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
                counts[table_name] = cursor.fetchone()[0]
    return counts


def show_table(table_name, limit=500):
    """Display recent rows and report database errors in the page."""

    try:
        data = load_table(table_name, limit)
    except Exception as error:
        st.error(f"Unable to load {table_name}: {error}")
        return

    if data.empty:
        st.info(f"No records available in {table_name} yet.")
    else:
        st.dataframe(
            data,
            hide_index=True,
            alt=f"Recent {table_name} records",
        )
