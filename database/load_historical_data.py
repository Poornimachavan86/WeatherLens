
from pathlib import Path

import pandas as pd

from database.db import get_connection


INPUT_FILE = (
    Path("data")
    / "processed"
    / "forecast_era5_matched.csv"
)


def clean_value(value):

    if pd.isna(value):
        return None

    return value


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    df = pd.read_csv(INPUT_FILE)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    rows = []

    for _, row in df.iterrows():

        rows.append((
            row["city"],
            row["model_name"],
            clean_value(row["timestamp"]),
            clean_value(row.get("temperature_2m")),
            clean_value(row.get("era5_temperature_2m")),
            clean_value(row.get("temperature_error")),
            clean_value(row.get("absolute_temperature_error")),
            clean_value(row.get("relative_humidity_2m")),
            clean_value(row.get("era5_relative_humidity_2m")),
            clean_value(row.get("precipitation")),
            clean_value(row.get("era5_precipitation")),
            clean_value(row.get("wind_speed_10m")),
            clean_value(row.get("era5_wind_speed_10m"))
        ))

    sql = """
        INSERT INTO weather_evaluation (
            city,
            model_name,
            valid_time,
            forecast_temperature,
            era5_temperature,
            temperature_error,
            absolute_temperature_error,
            forecast_humidity,
            era5_humidity,
            forecast_precipitation,
            era5_precipitation,
            forecast_wind_speed,
            era5_wind_speed
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s
        )
        ON CONFLICT (city, model_name, valid_time)
        DO UPDATE SET
            forecast_temperature = EXCLUDED.forecast_temperature,
            era5_temperature = EXCLUDED.era5_temperature,
            temperature_error = EXCLUDED.temperature_error,
            absolute_temperature_error =
                EXCLUDED.absolute_temperature_error
    """

    with get_connection("weatherlens") as connection:

        with connection.cursor() as cursor:

            cursor.executemany(sql, rows)

    print("Historical records processed:", len(rows))
    print("Azure database import completed!")


if __name__ == "__main__":
    main()
