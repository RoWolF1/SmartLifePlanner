import numpy as np
import pandas as pd


WINDOW_DAYS = 14

HORIZON_DAYS = 7


FEATURE_NAMES = [
    "current_weight",
    "weight_mean_7",
    "weight_mean_14",
    "weight_std_14",
    "weight_slope_14",
    "weight_change_7",
    "avg_calories",
    "avg_steps",
    "avg_water",
    "avg_sleep",
    "avg_burned"
]


def prepare_frame(records):

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError("Khong co du lieu lich su")

    if not {"date", "weight_kg"}.issubset(df.columns):
        raise ValueError("Thieu cot du lieu bat buoc")

    df["date"] = pd.to_datetime(
        df["date"],
        errors="raise"
    ).dt.normalize()

    df = df.sort_values("date")

    df = df.drop_duplicates(
        subset="date",
        keep="last"
    )

    columns = [
        "weight_kg",
        "calories_consumed",
        "steps",
        "water_consumed",
        "sleep_hours",
        "calories_burned"
    ]

    for column in columns:

        if column not in df.columns:
            df[column] = np.nan

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        df[column] = df[column].replace(
            [np.inf, -np.inf],
            np.nan
        )

    df.loc[
        df["weight_kg"] <= 0,
        "weight_kg"
    ] = np.nan

    df = df.set_index("date").asfreq("D")

    return df


def extract_features(window):

    if len(window) != WINDOW_DAYS:
        raise ValueError("Can du 14 ngay lich su")

    weights = window["weight_kg"].to_numpy()

    if not np.isfinite(weights).all():
        raise ValueError("Thieu can nang trong 14 ngay")

    slope = np.polyfit(
        np.arange(WINDOW_DAYS),
        weights,
        1
    )[0]

    features = {
        "current_weight": weights[-1],

        "weight_mean_7": np.mean(weights[-7:]),

        "weight_mean_14": np.mean(weights),

        "weight_std_14": np.std(weights),

        "weight_slope_14": slope,

        "weight_change_7": weights[-1] - weights[-8],

        "avg_calories": window[
            "calories_consumed"
        ].mean(),

        "avg_steps": window["steps"].mean(),

        "avg_water": window["water_consumed"].mean(),

        "avg_sleep": window["sleep_hours"].mean(),

        "avg_burned": window["calories_burned"].mean()
    }

    return features


def build_dataset(records):

    df = prepare_frame(records)

    rows = []

    for end in range(
        WINDOW_DAYS - 1,
        len(df) - HORIZON_DAYS
    ):

        start = end - WINDOW_DAYS + 1

        window = df.iloc[start:end + 1]

        future_weight = df.iloc[
            end + HORIZON_DAYS
        ]["weight_kg"]

        if not np.isfinite(future_weight):
            continue

        try:
            features = extract_features(window)

        except ValueError:
            continue

        current_weight = features["current_weight"]

        features["target_change"] = (
            future_weight - current_weight
        )

        features["feature_date"] = df.index[end]

        features["target_date"] = df.index[
            end + HORIZON_DAYS
        ]

        rows.append(features)

    return pd.DataFrame(rows)