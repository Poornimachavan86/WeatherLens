
import json
import glob
from pathlib import Path

import numpy as np
import pandas as pd


RAW_FOLDER = Path("data/raw")
PROCESSED_FOLDER = Path("data/processed")

OUTPUT_FILE = PROCESSED_FOLDER / "weather_anomalies.csv"

MINIMUM_BASELINE_SAMPLES = 10
Z_SCORE_THRESHOLD = 2.5


def get_latest_file(pattern):

    files = sorted(glob.glob(pattern))

    if not files:
        raise FileNotFoundError(
            f"No file found for pattern: {pattern}"
        )

    return files[-1]


def load_era5_baseline():

    file_path = get_latest_file(
        str(PROCESSED_FOLDER / "era5_reference_*.csv")
    )

    df = pd.read_csv(file_path)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    df["temperature_2m"] = pd.to_numeric(
        df["temperature_2m"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["city", "timestamp", "temperature_2m"]
    )

    # Compare similar hours of the day.
    # This avoids comparing daytime temperatures
    # directly against nighttime temperatures.
    df["hour"] = df["timestamp"].dt.hour

    return df


def load_latest_forecasts():

    file_path = get_latest_file(
        str(RAW_FOLDER / "weather_forecasts_*.json")
    )

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data["results"]


def calculate_baselines(era5):

    baselines = {}

    for (city, hour), group in era5.groupby(
        ["city", "hour"]
    ):

        values = group["temperature_2m"].dropna()

        if len(values) < MINIMUM_BASELINE_SAMPLES:
            continue

        baselines[(city, hour)] = {
            "mean": values.mean(),
            "std": values.std(ddof=1),
            "lower_percentile": values.quantile(0.05),
            "upper_percentile": values.quantile(0.95),
            "sample_count": len(values)
        }

    return baselines


def detect_anomalies(forecasts, baselines):

    anomaly_records = []

    for result in forecasts:

        city = result["city"]
        model = result["model_name"]

        hourly = result["hourly"]

        times = pd.to_datetime(
            hourly["time"],
            errors="coerce"
        )

        temperatures = hourly["temperature_2m"]

        for timestamp, temperature in zip(
            times, temperatures
        ):

            if pd.isna(timestamp) or pd.isna(temperature):
                continue

            hour = timestamp.hour

            baseline = baselines.get((city, hour))

            if baseline is None:
                continue

            mean = baseline["mean"]
            std = baseline["std"]

            z_score = (
                (temperature - mean) / std
                if pd.notna(std) and std > 0
                else np.nan
            )

            percentile_anomaly = (
                temperature < baseline["lower_percentile"]
                or temperature > baseline["upper_percentile"]
            )

            z_score_anomaly = (
                pd.notna(z_score)
                and abs(z_score) >= Z_SCORE_THRESHOLD
            )

            if percentile_anomaly or z_score_anomaly:

                anomaly_records.append({
                    "city": city,
                    "model_name": model,
                    "timestamp": timestamp,
                    "forecast_temperature": temperature,
                    "historical_mean": round(mean, 2),
                    "historical_lower_5_percent": round(
                        baseline["lower_percentile"], 2
                    ),
                    "historical_upper_95_percent": round(
                        baseline["upper_percentile"], 2
                    ),
                    "z_score": (
                        round(z_score, 3)
                        if pd.notna(z_score)
                        else None
                    ),
                    "percentile_anomaly": percentile_anomaly,
                    "z_score_anomaly": z_score_anomaly,
                    "baseline_sample_count": baseline["sample_count"]
                })

    return anomaly_records


def main():

    print("\n======================================")
    print(" WEATHERLENS ANOMALY DETECTION")
    print("======================================")

    era5 = load_era5_baseline()

    forecasts = load_latest_forecasts()

    print("ERA5 reference rows:", len(era5))
    print("Forecast combinations:", len(forecasts))

    baselines = calculate_baselines(era5)

    print("Historical baselines created:", len(baselines))

    anomalies = detect_anomalies(
        forecasts,
        baselines
    )

    output = pd.DataFrame(anomalies)

    PROCESSED_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    output.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nAnomalies detected:", len(output))
    print("Saved:", OUTPUT_FILE)

    if not output.empty:

        print("\nANOMALY DETAILS")

        print(
            output[
                [
                    "city",
                    "model_name",
                    "timestamp",
                    "forecast_temperature",
                    "z_score"
                ]
            ].to_string(index=False)
        )

    print("\nANOMALY DETECTION COMPLETED!")


if __name__ == "__main__":
    main()
