
import json
from pathlib import Path


DATA_FOLDER = Path("data/raw")


def test_historical_forecast_file():
    files = list(
        DATA_FOLDER.glob("historical_forecasts_*.json")
    )

    assert files, "Historical forecast file missing"

    data = json.loads(
        files[-1].read_text(encoding="utf-8")
    )

    assert data["successful_requests"] == 8
    assert data["failed_requests"] == 0
    assert len(data["results"]) == 8


def test_era5_reference_file():
    files = list(
        DATA_FOLDER.glob("era5_reference_*.json")
    )

    assert files, "ERA5 reference file missing"

    data = json.loads(
        files[-1].read_text(encoding="utf-8")
    )

    assert data["successful_requests"] == 4
    assert data["failed_requests"] == 0
    assert len(data["results"]) == 4


def test_all_historical_datasets():
    forecast_files = list(
        DATA_FOLDER.glob("historical_forecasts_*.json")
    )

    era5_files = list(
        DATA_FOLDER.glob("era5_reference_*.json")
    )

    assert forecast_files
    assert era5_files

    forecast = json.loads(
        forecast_files[-1].read_text(encoding="utf-8")
    )

    era5 = json.loads(
        era5_files[-1].read_text(encoding="utf-8")
    )

    cities = {
        "Hyderabad",
        "Mumbai",
        "Delhi",
        "Chennai"
    }

    forecast_cities = {
        item["city"] for item in forecast["results"]
    }

    era5_cities = {
        item["city"] for item in era5["results"]
    }

    assert forecast_cities == cities
    assert era5_cities == cities


def test_hourly_data_consistency():
    files = list(
        DATA_FOLDER.glob("historical_forecasts_*.json")
    )

    data = json.loads(
        files[-1].read_text(encoding="utf-8")
    )

    for result in data["results"]:

        hourly = result["hourly"]
        timestamps = hourly["time"]

        assert len(timestamps) == 720

        for variable, values in hourly.items():

            assert len(values) == len(timestamps), (
                f"Mismatch in {result['city']}: {variable}"
            )
