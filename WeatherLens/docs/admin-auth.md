# WeatherLens Admin access

Public weather dashboards are read-only. The Admin page accepts one server-side
username and password configured through the local `.env` file or Streamlit
secrets. The password is not stored in the repository or Admin session.

The public navigation contains Overview, Place, and Admin sign-in. Analytics
Studio, Forecast evaluation, saved alerts, weather intelligence, and System
Health appear in navigation only after an Admin session is verified, and each
internal page checks authorization again before loading its data.

Forecast evaluation is not model training. The available forecast-to-ERA5
matched dataset is a four-city Indian pilot; WeatherLens does not calculate
global trust scores until matched evaluation data is available for additional
locations.

## Configure Admin credentials

Set these values in the local `.env` file or the deployment's Streamlit
secrets:

   ```text
   WEATHERLENS_ADMIN_USERNAME=admin
   WEATHERLENS_ADMIN_PASSWORD=your_admin_password
   ```

The local demo credentials are kept in the ignored local `.env` file, not in
source code. For a hosted deployment, replace the demo password with a unique,
strong secret configured in the hosting platform. This is a shared-password
gate intended for a single-user project demo, not production identity
management or a multi-user authentication system.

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

- Admin credentials are read from server-side environment variables or
  Streamlit secrets and are never included in the repository.
- Successful login creates an eight-hour server-side Streamlit session; the
  password is not retained in session state.
- The Admin page checks authorization itself as well as being hidden from
  public navigation.
- Public visitors can read the weather displayed in the dashboard, but the
  app exposes no public database write path. Data already displayed in a
  browser can still be copied or saved by its viewer.
