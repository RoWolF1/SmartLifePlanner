from pathlib import Path
from datetime import date, timedelta

import json
import numpy as np


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data/raw/weight_demo.json"


def generate_data():

    rng = np.random.default_rng(42)

    records = []

    weight = 70.0

    start_date = date.today() - timedelta(days=240)

    for i in range(240):

        calories = float(rng.normal(2200, 250))

        steps = int(rng.integers(4000, 12000))

        sleep = float(rng.uniform(6, 9))

        burned = float(rng.uniform(150, 450))

        water = float(rng.uniform(1.5, 3.0))

        maintenance = 2300 + (steps - 7000) * 0.025

        change = (calories - maintenance) / 7700

        weight += change + rng.normal(0, 0.05)

        measured_weight = weight + rng.normal(0, 0.12)

        records.append({
            "date": (
                start_date + timedelta(days=i)
            ).isoformat(),

            "weight_kg": round(measured_weight, 2),

            "calories_consumed": round(calories, 2),

            "steps": steps,

            "water_consumed": round(water, 2),

            "sleep_hours": round(sleep, 2),

            "calories_burned": round(burned, 2)
        })

    DATA_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        DATA_PATH,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            records,
            f,
            ensure_ascii=False,
            indent=4
        )

    print("DEMO DATA GENERATED")
    print(f"Total records: {len(records)}")
    print(f"Saved to: {DATA_PATH}")
    print("WARNING: Synthetic data only")


if __name__ == "__main__":
    generate_data()