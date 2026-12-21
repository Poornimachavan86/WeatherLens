
import json
from pathlib import Path


DATA_FOLDER = Path("data") / "raw"


def verify_file(file_path):

    print("\n--------------------------------------")
    print("FILE:", file_path.name)
    print("--------------------------------------")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    print("Date range:", data["start_date"], "to", data["end_date"])
    print("Successful:", data["successful_requests"])
    print("Failed:", data["failed_requests"])

    print("\nCITY | DATASET | RECORDS | VARIABLES")

    for result in data["results"]:

        hourly = result["hourly"]

        city = result["city"]
        dataset = result.get(
            "model_name",
            result.get("reference_name")
        )

        timestamps = hourly.get("time", [])

        print(
            city,
            "|",
            dataset,
            "|",
            len(timestamps),
            "|",
            len(hourly)
        )

        # Check that every variable has the same
        # number of values as the timestamp array.
        for variable, values in hourly.items():

            if variable == "time":
                continue

            if len(values) != len(timestamps):

                print(
                    "DATA LENGTH ERROR:",
                    city,
                    variable
                )

    if data["failures"]:
        print("\nFAILURES:")
        for failure in data["failures"]:
            print(failure)


def main():

    forecast_files = sorted(
        DATA_FOLDER.glob("historical_forecasts_*.json")
    )

    era5_files = sorted(
        DATA_FOLDER.glob("era5_reference_*.json")
    )

    if not forecast_files:
        print("No historical forecast file found.")
        return

    if not era5_files:
        print("No ERA5 reference file found.")
        return

    latest_forecast = forecast_files[-1]
    latest_era5 = era5_files[-1]

    print("\n========== WEATHERLENS DATA CHECK ==========")

    verify_file(latest_forecast)
    verify_file(latest_era5)

    print("\n========== VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
