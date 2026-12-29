# WeatherLens

WeatherLens is a Streamlit weather intelligence dashboard that combines live forecasts, historical context, model evaluation, anomaly detection, threshold alerts, and a protected administrator health view.

## Problem statement

People and student project users need a single interface that separates live weather information from model evaluation and official warnings. Raw forecasts can also be difficult to compare across cities and forecast providers. WeatherLens provides a practical dashboard for live weather, forecast trust, saved alerts, and seasonal anomaly signals.

## Objectives

- Display current and forecast weather for searched locations.
- Monitor Hyderabad, Mumbai, Delhi, and Chennai.
- Compare ECMWF IFS and NOAA GFS forecasts with ERA5 reanalysis.
- Detect temperature departures from a city-hour historical baseline.
- Generate configurable weather alerts with a cooldown period.
- Store forecast and evaluation data in PostgreSQL.
- Protect administrative pages with server-side Admin credentials.
- Automate recurring collection and ingestion with GitHub Actions.

## Proposed solution

The implementation collects live Open-Meteo forecast data, stores hourly snapshots in PostgreSQL, reads local processed datasets for evaluation and alerts, and renders all public views in Streamlit. Supabase provides administrator authentication. The public dashboard uses a restricted read-only database role.

## System architecture

```text
Open-Meteo Forecast API
        |
        v
Weather collectors  ->  Raw JSON  ->  PostgreSQL forecast_snapshots
        |
        v
Historical/ERA5 pipeline  ->  Processed CSV  ->  Streamlit dashboard
                                      |
                                      +-> Anomaly detection
                                      +-> Alert generation
                                      +-> Forecast trust metrics

Admin sign-in -> Server-side session -> Protected Admin pages
GitHub Actions -> scheduled/manual collection -> PostgreSQL ingestion
```

## Technology stack

| Area | Technology |
|---|---|
| Dashboard | Streamlit 1.69 |
| Language | Python |
| Data | pandas, NumPy |
| Charts/maps | Plotly-compatible Streamlit components, Streamlit charts and map components |
| Weather API | Open-Meteo Forecast, Geocoding, and Archive APIs |
| Database | PostgreSQL-compatible cloud database |
| Database driver | psycopg 3 |
| Authentication | Server-side Admin credentials (demo) |
| Automation | GitHub Actions |
| Testing | pytest, pytest-cov |

## Weather data sources

- **Open-Meteo Forecast API:** live and forecast weather for searched places.
- **Open-Meteo Geocoding API:** location search and coordinates.
- **Open-Meteo Archive API:** recent historical weather for place details.
- **ECMWF IFS:** scheduled two-day multi-model forecast snapshots.
- **NOAA GFS Global:** scheduled two-day multi-model forecast snapshots.
- **ERA5 reanalysis:** historical reference processed by the project pipeline.

Open-Meteo grid values are model-grid estimates, not exact street-level observations. WeatherLens does not issue official warnings.

## Monitored cities

1. Hyderabad
2. Mumbai
3. Delhi
4. Chennai

## Database architecture

The application creates and uses four PostgreSQL tables:

- `forecast_snapshots`: hourly live forecast snapshots.
- `weather_evaluation`: matched forecast and ERA5 temperature and weather variables.
- `weather_alerts`: generated alert history.
- `system_runs`: pipeline execution status.

Collection and table setup use server-side PG credentials. The dashboard uses a separate restricted read-only role (`weatherlens_reader`) where configured.

See [database design](docs/database_design.md).

## Anomaly detection

The anomaly job reads the latest ERA5 reference CSV and latest live forecast JSON. Baselines are grouped by city and hour of day. A signal is generated when a forecast is outside the 5th-95th percentile range or has an absolute z-score of at least 2.5 with at least 10 baseline samples.

The current WeatherLens dashboard describes these signals as project analytics, not official severe-weather warnings.

## Alert management

Alert rules are stored in `config/alert_rules.json`. The alert manager evaluates:

- Temperature: high 40 C or low 5 C
- Heavy rainfall: 20 mm
- High wind: 50 km/h
- ERA5 percentile/z-score anomalies

Accepted alerts have a 180-minute cooldown keyed by city, model, and alert type. Alert history is saved locally and can be exported to the alert table in database-backed workflows.

## Dashboard features

- World and regional live weather overview.
- Search for any place.
- 24-hour and 72-hour forecast charts.
- Seven-day outlook.
- Recent historical archive.
- Forecast model scorecards.
- Admin-only interactive climate, forecast-performance, and event analytics dashboards.
- ERA5 MAE, bias, valid pair count, and ±2 C trust score.
- Seasonal anomaly records.
- Saved weather alert history with session-only viewed status.
- Session-only custom threshold checks.
- Authenticated system health page.

## GitHub Actions automation

`.github/workflows/weatherlens_pipeline.yml`:

- Runs every six hours and supports manual dispatch.
- Uses Ubuntu and Python 3.12.
- Installs `requirements.txt`.
- Tests the PostgreSQL connection.
- Creates tables.
- Collects ECMWF and NOAA forecasts.
- Inserts live forecast snapshots.

Workflow secrets use PG environment variables. No database URL or password is stored in the repository.

## Installation

Requirements: Python 3.11 or newer.

```powershell
cd C:\path\to\WeatherLens
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` only in the local environment. Configure:

```text
PGHOST=
PGPORT=5432
PGDATABASE=
PGUSER=
PGPASSWORD=
PGSSLMODE=require
APP_PGUSER=
APP_PGPASSWORD=
WEATHERLENS_ADMIN_USERNAME=admin
WEATHERLENS_ADMIN_PASSWORD=
```

Set `WEATHERLENS_ADMIN_PASSWORD` in `.env` before signing in. The local demo
username is `admin`; choose a strong unique password before deploying. Do not
commit `.env` or screenshots containing credentials.

## Execution

Run the dashboard:

```powershell
streamlit run streamlit_app.py
```

Create tables:

```powershell
python -m database.create_tables
```

Collect and ingest live forecasts:

```powershell
python -m collectors.multi_model_forecast
python -m database.ingest_live_forecasts
```

Run historical preparation:

```powershell
python -m collectors.historical_data_pipeline
python -m processing.json_to_csv
python -m processing.match_forecast_era5
python -m analytics.forecast_metrics
python -m analytics.anomaly_detection
python -m alerts.alert_manager
```

## Testing

Run:

```powershell
python -m pytest -q
```

Verified result:

```text
45 passed, 1 skipped in 19.81 seconds
```

See [testing report](docs/testing_report.md).

## Limitations and future improvements

- ERA5 matches do not include lead-time fields, so lead-time-specific metrics are not shown.
- Airport METAR station verification is not connected.
- Anomaly baselines depend on the available ERA5 sample set.
- Live alert checks are session-only and do not send email, SMS, or push notifications.
- Database backup/restore automation is provider-dependent and should be documented for the selected cloud account.
- Trust scores are project-defined ±2 C measures, not verified operational accuracy.
- Future work: station observation ingestion, lead-time bias analysis, alert delivery, dashboard caching, continuous integration tests, and automated database backups.

## Documentation

- [Architecture](docs/architecture.md)
- [Database design](docs/database_design.md)
- [Testing report](docs/testing_report.md)
- [Deployment guide](docs/deployment_guide.md)

## Screenshots

Screenshots are stored in [screenshots/](screenshots/). They do not contain database URLs, passwords, API secrets, or account credentials.
