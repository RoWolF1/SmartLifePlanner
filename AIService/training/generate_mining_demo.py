from pathlib import Path
from datetime import date, timedelta

import json
import random


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data/raw/lifestyle_demo.json"


def generate_demo_data():
    rng = random.Random(42)

    records = []

    start_date = date.today() - timedelta(days=360)

    for i in range(360):

        current_date = start_date + timedelta(days=i)

        group = rng.choice([0, 1, 2])

        if group == 0:

            calories = rng.randint(1700, 2300)
            steps = rng.randint(1000, 4000)
            water = rng.randint(800, 1600)
            sleep = rng.uniform(5, 7)
            activity = rng.uniform(0, 20)

        elif group == 1:

            calories = rng.randint(1900, 2500)
            steps = rng.randint(4500, 8000)
            water = rng.randint(1600, 2400)
            sleep = rng.uniform(6.5, 8)
            activity = rng.uniform(20, 50)

        else:

            calories = rng.randint(2200, 3000)
            steps = rng.randint(8500, 14000)
            water = rng.randint(2200, 3200)
            sleep = rng.uniform(7, 9)
            activity = rng.uniform(50, 100)

        records.append({
            "date": current_date.isoformat(),
            "calories_consumed": calories,
            "steps": steps,
            "water_ml": water,
            "sleep_hours": round(sleep, 2),
            "activity_minutes": round(activity, 2)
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

    print("=" * 50)
    print("MINING DEMO DATA GENERATED")
    print(f"Total records: {len(records)}")
    print(f"Saved to: {DATA_PATH}")
    print("WARNING: Synthetic data only")
    print("=" * 50)


if __name__ == "__main__":
    generate_demo_data()