
import json
import glob
from pathlib import Path
from datetime import datetime, timedelta, timezone

import pandas as pd


RAW_FOLDER = Path("data/raw")
PROCESSED_FOLDER = Path("data/processed")
ALERT_FOLDER = Path("alerts")

RULES_FILE = Path("config/alert_rules.json")
STATE_FILE = ALERT_FOLDER / "alert_state.json"
OUTPUT_FILE = PROCESSED_FOLDER / "weather_alerts.csv"


def latest_file(pattern):

    files = sorted(glob.glob(pattern))

    if not files:
        raise FileNotFoundError(pattern)

    return files[-1]


def load_json(path, default):

    if not path.exists():
        return default

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):

    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def load_forecasts():

    path = latest_file(
        str(RAW_FOLDER / "weather_forecasts_*.json")
    )

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)["results"]


def generate_alerts(forecasts, rules):

    records = []
    temperature_rules = rules["temperature"]
    rainfall_rules = rules["rainfall"]
    wind_rules = rules["wind_speed"]

    for result in forecasts:

        city = result["city"]
        model = result["model_name"]
        hourly = result["hourly"]

        for index, timestamp in enumerate(hourly["time"]):

            temperature = hourly["temperature_2m"][index]
            precipitation = hourly["precipitation"][index]
            wind_speed = hourly["wind_speed_10m"][index]

            def add_alert(alert_type, severity, message):

                records.append({
                    "city": city,
                    "model_name": model,
                    "timestamp": timestamp,
                    "alert_type": alert_type,
                    "severity": severity,
                    "message": message
                })

            if temperature_rules["enabled"] and temperature is not None:

                if temperature >= temperature_rules["high_celsius"]:

                    add_alert(
                        "HIGH_TEMPERATURE",
                        "HIGH",
                        f"Forecast temperature is {temperature} C"
                    )

                elif temperature <= temperature_rules["low_celsius"]:

                    add_alert(
                        "LOW_TEMPERATURE",
                        "MEDIUM",
                        f"Forecast temperature is {temperature} C"
                    )

            if rainfall_rules["enabled"] and precipitation is not None:

                if precipitation >= rainfall_rules["high_mm"]:

                    add_alert(
                        "HEAVY_PRECIPITATION",
                        "HIGH",
                        f"Forecast precipitation is {precipitation} mm"
                    )

            if wind_rules["enabled"] and wind_speed is not None:

                if wind_speed >= wind_rules["high_kmh"]:

                    add_alert(
                        "HIGH_WIND",
                        "HIGH",
                        f"Forecast wind speed is {wind_speed} km/h"
                    )

    anomaly_file = PROCESSED_FOLDER / "weather_anomalies.csv"

    if rules["anomaly"]["enabled"] and anomaly_file.exists():

        anomalies = pd.read_csv(anomaly_file)

        for _, row in anomalies.iterrows():

            add = {
                "city": row["city"],
                "model_name": row["model_name"],
                "timestamp": row["timestamp"],
                "alert_type": "UNUSUAL_WEATHER",
                "severity": "MEDIUM",
                "message": (
                    "Statistical weather anomaly detected. "
                    f"Forecast temperature: {row['forecast_temperature']} C"
                )
            }

            records.append(add)

    return records


def apply_cooldown(records, state, cooldown_minutes):

    now = datetime.now(timezone.utc)

    accepted = []

    for record in records:

        key = "|".join([
            record["city"],
            record["model_name"],
            record["alert_type"]
        ])

        previous = state.get(key)

        if previous:

            previous_time = datetime.fromisoformat(previous)

            if previous_time.tzinfo is None:
                previous_time = previous_time.replace(
                    tzinfo=timezone.utc
                )

            if now - previous_time < timedelta(
                minutes=cooldown_minutes
            ):
                continue

        state[key] = now.isoformat()
        accepted.append(record)

    return accepted


def main():

    print("\n======================================")
    print(" WEATHERLENS ALERT MANAGER")
    print("======================================")

    rules = load_json(RULES_FILE, {})
    state = load_json(STATE_FILE, {})

    forecasts = load_forecasts()

    generated = generate_alerts(
        forecasts,
        rules
    )

    accepted = apply_cooldown(
        generated,
        state,
        rules["cooldown_minutes"]
    )

    save_json(STATE_FILE, state)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    new_alerts = pd.DataFrame(accepted)

    if OUTPUT_FILE.exists() and not new_alerts.empty:

        old_alerts = pd.read_csv(OUTPUT_FILE)

        new_alerts = pd.concat(
            [old_alerts, new_alerts],
            ignore_index=True
        )

    if not new_alerts.empty:

        new_alerts.to_csv(
            OUTPUT_FILE,
            index=False
        )

    print("Forecast combinations:", len(forecasts))
    print("Generated alert candidates:", len(generated))
    print("New alerts after cooldown:", len(accepted))
    print("Alert file:", OUTPUT_FILE)

    print("\nALERT MANAGER COMPLETED!")


if __name__ == "__main__":
    main()
