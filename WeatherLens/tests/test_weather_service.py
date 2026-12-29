import pandas as pd
import pytest

import weather_service
from app_pages.shared import (
    compass_direction,
    coverage_frame,
    format_local_time,
    location_option_label,
)
from dashboard_utils import calculate_evaluation_metrics
from weather_service import (
    WORLD_LOCATIONS,
    daily_frame,
    hourly_frame,
    locations_for_region,
    weather_description,
)


def test_trust_score_requires_at_least_100_valid_pairs():
    data = pd.DataFrame(
        {
            "city": ["Hyderabad"] * 100,
            "model_name": ["ECMWF IFS"] * 100,
            "temperature_2m": [1.0] * 100,
            "era5_temperature_2m": [0.0] * 100,
        }
    )

    metrics = calculate_evaluation_metrics(data)

    assert metrics.loc[0, "Valid pairs"] == 100
    assert metrics.loc[0, "Trust score"] == 100.0
    assert metrics.loc[0, "Trust status"] == "Available"


def test_trust_score_is_not_reported_below_sample_threshold():
    data = pd.DataFrame(
        {
            "city": ["Hyderabad"] * 99,
            "model_name": ["ECMWF IFS"] * 99,
            "temperature_2m": [1.0] * 99,
            "era5_temperature_2m": [0.0] * 99,
        }
    )

    metrics = calculate_evaluation_metrics(data)

    assert metrics.loc[0, "Valid pairs"] == 99
    assert pd.isna(metrics.loc[0, "Trust score"])
    assert metrics.loc[0, "Trust status"] == "Not enough data"


def test_hourly_frame_rejects_misaligned_provider_arrays():
    with pytest.raises(ValueError, match="incomplete"):
        hourly_frame(
            {
                "hourly": {
                    "time": ["2026-12-22T00:00", "2026-12-22T01:00"],
                    "temperature_2m": [20.0],
                }
            }
        )


def test_daily_frame_rejects_misaligned_provider_arrays():
    with pytest.raises(ValueError, match="incomplete"):
        daily_frame(
            {
                "daily": {
                    "time": ["2026-12-22", "2026-12-23"],
                    "weather_code": [1],
                    "temperature_2m_max": [20.0, 21.0],
                    "temperature_2m_min": [10.0, 11.0],
                    "precipitation_sum": [0.0, 0.0],
                    "precipitation_probability_max": [0, 0],
                }
            }
        )


def test_forecast_rejects_coordinates_outside_valid_ranges():
    with pytest.raises(ValueError, match="valid range"):
        weather_service.fetch_forecast(91, 0)


def test_geocoder_option_includes_coordinates_for_duplicate_place_names():
    first = {
        "name": "Springfield",
        "admin1": "Illinois",
        "country": "United States",
        "latitude": 39.78,
        "longitude": -89.64,
    }
    second = {
        "name": "Springfield",
        "admin1": "Massachusetts",
        "country": "United States",
        "latitude": 42.10,
        "longitude": -72.59,
    }

    assert location_option_label(first) != location_option_label(second)
    assert "39.780, -89.640" in location_option_label(first)


def test_compass_direction_handles_wraparound_and_missing_values():
    assert compass_direction(0) == "N"
    assert compass_direction(359) == "N"
    assert compass_direction(None) == "—"


def test_local_time_is_formatted_for_reading():
    assert format_local_time("2026-12-22T18:45") == "Tue, Dec 22 · 6:45 PM"


def test_weather_code_description_handles_unknown_values():
    assert weather_description(95) == "Thunderstorm"
    assert weather_description(999) == "Variable conditions"
    assert weather_description(None) == "Condition unavailable"


def test_africa_search_resolves_to_multiple_representative_cities():
    cities = locations_for_region("  AFRICA ")

    assert len(cities) == 4
    assert {city["name"] for city in cities} == {
        "Cairo",
        "Lagos",
        "Nairobi",
        "Cape Town",
    }


def test_region_lookup_does_not_invent_results_for_unknown_names():
    assert locations_for_region("Atlantis") == []
    assert locations_for_region(None) == []


def test_world_coverage_map_uses_eight_global_city_points():
    selected = WORLD_LOCATIONS[0]
    points = coverage_frame(
        selected,
        {"selected": {"current": {"temperature_2m": 22.0}}},
    )

    assert len(points) == 8
    assert points["name"].str.contains("New York").any()
    assert points["details"].str.contains("22.0").any()
