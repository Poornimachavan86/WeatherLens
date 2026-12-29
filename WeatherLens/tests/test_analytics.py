
import math
import statistics


def calculate_mae(actual, predicted):

    if len(actual) != len(predicted):
        raise ValueError("Dataset lengths must match")

    if not actual:
        raise ValueError("Datasets cannot be empty")

    return sum(
        abs(a - p)
        for a, p in zip(actual, predicted)
    ) / len(actual)


def calculate_bias(actual, predicted):

    if len(actual) != len(predicted):
        raise ValueError("Dataset lengths must match")

    if not actual:
        raise ValueError("Datasets cannot be empty")

    return statistics.mean(
        p - a
        for a, p in zip(actual, predicted)
    )


def calculate_z_score(value, mean, std):

    if std == 0:
        return 0

    return (value - mean) / std


def test_mae_calculation():

    actual = [20, 25, 30]
    predicted = [22, 24, 33]

    result = calculate_mae(actual, predicted)

    assert math.isclose(result, 2)


def test_bias_calculation():

    actual = [20, 25, 30]
    predicted = [22, 24, 33]

    result = calculate_bias(actual, predicted)

    assert math.isclose(result, 4 / 3)


def test_z_score():

    result = calculate_z_score(40, 20, 5)

    assert result == 4


def test_zero_standard_deviation():

    result = calculate_z_score(30, 20, 0)

    assert result == 0
