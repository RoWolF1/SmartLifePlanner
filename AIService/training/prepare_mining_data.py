from pathlib import Path

import argparse
import json

from app.mining_features import (
    prepare_frame,
    FEATURE_COLUMNS
)


BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data/raw"

PROCESSED_DIR = BASE_DIR / "data/processed"


def prepare_data(demo=False):

    if demo:
        input_path = RAW_DIR / "lifestyle_demo.json"
    else:
        input_path = RAW_DIR / "lifestyle_history.json"

    if not input_path.exists():
        raise FileNotFoundError(
            f"Khong tim thay: {input_path}"
        )

    with open(
        input_path,
        "r",
        encoding="utf-8-sig"
    ) as f:

        records = json.load(f)

    df = prepare_frame(records)

    original_count = len(df)

    print("MISSING VALUES:")
    print(df[FEATURE_COLUMNS].isna().sum())

    df = df.dropna(
        subset=FEATURE_COLUMNS
    ).reset_index(drop=True)

    if len(df) < 60:
        raise ValueError(
            "Can it nhat 60 ngay du du lieu "
            "de huan luyen clustering"
        )

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = (
        "lifestyle_demo_clean.csv"
        if demo
        else "lifestyle_clean.csv"
    )

    output_path = PROCESSED_DIR / filename

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8"
    )

    print("=" * 50)
    print("DATA PREPROCESSING COMPLETED")
    print(f"Original records: {original_count}")
    print(f"Clean records: {len(df)}")
    print(f"Removed: {original_count - len(df)}")
    print(f"Demo mode: {demo}")
    print(f"Saved to: {output_path}")
    print("=" * 50)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--demo",
        action="store_true"
    )

    args = parser.parse_args()

    prepare_data(demo=args.demo)