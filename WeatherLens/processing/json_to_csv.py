
import json
from pathlib import Path
import pandas as pd


RAW_FOLDER = Path("data") / "raw"

PROCESSED_FOLDER = Path("data") / "processed"

PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)


def convert_dataset(file_path):

    with open(file_path, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    all_rows = []

    for result in dataset["results"]:

        hourly = result["hourly"]

        timestamps = hourly["time"]

        for index, timestamp in enumerate(timestamps):

            row = {
                "city": result["city"],
                "latitude": result["latitude"],
                "longitude": result["longitude"],
                "timestamp": timestamp,
                "dataset_type": result["dataset_type"]
            }

            if "model_name" in result:
                row["model_name"] = result["model_name"]

            if "model_id" in result:
                row["model_id"] = result["model_id"]

            if "reference_name" in result:
                row["reference_name"] = result["reference_name"]

            for variable, values in hourly.items():

                if variable == "time":
                    continue

                row[variable] = values[index]

            all_rows.append(row)

    dataframe = pd.DataFrame(all_rows)

    # Convert timestamps into datetime values.
    dataframe["timestamp"] = pd.to_datetime(
        dataframe["timestamp"],
        errors="coerce"
    )

    return dataframe


def main():

    files = [
        *RAW_FOLDER.glob("historical_forecasts_*.json"),
        *RAW_FOLDER.glob("era5_reference_*.json")
    ]

    if not files:
        print("No historical dataset files found.")
        return

    for file_path in files:

        print("\nProcessing:", file_path.name)

        dataframe = convert_dataset(file_path)

        output_name = file_path.stem + ".csv"

        output_file = PROCESSED_FOLDER / output_name

        dataframe.to_csv(
            output_file,
            index=False,
            encoding="utf-8"
        )

        print("Rows:", len(dataframe))
        print("Columns:", list(dataframe.columns))
        print("Saved:", output_file)

    print("\nWEATHERLENS: CSV PROCESSING COMPLETED!")


if __name__ == "__main__":
    main()
