
from database.db import get_connection


TABLES = [
    """
    CREATE TABLE IF NOT EXISTS forecast_snapshots (
        id BIGSERIAL PRIMARY KEY,
        city VARCHAR(100) NOT NULL,
        model_name VARCHAR(100) NOT NULL,
        model_id VARCHAR(100) NOT NULL,
        forecast_generated_at TIMESTAMPTZ NOT NULL,
        valid_time TIMESTAMP NOT NULL,
        temperature DOUBLE PRECISION,
        humidity DOUBLE PRECISION,
        precipitation_probability DOUBLE PRECISION,
        precipitation DOUBLE PRECISION,
        wind_speed DOUBLE PRECISION,
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (
            city, model_id,
            forecast_generated_at, valid_time
        )
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS weather_evaluation (
        id BIGSERIAL PRIMARY KEY,
        city VARCHAR(100) NOT NULL,
        model_name VARCHAR(100) NOT NULL,
        valid_time TIMESTAMP NOT NULL,
        forecast_temperature DOUBLE PRECISION,
        era5_temperature DOUBLE PRECISION,
        temperature_error DOUBLE PRECISION,
        absolute_temperature_error DOUBLE PRECISION,
        forecast_humidity DOUBLE PRECISION,
        era5_humidity DOUBLE PRECISION,
        forecast_precipitation DOUBLE PRECISION,
        era5_precipitation DOUBLE PRECISION,
        forecast_wind_speed DOUBLE PRECISION,
        era5_wind_speed DOUBLE PRECISION,
        UNIQUE(city, model_name, valid_time)
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS weather_alerts (
        id BIGSERIAL PRIMARY KEY,
        city VARCHAR(100) NOT NULL,
        model_name VARCHAR(100),
        alert_type VARCHAR(100) NOT NULL,
        severity VARCHAR(30) NOT NULL,
        message TEXT NOT NULL,
        forecast_valid_time TIMESTAMP,
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS system_runs (
        id BIGSERIAL PRIMARY KEY,
        job_name VARCHAR(100) NOT NULL,
        status VARCHAR(30) NOT NULL,
        records_processed INTEGER DEFAULT 0,
        error_message TEXT,
        started_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
        completed_at TIMESTAMPTZ
    );
    """
]


def main():
    print("SUPABASE DATABASE SETUP\n")

    with get_connection() as connection:
        print("Connection successful!")

        with connection.cursor() as cursor:

            for table_sql in TABLES:
                cursor.execute(table_sql)

    print("Tables created successfully!")


if __name__ == "__main__":
    main()
