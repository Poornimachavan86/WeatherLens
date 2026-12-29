
import requests
import json

# ==========================================
# WEATHERLENS - CURRENT WEATHER COLLECTOR
# ==========================================

API_URL = "https://api.open-meteo.com/v1/forecast"

# Hyderabad coordinates
LOCATION = {
    "city": "Hyderabad",
    "latitude": 17.3850,
    "longitude": 78.4867
}

# Weather information we want
params = {
    "latitude": LOCATION["latitude"],
    "longitude": LOCATION["longitude"],
    "current": [
        "temperature_2m",
        "relative_humidity_2m",
        "apparent_temperature",
        "precipitation",
        "rain",
        "weather_code",
        "cloud_cover",
        "wind_speed_10m",
        "wind_direction_10m",
        "wind_gusts_10m"
    ],
    "timezone": "Asia/Kolkata"
}


def get_current_weather():

    print("\n======================================")
    print("       WEATHERLENS")
    print("   LIVE WEATHER MONITORING")
    print("======================================")

    print(f"\nFetching weather for {LOCATION['city']}...")

    try:
        response = requests.get(
            API_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        current = data["current"]
        units = data["current_units"]

        print("\nAPI CONNECTION: SUCCESS")

        print("\n---------- WEATHER DETAILS ----------")

        print(f"City: {LOCATION['city']}")
        print(f"Latitude: {LOCATION['latitude']}")
        print(f"Longitude: {LOCATION['longitude']}")

        print(f"\nDate and Time: {current['time']}")

        print(
            f"Temperature: {current['temperature_2m']} "
            f"{units['temperature_2m']}"
        )

        print(
            f"Feels Like: {current['apparent_temperature']} "
            f"{units['apparent_temperature']}"
        )

        print(
            f"Humidity: {current['relative_humidity_2m']} "
            f"{units['relative_humidity_2m']}"
        )

        print(
            f"Rainfall: {current['rain']} "
            f"{units['rain']}"
        )

        print(
            f"Precipitation: {current['precipitation']} "
            f"{units['precipitation']}"
        )

        print(
            f"Cloud Cover: {current['cloud_cover']} "
            f"{units['cloud_cover']}"
        )

        print(
            f"Wind Speed: {current['wind_speed_10m']} "
            f"{units['wind_speed_10m']}"
        )

        print(
            f"Wind Direction: {current['wind_direction_10m']} "
            f"{units['wind_direction_10m']}"
        )

        print(
            f"Wind Gusts: {current['wind_gusts_10m']} "
            f"{units['wind_gusts_10m']}"
        )

        print(
            f"Weather Code: {current['weather_code']}"
        )

        print("\n---------- CONNECTION DETAILS ----------")

        print(f"Timezone: {data['timezone']}")
        print("Weather data source: Open-Meteo")

        print("\nWEATHERLENS: DATA FETCHED SUCCESSFULLY!")

    except requests.exceptions.RequestException as error:

        print("\nAPI CONNECTION FAILED!")
        print(f"Error: {error}")

    except (KeyError, ValueError) as error:

        print("\nDATA PROCESSING ERROR!")
        print(f"Error: {error}")


if __name__ == "__main__":
    get_current_weather()
