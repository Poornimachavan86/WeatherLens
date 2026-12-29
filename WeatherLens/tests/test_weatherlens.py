
import pytest


def test_weatherlens_project_exists():
    from pathlib import Path

    assert Path("database").exists()
    assert Path("collectors").exists()
    assert Path("data").exists()


def test_weather_data_directory_exists():
    from pathlib import Path

    assert Path("data/raw").exists()


def test_historical_json_exists():
    from pathlib import Path

    files = list(Path("data/raw").glob("historical_*.json"))

    assert len(files) > 0, "Historical weather JSON not found"


def test_forecast_json_exists():
    from pathlib import Path

    files = list(Path("data/raw").glob("weather_forecasts_*.json"))

    assert len(files) > 0, "Forecast JSON not found"


def test_database_module_exists():
    from database.db import get_connection

    assert callable(get_connection)


def test_city_configuration():
    import json
    from pathlib import Path

    city_file = Path("config/cities.json")

    if not city_file.exists():
        pytest.skip("City configuration file not created yet")

    cities = json.loads(city_file.read_text(encoding="utf-8"))

    assert len(cities) >= 4


def test_required_project_directories():
    from pathlib import Path

    directories = [
        "alerts",
        "analytics",
        "collectors",
        "config",
        "database",
        "processing",
        "tests"
    ]

    for directory in directories:
        assert Path(directory).is_dir()
