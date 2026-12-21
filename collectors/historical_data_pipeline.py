
import requests
import json
from pathlib import Path
from datetime import date, timedelta, datetime

# ==========================================
# WEATHERLENS - HISTORICAL DATA PIPELINE
# ==========================================

HISTORICAL_FORECAST_URL = (
    "https://historical-forecast-api.open-meteo.com/v1/forecast"
)

ERA5_URL = "https://archive-api.open-meteo.com/v1/archive"

CITIES = {
    "Hyderabad": {
        "latitude": 17.3850,
        "longitude": 78.4867
    },
    "Mumbai": {
        "latitude": 19.0760,
        "longitude": 72.8777
    },
    "Delhi": {
        "latitude": 28.6139,
        "longitude": 77.2090
    },
    "Chennai": {
        "latitude": 13.0827,
        "longitude": 80.2707
    }
}

MODELS = {
    "ECMWF IFS": "ecmwf_ifs",
    "NOAA GFS Global": "ncep_gfs_global"
}

# Common variables that we can compare
# across forecast and ERA5 datasets.
HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m"
]

TIMEZONE = "Asia/Kolkata"


def get_date_range():

    # ERA5 is published with a delay.
    # Use a 7-day safety buffer.
    end_date = date.today() - timedelta(days=7)

    # 30 calendar days, including end_date.
    start_date = end_date - timedelta(days=29)

    return start_date.isoformat(), end_date.isoformat()


def request_weather(url, params):

    response = requests.get(
        url,
        params=params,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    if "hourly" not in data:
        raise ValueError(
            "Hourly data missing from API response."
        )

    if not data["hourly"].get("time"):
        raise ValueError(
            "API returned no hourly timestamps."
        )

    return data


def collect_historical_forecast(
    city,
    coordinates,
    model_name,
    model_id,
    start_date,
    end_date
):

    params = {
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ",".join(HOURLY_VARIABLES),
        "models": model_id,
        "timezone": TIMEZONE
    }

    data = request_weather(
        HISTORICAL_FORECAST_URL,
        params
    )

    return {
        "city": city,
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "dataset_type": "historical_forecast",
        "model_name": model_name,
        "model_id": model_id,
        "start_date": start_date,
        "end_date": end_date,
        "timezone": data.get("timezone"),
        "hourly_units": data.get("hourly_units", {}),
        "hourly": data["hourly"]
    }


def collect_era5(city, coordinates, start_date, end_date):

    params = {
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ",".join(HOURLY_VARIABLES),
        "models": "era5",
        "timezone": TIMEZONE
    }

    data = request_weather(
        ERA5_URL,
        params
    )

    return {
        "city": city,
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "dataset_type": "reanalysis_reference",
        "reference_name": "ERA5",
        "model_id": "era5",
        "start_date": start_date,
        "end_date": end_date,
        "timezone": data.get("timezone"),
        "hourly_units": data.get("hourly_units", {}),
        "hourly": data["hourly"]
    }


def save_json(data, filename):

    output_folder = Path("data") / "raw"
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / filename

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )

    return output_file


def main():

    start_date, end_date = get_date_range()

    print("\n==========================================")
    print("             WEATHERLENS")
    print("       HISTORICAL DATA PIPELINE")
    print("==========================================")

    print(f"\nDate range: {start_date} to {end_date}")
    print(f"Cities: {len(CITIES)}")
    print(f"Forecast models: {len(MODELS)}")

    forecast_results = []
    forecast_failures = []

    era5_results = []
    era5_failures = []

    total_forecast_requests = len(CITIES) * len(MODELS)
    completed = 0

    # ======================================
    # PART 1: HISTORICAL FORECAST COLLECTION
    # ======================================

    print("\n\n========== HISTORICAL FORECASTS ==========")

    for city, coordinates in CITIES.items():

        print(f"\nCITY: {city}")

        for model_name, model_id in MODELS.items():

            completed += 1

            print(
                f"\n[{completed}/{total_forecast_requests}] "
                f"{model_name}"
            )

            try:

                result = collect_historical_forecast(
                    city,
                    coordinates,
                    model_name,
                    model_id,
                    start_date,
                    end_date
                )

                forecast_results.append(result)

                print("STATUS: SUCCESS")
                print(
                    "Hourly records:",
                    len(result["hourly"]["time"])
                )

            except Exception as error:

                forecast_failures.append({
                    "city": city,
                    "model": model_name,
                    "model_id": model_id,
                    "error": str(error)
                })

                print("STATUS: FAILED")
                print("ERROR:", error)

    # ======================================
    # PART 2: ERA5 REFERENCE COLLECTION
    # ======================================

    print("\n\n========== ERA5 REFERENCE DATA ==========")

    for city, coordinates in CITIES.items():

        print(f"\nFetching ERA5 for {city}...")

        try:

            result = collect_era5(
                city,
                coordinates,
                start_date,
                end_date
            )

            era5_results.append(result)

            print("STATUS: SUCCESS")
            print(
                "Hourly records:",
                len(result["hourly"]["time"])
            )

        except Exception as error:

            era5_failures.append({
                "city": city,
                "reference": "ERA5",
                "error": str(error)
            })

            print("STATUS: FAILED")
            print("ERROR:", error)

    # ======================================
    # PART 3: SAVE DATASETS SEPARATELY
    # ======================================

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    forecast_output = {
        "project": "WeatherLens",
        "dataset_type": "historical_forecasts",
        "collected_at": datetime.now().astimezone().isoformat(),
        "start_date": start_date,
        "end_date": end_date,
        "successful_requests": len(forecast_results),
        "failed_requests": len(forecast_failures),
        "results": forecast_results,
        "failures": forecast_failures
    }

    era5_output = {
        "project": "WeatherLens",
        "dataset_type": "ERA5_reanalysis_reference",
        "collected_at": datetime.now().astimezone().isoformat(),
        "start_date": start_date,
        "end_date": end_date,
        "successful_requests": len(era5_results),
        "failed_requests": len(era5_failures),
        "results": era5_results,
        "failures": era5_failures
    }

    forecast_file = save_json(
        forecast_output,
        f"historical_forecasts_{timestamp}.json"
    )

    era5_file = save_json(
        era5_output,
        f"era5_reference_{timestamp}.json"
    )

    # ======================================
    # PART 4: FINAL SUMMARY
    # ======================================

    print("\n\n==========================================")
    print("             FINAL SUMMARY")
    print("==========================================")

    print("\nHISTORICAL FORECASTS")
    print("Total expected:", total_forecast_requests)
    print("Successful:", len(forecast_results))
    print("Failed:", len(forecast_failures))
    print("File:", forecast_file)

    print("\nERA5 REFERENCE")
    print("Total expected:", len(CITIES))
    print("Successful:", len(era5_results))
    print("Failed:", len(era5_failures))
    print("File:", era5_file)

    print("\n==========================================")
    print("      WEATHERLENS COLLECTION FINISHED")
    print("==========================================")


if __name__ == "__main__":
    main()
