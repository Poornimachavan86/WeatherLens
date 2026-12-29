"""Uses small synthetic readings; no network needed."""
import pandas as pd

from accuracy import compare, humidity_from_dewpoint, observations_frame, score


def test_humidity_formula():
    assert round(humidity_from_dewpoint(25, 25)) == 100
    assert 52 <= humidity_from_dewpoint(30, 20) <= 58


def test_missing_readings_are_skipped():
    assert observations_frame([{"obsTime": 0, "temp": 30, "dewp": None}]).empty


def test_pairs_and_scores():
    obs = observations_frame([{"obsTime": 0, "temp": 30, "dewp": 20}])
    model = pd.DataFrame({"time": pd.to_datetime(["1970-01-01 00:00", "1970-01-01 03:00"]),
                          "model_temp": [33.0, 30.0], "model_rh": [55.0, 55.0]})
    result = score(compare(obs, model))
    assert (result["samples"], result["temp_hit"], result["rh_hit"]) == (1, 0, 100)
