# WeatherLens Database Design

## Database platform

The implementation uses a PostgreSQL-compatible cloud database and `psycopg`. Local `.env` or Streamlit secrets supply:

- `PGHOST`
- `PGPORT`
- `PGDATABASE`
- `PGUSER`
- `PGPASSWORD`
- `PGSSLMODE`

The dashboard can use `APP_PGUSER` and `APP_PGPASSWORD` for a restricted read-only role. The Supabase project may provide PostgreSQL hosting and authentication, but database credentials must remain secret.

## Tables

### `forecast_snapshots`

Stores each collected hourly model forecast.

| Column | Purpose |
|---|---|
| `id` | Surrogate primary key |
| `city` | Monitored or collected city |
| `model_name` | Human-readable model name |
| `model_id` | Provider model identifier |
| `forecast_generated_at` | Collection time |
| `valid_time` | Forecast timestamp |
| Weather fields | Temperature, humidity, precipitation probability, precipitation, and wind |
| `created_at` | Insert time |

A uniqueness constraint prevents duplicate city/model/generation/valid-time combinations.

### `weather_evaluation`

Stores matched forecast and ERA5 values.

The table contains city, model, valid time, forecast/reference temperature, humidity, precipitation, wind speed, temperature error, and absolute temperature error. A uniqueness constraint covers city, model, and valid time.

### `weather_alerts`

Stores city, model, alert type, severity, message, forecast validity time, and creation time.

### `system_runs`

Stores pipeline job name, status, processed record count, error message, start time, and completion time.

## Access model

Writer operations use `PGUSER` and `PGPASSWORD` for table creation and ingestion. Dashboard reads use `APP_PGUSER` and `APP_PGPASSWORD`; `get_read_connection()` also sets `default_transaction_read_only=on`.

The dashboard allows only:

- `forecast_snapshots`
- `weather_evaluation`
- `weather_alerts`
- `system_runs`

## Data flow

1. GitHub Actions runs the multi-model collector.
2. Raw JSON is saved in `data/raw/`.
3. `database.ingest_live_forecasts` expands hourly arrays into rows.
4. `forecast_snapshots` stores each model forecast.
5. Historical processing creates matched CSV and metrics.
6. Streamlit reads approved local CSVs and database tables.

## Backup and restore

The repository does not include a provider backup script or credentials. Before deployment, configure database-level backups and restore testing in the selected PostgreSQL/Supabase provider console.

Recommended evidence:

- Enable point-in-time or scheduled backups.
- Record a restore test date and retention setting.
- Never capture connection URLs or passwords in screenshots.
