"""Synthetic values; no network needed."""
from insights import distance_km, forecast_alerts


def test_alerts_fire_only_past_thresholds():
    daily = {"time": ["2026-05-01", "2026-05-02"], "temperature_2m_max": [42, 30],
             "temperature_2m_min": [28, 20], "precipitation_sum": [0, 70]}
    assert forecast_alerts(daily) == ["2026-05-01: Heat, 42 °C", "2026-05-02: Heavy rain, 70 mm"]


def test_distance():
    assert 600 < distance_km(17.38, 78.48, 19.07, 72.87) < 640
