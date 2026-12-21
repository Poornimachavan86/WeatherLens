
import requests
import json
from pathlib import Path
from datetime import date, timedelta, datetime

API_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"

# First test: Hyderabad only
CITY = {
    "name": "Hyderabad",
    "latitude": 17.3850,
    "longitude": 78.4867
}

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


def fetch_historical_forecast(model_name, model_id, start_date, end_date):

    params = {
        "latitude": CITY["latitude"],
        "longitude": CITY["longitude"],
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ",".join(HOURLY_VARIABLES),
        "models": model_id,
        "timezone": "Asia/Kolkata"
    }

    response = requests.get(API_URL, params=params, timeout=120)
    response.raise_for_status()

    data = response.json()

    if "hourly" not in data or not data["hourly"].get("time"):
        raise ValueError("No historical forecast data returned.")

    return {
        "city": CITY["name"],
        "latitude": CITY["latitude"],
        "longitude": CITY["longitude"],
        "model_name": model_name,
        "model_id": model_id,
        "start_date": start_date,
        "end_date": end_date,
        "timezone": data.get("timezone"),
        "collected_at": datetime.now().astimezone().isoformat(),
        "hourly_units": data.get("hourly_units", {}),
        "hourly": data["hourly"]
    }


def main():

    # Collect three complete previous days
    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=2)

    start = start_date.isoformat()
    end = end_date.isoformat()

    print("\n==========================================")
    print("       WEATHERLENS HISTORICAL DATA")
    print("==========================================")
    print(f"City: {CITY['name']}")
    print(f"From: {start}")
    print(f"To:   {end}")

    results = []
    failures = []

    for model_name, model_id in MODELS.items():

        print(f"\nFetching {model_name}...")

        try:
            result = fetch_historical_forecast(
                model_name,
                model_id,
                start,
                end
            )

            results.append(result)

            print("STATUS: SUCCESS")
            print(f"Model: {model_id}")
            print(f"Hourly records: {len(result['hourly']['time'])}")
            print(f"First timestamp: {result['hourly']['time'][0]}")
            print(f"Last timestamp: {result['hourly']['time'][-1]}")

        except (requests.exceptions.RequestException,
                ValueError, KeyError) as error:

            failures.append({
                "model": model_name,
                "model_id": model_id,
                "error": str(error)
            })

            print("STATUS: FAILED")
            print(f"Error: {error}")

    output_folder = Path("data") / "raw"
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / (
        f"historical_hyderabad_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )

    output_data = {
        "project": "WeatherLens",
        "city": CITY["name"],
        "start_date": start,
        "end_date": end,
        "successful_models": len(results),
        "failed_models": len(failures),
        "results": results,
        "failures": failures
    }

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(output_data, file, indent=4, ensure_ascii=False)

    print("\n==========================================")
    print("             FINAL SUMMARY")
    print("==========================================")
    print(f"Successful models: {len(results)}")
    print(f"Failed models: {len(failures)}")
    print(f"Saved file: {output_file}")
    print("\nHISTORICAL COLLECTION FINISHED!")


if __name__ == "__main__":
    main()
