# WeatherLens Architecture

## Implementation overview

WeatherLens is a Python Streamlit application with scheduled data collection, PostgreSQL storage, local processed datasets, and public/protected dashboard pages.

## Runtime components

### Dashboard

`streamlit_app.py` registers public Overview, Place, Forecast Trust, Weather Intelligence, and Admin sign-in pages. The protected Admin pages are hidden until `current_admin_session()` validates the server-side Admin session.

The Admin-only Analytics Studio explores historical ERA5 patterns, matched forecast performance, saved alerts, and anomaly signals using filtered interactive charts.

### Live weather

`weather_service.py` uses Open-Meteo endpoints for:

- Current weather
- Hourly forecasts
- Daily forecasts
- Geocoding
- Recent archive observations

`app_pages/1_Overview.py`, `app_pages/2_Place_Details.py`, and `app_pages/4_Weather_Intelligence.py` call this service.

### Four-city forecast collection

`collectors/multi_model_forecast.py` requests two-day forecasts for Hyderabad, Mumbai, Delhi, and Chennai from:

- ECMWF IFS
- NOAA GFS Global

The collector writes timestamped raw JSON files to `data/raw/` and reports request failures in the same file.

### Historical pipeline

The collectors and processing modules create ERA5 reference and historical forecast data, convert JSON to CSV, and join forecasts to ERA5 values by city and timestamp. `processing/match_forecast_era5.py` produces `data/processed/forecast_era5_matched.csv`.

### Evaluation

`dashboard_utils.py` calculates mean absolute temperature error, bias, valid pair count, and ±2 C trust score. `app_pages/3_Forecast_Trust.py` shows scorecards, city/model charts, and evaluation records. A trust score is displayed only when a city/model group has at least 100 valid pairs.

### Anomaly detection

`analytics/anomaly_detection.py` compares forecast temperatures with city-and-hour ERA5 baselines. It uses:

- Minimum 10 baseline samples
- 5th and 95th percentile bounds
- Absolute z-score threshold 2.5

The output is `data/processed/weather_anomalies.csv`.

### Alert management

`alerts/alert_manager.py` combines threshold and anomaly candidates, applies a 180-minute cooldown, and maintains `alerts/alert_state.json` and `data/processed/weather_alerts.csv`.

## Database integration

`database/db.py` loads local `.env` values and Streamlit secrets. It supports separate writer and read-only database roles. `database/create_tables.py` creates the four application tables. `database/ingest_live_forecasts.py` inserts hourly forecast snapshots without duplicate conflicts.

## Automation

GitHub Actions runs `.github/workflows/weatherlens_pipeline.yml` every six hours or manually. It provisions Python, installs dependencies, tests the PG connection, creates tables, collects forecasts, and ingests snapshots.

## Security boundaries

- Public dashboard data access is read-only.
- Collection credentials are server-side or supplied through GitHub Secrets.
- Admin and database credentials are configured server-side and are not part of source files.
- The single-user Admin demo uses `WEATHERLENS_ADMIN_USERNAME` and `WEATHERLENS_ADMIN_PASSWORD`; it is not intended as production identity management.
- Database URLs and passwords must not appear in documentation or screenshots.
