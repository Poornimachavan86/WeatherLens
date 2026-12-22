# WeatherLens Admin access

Public weather dashboards are read-only. System health is available only after
Supabase Auth verifies an account whose email is in the server-side
`WEATHERLENS_ADMIN_EMAILS` allowlist.

The public navigation contains Overview, Place, and Admin sign-in. Forecast
evaluation, saved alerts, weather intelligence, and System Health appear in
navigation only after an Admin session is verified, and each internal page
checks authorization again before loading its data.

Forecast evaluation is not model training. The available forecast-to-ERA5
matched dataset is a four-city Indian pilot; WeatherLens does not calculate
global trust scores until matched evaluation data is available for additional
locations.

## Configure Supabase Auth

1. In Supabase, enable email/password sign-in and create the administrator in
   **Authentication → Users**. Confirm the email address.
2. Set these values in the local `.env` file or the deployment's Streamlit
   secrets. Use the project URL and **anon/publishable key**, never the
   `service_role` key:

   ```text
   SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
   SUPABASE_ANON_KEY=your_anon_or_publishable_key
   WEATHERLENS_ADMIN_EMAILS=admin@example.com
   ```

   Multiple administrator emails can be comma-separated. The email check is
   case-insensitive. Keep `.env` and Streamlit secrets out of source control.

## Use a read-only database role

The Streamlit app does not use the database owner's credentials. In the
Supabase SQL Editor, create a unique password for this role and run the
following after replacing the password placeholder:

```sql
CREATE ROLE weatherlens_reader LOGIN PASSWORD 'replace-with-a-long-random-secret';
GRANT CONNECT ON DATABASE postgres TO weatherlens_reader;
GRANT USAGE ON SCHEMA public TO weatherlens_reader;
GRANT SELECT ON TABLE
    public.forecast_snapshots,
    public.weather_evaluation,
    public.weather_alerts,
    public.system_runs
TO weatherlens_reader;
ALTER ROLE weatherlens_reader SET default_transaction_read_only = on;
```

Set `APP_PGUSER=weatherlens_reader` and `APP_PGPASSWORD` to that unique
password in the app's server-side environment. `APP_PGHOST`, `APP_PGPORT`, and
`APP_PGDATABASE` fall back to their `PG*` counterparts. Keep the existing
owner credentials for table setup and scheduled data collectors; never use
them as the Streamlit app's read credentials.

If new tables are added to the Admin console, grant this role `SELECT` on only
those specific tables. Until the role and credentials are configured, database
health is reported as unavailable; public weather pages remain usable.

## Security behavior

- Admin passwords are sent over HTTPS directly from the Streamlit server to
  Supabase Auth and are not saved by WeatherLens.
- Access and refresh tokens stay in server-side Streamlit session state.
- The Admin page checks authorization itself as well as being hidden from
  public navigation.
- Public visitors can read the weather displayed in the dashboard, but the
  app exposes no public database write path. Data already displayed in a
  browser can still be copied or saved by its viewer.
