# WeatherLens Deployment Guide

## Local execution

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
streamlit run streamlit_app.py
```

The application default is available at `http://localhost:8501`.

## Environment configuration

Configure database variables for writer and read-only roles:

```text
PGHOST
PGPORT
PGDATABASE
PGUSER
PGPASSWORD
PGSSLMODE
APP_PGHOST (optional)
APP_PGPORT (optional)
APP_PGDATABASE (optional)
APP_PGUSER
APP_PGPASSWORD
APP_PGSSLMODE (optional)
```

Configure the Admin sign-in credentials:

```text
WEATHERLENS_ADMIN_USERNAME
WEATHERLENS_ADMIN_PASSWORD
```

Use Streamlit secrets or provider environment variables in hosted deployments instead of committing `.env`.

## Database setup

Create the application tables:

```powershell
python -m database.create_tables
```

Use a restricted read-only role for `APP_PGUSER`. Do not give the public application user collection or DDL privileges.

Test the writer connection:

```powershell
python -m database.db
```

## Streamlit deployment

Deploy `streamlit_app.py` with Python dependencies from `requirements.txt`. Add:

- `PG*` secrets for collection/bootstrap operations.
- `APP_PG*` secrets for dashboard reads.
- `WEATHERLENS_ADMIN_USERNAME`
- `WEATHERLENS_ADMIN_PASSWORD`

Keep the public dashboard read-only. Protected pages require a valid Admin session. The shared-password login is for a single-user demo; use a production identity provider before exposing a deployment publicly.

## GitHub Actions

The repository workflow is `.github/workflows/weatherlens_pipeline.yml`.

Configure these repository secrets:

- `PGHOST`
- `PGPORT`
- `PGDATABASE`
- `PGUSER`
- `PGPASSWORD`

The workflow:

- Runs every six hours.
- Supports manual dispatch.
- Uses Python 3.12.
- Tests the database connection.
- Creates tables.
- Collects two-day ECMWF and NOAA forecasts.
- Ingests successful forecast rows.

## Processing jobs

For a full local refresh:

```powershell
python -m collectors.multi_model_forecast
python -m database.ingest_live_forecasts
python -m collectors.historical_data_pipeline
python -m processing.json_to_csv
python -m processing.match_forecast_era5
python -m analytics.forecast_metrics
python -m analytics.anomaly_detection
python -m alerts.alert_manager
```

## Verification

Run:

```powershell
python -m pytest -q
```

Then verify:

- The public pages load.
- Live Open-Meteo requests respond.
- Database counts or unavailable-status messages are shown correctly.
- Admin sign-in is hidden unless a valid allowlisted account is authenticated.
- GitHub Actions has a successful run.

## Credential safety

Never commit `.env`, database URLs, passwords, Supabase keys, access tokens, or refresh tokens. Screenshots must be reviewed for browser toolbars and account names that could expose sensitive information.
