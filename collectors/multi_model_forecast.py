
import requests
import json
from pathlib import Path
from datetime import datetime

API_URL = "https://api.open-meteo.com/v1/forecast"

# Four cities selected for WeatherLens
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

# Two individual weather forecast models
MODELS = {
    "ECMWF IFS": "ecmwf_ifs",
    "NOAA GFS Global": "ncep_gfs_global"
}

HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation_probability",
    "precipitation",
    "wind_speed_10m"
]


def fetch_forecast(city, coordinates, model_name, model_id):

    params = {
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "hourly": ",".join(HOURLY_VARIABLES),
        "models": model_id,
        "forecast_days": 2,
        "timezone": "Asia/Kolkata"
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=60
    )

    response.raise_for_status()
    data = response.json()

    if "hourly" not in data or "time" not in data["hourly"]:
        raise ValueError("Hourly forecast data is missing.")

    hourly = data["hourly"]

    if not hourly["time"]:
        raise ValueError("The model returned no forecast timestamps.")

    return {
        "city": city,
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "model_name": model_name,
        "model_id": model_id,
        "timezone": data.get("timezone"),
        "forecast_generated_at": datetime.now().astimezone().isoformat(),
        "hourly_units": data.get("hourly_units", {}),
        "hourly": hourly
    }


def main():

    print("\n==========================================")
    print("             WEATHERLENS")
    print("       MULTI-MODEL FORECAST")
    print("==========================================")

    all_results = []
    failed_requests = []

    total = len(CITIES) * len(MODELS)
    completed = 0

    for city, coordinates in CITIES.items():

        print(f"\n\nCITY: {city}")
        print("------------------------------------------")

        for model_name, model_id in MODELS.items():

            completed += 1

            print(
                f"\n[{completed}/{total}] "
                f"Fetching {model_name}..."
            )

            try:
                result = fetch_forecast(
                    city,
                    coordinates,
                    model_name,
                    model_id
                )

                all_results.append(result)

                hourly = result["hourly"]
                units = result["hourly_units"]

                first_temperature = hourly["temperature_2m"][0]

                print("STATUS: SUCCESS")
                print(f"Model ID: {model_id}")
                print(f"Forecast hours: {len(hourly['time'])}")
                print(f"First forecast time: {hourly['time'][0]}")
                print(f"First temperature: {first_temperature} "
                      f"{units.get('temperature_2m', '')}")

            except (requests.exceptions.RequestException,
                    ValueError, KeyError) as error:

                failed_requests.append({
                    "city": city,
                    "model": model_name,
                    "error": str(error)
                })

                print("STATUS: FAILED")
                print(f"Error: {error}")

    # Create output folder automatically
    output_folder = Path("data") / "raw"
    output_folder.mkdir(parents=True, exist_ok=True)

    # Save all successful forecast results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output_file = output_folder / (
        f"weather_forecasts_{timestamp}.json"
    )

    output_data = {
        "project": "WeatherLens",
        "collected_at": datetime.now().astimezone().isoformat(),
        "cities_requested": len(CITIES),
        "models_requested": len(MODELS),
        "successful_forecasts": len(all_results),
        "failed_forecasts": len(failed_requests),
        "results": all_results,
        "failures": failed_requests
    }

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(output_data, file, indent=4, ensure_ascii=False)

    print("\n\n==========================================")
    print("             FINAL SUMMARY")
    print("==========================================")
    print(f"Total requests: {total}")
    print(f"Successful: {len(all_results)}")
    print(f"Failed: {len(failed_requests)}")
    print(f"Saved file: {output_file}")

    if failed_requests:
        print("\nSome forecasts could not be collected.")
        print("Check the error messages above.")

    print("\nWEATHERLENS: COLLECTION FINISHED!")


if __name__ == "__main__":
    main()
