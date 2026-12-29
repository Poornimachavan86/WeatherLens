
from pathlib import Path
import pandas as pd


INPUT_FILE = (
    Path("data")
    / "processed"
    / "forecast_era5_matched.csv"
)

OUTPUT_FOLDER = Path("data") / "processed"


def calculate_metrics(group):

    valid = group[
        [
            "temperature_2m",
            "era5_temperature_2m"
        ]
    ].dropna()

    if valid.empty:

        return pd.Series({
            "sample_count": 0,
            "mae": None,
            "bias": None,
            "trust_score": None
        })

    error = (
        valid["temperature_2m"]
        - valid["era5_temperature_2m"]
    )

    mae = error.abs().mean()

    bias = error.mean()

    # Project-defined Trust Score:
    # Percentage of valid temperature pairs
    # with absolute error <= 2 degrees Celsius.
    trust_score = (
        (error.abs() <= 2).mean() * 100
    )

    return pd.Series({
        "sample_count": len(valid),
        "mae": round(mae, 3),
        "bias": round(bias, 3),
        "trust_score": round(trust_score, 2)
    })


def main():

    if not INPUT_FILE.exists():

        print("Matched dataset not found.")
        print("Run the matching script first.")
        return

    dataframe = pd.read_csv(INPUT_FILE)

    results = (
        dataframe.groupby(
            ["city", "model_name"]
        )
        .apply(calculate_metrics)
        .reset_index()
    )

    output_file = OUTPUT_FOLDER / "forecast_metrics.csv"

    results.to_csv(
        output_file,
        index=False
    )

    print("\n==========================================")
    print("       WEATHERLENS FORECAST METRICS")
    print("==========================================")

    print(results.to_string(index=False))

    print("\nSaved:", output_file)


if __name__ == "__main__":
    main()
