
from pathlib import Path
import pandas as pd


PROCESSED_FOLDER = Path("data") / "processed"


def main():

    forecast_files = sorted(
        PROCESSED_FOLDER.glob("historical_forecasts_*.csv")
    )

    era5_files = sorted(
        PROCESSED_FOLDER.glob("era5_reference_*.csv")
    )

    if not forecast_files or not era5_files:
        print("Required CSV files are missing.")
        print("Run the historical pipeline and CSV conversion first.")
        return

    forecasts = pd.read_csv(forecast_files[-1])
    era5 = pd.read_csv(era5_files[-1])

    forecasts["timestamp"] = pd.to_datetime(
        forecasts["timestamp"],
        errors="coerce"
    )

    era5["timestamp"] = pd.to_datetime(
        era5["timestamp"],
        errors="coerce"
    )

    # Select the matching ERA5 variables.
    reference = era5[
        [
            "city",
            "timestamp",
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "wind_speed_10m"
        ]
    ].copy()

    reference = reference.rename(
        columns={
            "temperature_2m": "era5_temperature_2m",
            "relative_humidity_2m": "era5_relative_humidity_2m",
            "precipitation": "era5_precipitation",
            "wind_speed_10m": "era5_wind_speed_10m"
        }
    )

    # Match using city and timestamp.
    matched = forecasts.merge(
        reference,
        on=["city", "timestamp"],
        how="inner",
        validate="many_to_one"
    )

    # Preserve missing values instead of treating them as zero.
    matched["temperature_error"] = (
        matched["temperature_2m"]
        - matched["era5_temperature_2m"]
    )

    matched["absolute_temperature_error"] = (
        matched["temperature_error"].abs()
    )

    output_file = (
        PROCESSED_FOLDER / "forecast_era5_matched.csv"
    )

    matched.to_csv(
        output_file,
        index=False,
        encoding="utf-8"
    )

    print("\n==========================================")
    print("       WEATHERLENS DATA MATCHING")
    print("==========================================")

    print("Forecast rows:", len(forecasts))
    print("ERA5 rows:", len(era5))
    print("Matched rows:", len(matched))

    print("\nRows by city and model:")

    print(
        matched.groupby(
            ["city", "model_name"]
        ).size()
    )

    print("\nMissing temperature matches:")

    print(
        matched["era5_temperature_2m"].isna().sum()
    )

    print("\nSaved:", output_file)


if __name__ == "__main__":
    main()
