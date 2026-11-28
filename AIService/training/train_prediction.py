from pathlib import Path

import argparse
import json
import joblib
import numpy as np
import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)

from app.prediction_features import (
    build_dataset,
    FEATURE_NAMES,
    HORIZON_DAYS
)


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_DIR = BASE_DIR / "models/prediction"

MODEL_PATH = MODEL_DIR / "model.joblib"

METRICS_PATH = MODEL_DIR / "metrics.json"


def calculate_metrics(y_true, y_pred):

    return {
        "mae": float(
            mean_absolute_error(y_true, y_pred)
        ),

        "rmse": float(
            np.sqrt(
                mean_squared_error(y_true, y_pred)
            )
        )
    }


def train_prediction(demo=False):

    filename = (
        "weight_demo.json"
        if demo
        else "weight_history.json"
    )

    data_path = BASE_DIR / "data/raw" / filename

    with open(
        data_path,
        encoding="utf-8-sig"
    ) as f:

        records = json.load(f)

    dataset = build_dataset(records)

    if len(dataset) < 90:

        raise ValueError(
            "Can them du lieu. "
            "Yeu cau toi thieu 90 mau hop le."
        )

    first_split = int(len(dataset) * 0.6)

    second_split = int(len(dataset) * 0.8)

    validation_start = dataset.iloc[
        first_split
    ]["feature_date"]

    test_start = dataset.iloc[
        second_split
    ]["feature_date"]

    train = dataset.iloc[:first_split].copy()

    train = train[
        train["target_date"] < validation_start
    ]

    validation = dataset.iloc[
        first_split:second_split
    ].copy()

    validation = validation[
        validation["target_date"] < test_start
    ]

    test = dataset.iloc[second_split:].copy()

    if min(
        len(train),
        len(validation),
        len(test)
    ) < 5:

        raise ValueError(
            "Khong du mau sau khi chia theo thoi gian"
        )

    X_train = train[FEATURE_NAMES]
    y_train = train["target_change"]

    X_val = validation[FEATURE_NAMES]
    y_val = validation["target_change"]

    X_test = test[FEATURE_NAMES]
    y_test = test["target_change"]

    models = {

        "LinearRegression": Pipeline([
            (
                "imputer",
                SimpleImputer(
                    strategy="median",
                    keep_empty_features=True
                )
            ),

            ("scaler", StandardScaler()),

            ("model", LinearRegression())
        ]),

        "RandomForest": Pipeline([
            (
                "imputer",
                SimpleImputer(
                    strategy="median",
                    keep_empty_features=True
                )
            ),

            (
                "model",
                RandomForestRegressor(
                    n_estimators=200,
                    max_depth=5,
                    min_samples_leaf=5,
                    random_state=42,
                    n_jobs=-1
                )
            )
        ])
    }

    validation_metrics = {}

    best_name = None

    best_mae = float("inf")

    for name, model in models.items():

        model.fit(X_train, y_train)

        predictions = model.predict(X_val)

        metrics = calculate_metrics(
            y_val,
            predictions
        )

        validation_metrics[name] = metrics

        print("-" * 50)
        print(f"Model: {name}")
        print(f"Validation MAE: {metrics['mae']:.4f}")
        print(f"Validation RMSE: {metrics['rmse']:.4f}")

        if metrics["mae"] < best_mae:

            best_mae = metrics["mae"]

            best_name = name

    baseline_val = calculate_metrics(
        y_val,
        np.zeros(len(y_val))
    )

    combined = pd.concat(
        [train, validation],
        ignore_index=True
    )

    best_model = models[best_name]

    best_model.fit(
        combined[FEATURE_NAMES],
        combined["target_change"]
    )

    test_predictions = best_model.predict(X_test)

    test_metrics = calculate_metrics(
        y_test,
        test_predictions
    )

    baseline_test = calculate_metrics(
        y_test,
        np.zeros(len(y_test))
    )

    beats_baseline = (
        test_metrics["mae"] < baseline_test["mae"]
    )

    metrics = {
        "selected_model": best_name,

        "data_source": (
            "synthetic_demo" if demo else "sql_history"
        ),

        "train_samples": len(train),

        "validation_samples": len(validation),

        "test_samples": len(test),

        "validation_metrics": validation_metrics,

        "validation_baseline": baseline_val,

        "test_metrics": test_metrics,

        "test_baseline": baseline_test,

        "beats_baseline": bool(beats_baseline)
    }

    artifact = {
        "model": best_model,

        "model_name": best_name,

        "feature_names": FEATURE_NAMES,

        "horizon_days": HORIZON_DAYS,

        "model_version": "prediction-v1.0",

        "is_demo": demo,

        "beats_baseline": bool(beats_baseline),

        "test_mae": test_metrics["mae"]
    }

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(artifact, MODEL_PATH)

    with open(
        METRICS_PATH,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(metrics, f, indent=4)

    print("=" * 50)
    print("PREDICTION TRAINING COMPLETED")
    print(f"Selected model: {best_name}")
    print(f"Test MAE: {test_metrics['mae']:.4f} kg")
    print(f"Test RMSE: {test_metrics['rmse']:.4f} kg")
    print(f"Beats baseline: {beats_baseline}")
    print(f"Demo model: {demo}")
    print(f"Saved to: {MODEL_PATH}")
    print("=" * 50)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--demo",
        action="store_true"
    )

    args = parser.parse_args()

    train_prediction(demo=args.demo)