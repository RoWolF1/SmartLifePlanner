import numpy as np
import pandas as pd


FEATURE_COLUMNS = [
    "calories_consumed",
    "steps",
    "water_ml",
    "sleep_hours",
    "activity_minutes"
]


FEATURE_LIMITS = {
    "calories_consumed": (0, 15000),
    "steps": (0, 100000),
    "water_ml": (0, 15000),
    "sleep_hours": (0, 24),
    "activity_minutes": (0, 1440)
}


def prepare_frame(records):

    if not records:
        raise ValueError(
            "Khong co du lieu sinh hoat"
        )

    df = pd.DataFrame(records)

    required_columns = [
        "date",
        *FEATURE_COLUMNS
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Thieu cot du lieu: {missing_columns}"
        )

    df = df[required_columns].copy()

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    ).dt.normalize()

    df = df.dropna(subset=["date"])

    df = df.drop_duplicates(
        subset=["date"],
        keep="last"
    )

    for column in FEATURE_COLUMNS:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        df[column] = df[column].replace(
            [np.inf, -np.inf],
            np.nan
        )

        minimum, maximum = FEATURE_LIMITS[column]

        invalid = (
            (df[column] < minimum) |
            (df[column] > maximum)
        )

        df.loc[invalid, column] = np.nan

    df = df.sort_values("date")

    df = df.reset_index(drop=True)

    return df


def get_feature_matrix(df):

    return df[FEATURE_COLUMNS].copy()