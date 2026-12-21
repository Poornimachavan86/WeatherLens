
import json
import glob
from pathlib import Path
from datetime import datetime

from database.db import get_connection


RAW_FOLDER = Path("data/raw")


def get_latest_file():

    files = sorted(
        glob.glob(
            str(RAW_FOLDER / "weather_forecasts_*.json")
        )
    )

    if not files:
        raise FileNotFoundError(
            "No live forecast JSON file found."
        )

    return files[-1]


def main():

    file_path = get_latest_file()

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    rows = []

    for result in data["results"]:

        hourly = result["hourly"]

        for index, timestamp in enumerate(hourly["time"]):

            def value(name):

                values = hourly.get(name, [])

                if index >= len(values):
                    return None

                return values[index]

            rows.append((
                result["city"],
                result["model_name"],
                result["model_id"],
                result["forecast_generated_at"],
                timestamp,
                value("temperature_2m"),
                value("relative_humidity_2m"),
                value("precipitation_probability"),
                value("precipitation"),
                value("wind_speed_10m")
            ))

    sql = """
        INSERT INTO forecast_snapshots (
            city,
            model_name,
            model_id,
            forecast_generated_at,
            valid_time,
            temperature,
            humidity,
            precipitation_probability,
            precipitation,
            wind_speed
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
        ON CONFLICT (
            city,
            model_id,
            forecast_generated_at,
            valid_time
        )
        DO NOTHING
    """

    with get_connection("weatherlens") as connection:

        with connection.cursor() as cursor:

            cursor.executemany(sql, rows)

    print("Forecast rows submitted:", len(rows))
    print("Azure forecast upload completed!")


if __name__ == "__main__":
    main()
