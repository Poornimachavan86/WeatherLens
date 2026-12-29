# WeatherLens — Project Implementation Guide

## 1. Purpose
WeatherLens is a cloud-hosted weather intelligence dashboard. It retrieves live model-based weather conditions and forecasts for a searched place, shows short-range and seven-day trends, and provides administrator-only forecast evaluation, weather intelligence, and system-health pages.

## 2. Existing system inspected in the supplied ZIP
- Streamlit multipage application: public Overview and Place pages; protected Forecast Trust, Weather Intelligence, System Health, Analytics Studio and Admin sign-in pages.
- Open-Meteo geocoding, forecast and historical archive integrations.
- Global place search returns coordinates, administrative area, country and timezone; selected coordinates are used for forecasts and maps.
- Forecast collection, historical forecast collection, ERA5 reference data, forecast/ERA5 matching, metrics and anomaly processing modules.
- PostgreSQL connection layer with separate writer and read-only app credentials.
- Admin authentication, alert rules, GitHub Actions workflow, tests and deployment documentation.

## 3. Changes in this revision
1. Added a lightweight administrator audit trail for successful sign-in, failed sign-in and sign-out events. Events include UTC time, actor, action and a short detail; passwords are never written to the log.
2. Added an Audit Trail section to the protected System Health page, with a table and CSV export.
3. Improved the Overview humidity metric label and help text to identify it as relative humidity and explain why a high percentage can occur below 0°C.
4. Added an explicit data-source/interpretation note beside the current conditions. The dashboard continues to identify the forecast grid point and does not claim street-sensor precision.
5. Added this implementation guide and excluded local secrets, virtual environments, node_modules, Git internals and generated caches from the delivery ZIP.

## 4. Important weather-science clarification
Relative humidity is a ratio: actual water-vapour pressure divided by saturation vapour pressure at the same temperature, expressed as a percentage. It is not a measure of temperature. Therefore, 80% relative humidity at -4°C is physically possible. The screenshots compare different applications and possibly different timestamps, model grids and locations; they cannot by themselves prove that one reading is wrong. WeatherLens uses Open-Meteo model-grid values, not a street-level physical sensor. Always compare the same coordinates, timestamp, variable definition and provider before judging disagreement.

## 5. Location and map workflow
1. User enters a city, town or local place.
2. Open-Meteo geocoding returns candidate matches.
3. User chooses a result showing administrative details and latitude/longitude.
4. The selected latitude/longitude and timezone feed the forecast request.
5. The selected forecast grid point is shown in the dashboard and is included in the map coverage data. Coordinates identify the forecast point; they are not a guarantee of a property-level location.

## 6. Data, forecasting and accuracy evaluation
- Live current conditions and seven-day forecasts come from the Open-Meteo forecast endpoint.
- Historical observations/reanalysis are obtained from the Open-Meteo archive endpoint (ERA5-based archive data can lag current time).
- Forecast evaluation should match a stored forecast with later reference observations at the same coordinates and valid time. Report sample count, MAE, bias and metric-specific units.
- Do not advertise a blanket 95% accuracy target as achieved. Temperature, precipitation, wind and humidity have different error distributions and must be evaluated separately on a sufficiently large, time-separated test set. A trust score is not the same as percentage accuracy.
- Never use synthetic values as if they were live observations. Label simulations and test fixtures clearly.

## 7. Main application workflow
User search → geocoding match → coordinates/timezone → live forecast API → validation/dataframes → dashboard cards, charts and map → optional historical/archive pipeline → forecast/reference matching → metrics and anomaly detection → weather intelligence/alerts → admin review and system health.

## 8. Technology stack
Python; Streamlit; Pandas; Requests; Plotly/ECharts/pydeck components already used by the application; Open-Meteo APIs; PostgreSQL via psycopg; SQLite for the newly added local audit fallback; pytest; GitHub Actions; Streamlit Community Cloud; Azure PostgreSQL/Supabase configuration present in the project.

## 9. Cloud and security notes
- The application has a read-only PostgreSQL role for dashboard queries. Keep collection/write credentials separate from public app secrets.
- Never commit `.env` or `.streamlit/secrets.toml`. Configure secrets in the deployment platform.
- The audit trail added here uses a local SQLite file. Streamlit Community Cloud files may be ephemeral and instances may restart or scale. This is a demonstrator-level audit trail, not compliance-grade persistent logging. For production, use a managed persistent database/table with an insert-only audit role or an external log service, retention policy and access controls.
- Keep admin credentials in server-side secrets; do not hardcode them.
- WeatherLens is an informational forecast dashboard, not an official emergency-warning authority.

## 10. Testing plan
Run `python -m compileall -q .` and `pytest -q`. Then verify with live API calls for multiple locations: (a) search a local suburb and choose the correct administrative match; (b) confirm coordinates/timezone; (c) compare the current timestamp and temperature/humidity/wind values; (d) inspect the map marker; (e) refresh and verify data timestamp changes; (f) check seven-day/hourly charts; (g) sign in, sign out and inspect the audit trail; (h) test unavailable database/API behavior. Save provider response snapshots for repeatable regression tests, but label them as snapshots rather than live tests.

## 11. Cloud Computing syllabus connections (selected)
- Module 1/2: Streamlit Cloud public hosting and Azure/Supabase database services illustrate cloud architecture and multi-cloud integration.
- Module 3: Streamlit is the application platform; PostgreSQL is DBaaS; the app is delivered as a hosted software service.
- Module 4: Python dependencies and deployment packaging support container/cloud runtime concepts; Docker/Kubernetes should only be claimed as implemented if deployed and verified.
- Module 5: PostgreSQL DBaaS, SQL data storage, read-only access and data processing.
- Module 6: HTTPS API calls, DNS-based endpoints, database port 5432, public network firewall allowlisting and geospatial coordinates.
- Module 7: System Health, pipeline status, freshness, audit events and alerts.
- Module 8: Admin authentication, restricted database credentials, secret management and audit logging.
- Module 9: Streamlit multipage app development, API integration, testing and cloud deployment.
- Module 10: Multi-cloud data-service configuration and weather intelligence analytics.

## 12. Delivery limitations / next production steps
This revision does not claim 95% forecast accuracy, official warning certification, property-level weather precision, or durable audit storage on Streamlit Community Cloud. Before production use, add persistent audit storage, scheduled monitored ingestion, alert delivery channels, model-specific backtesting with confidence intervals, rate limiting, observability and security review. Compare global locations dynamically through the geocoder rather than treating a small representative city list as a complete world dataset.
