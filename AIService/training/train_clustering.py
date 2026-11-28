from pathlib import Path

import argparse
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

from app.mining_features import FEATURE_COLUMNS


BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = BASE_DIR / "data/processed"

MODEL_DIR = BASE_DIR / "models/clustering"


def train_clustering(demo=False):

    filename = (
        "lifestyle_demo_clean.csv"
        if demo
        else "lifestyle_clean.csv"
    )

    data_path = PROCESSED_DIR / filename

    if not data_path.exists():
        raise FileNotFoundError(
            "Chua chay prepare_mining_data"
        )

    df = pd.read_csv(data_path)

    df = df.sort_values("date").reset_index(drop=True)

    if len(df) < 60:
        raise ValueError(
            "Khong du du lieu huan luyen"
        )

    split_index = int(len(df) * 0.8)

    train_df = df.iloc[:split_index].copy()
    test_df = df.iloc[split_index:].copy()

    x_train = train_df[FEATURE_COLUMNS]
    x_test = test_df[FEATURE_COLUMNS]

    scaler = StandardScaler()

    x_train_scaled = scaler.fit_transform(x_train)

    x_test_scaled = scaler.transform(x_test)

    best_model = None
    best_k = None
    best_score = -2.0

    candidates = []

    print("=" * 50)
    print("FINDING OPTIMAL K")
    print("=" * 50)

    for k in range(2, 7):

        model = KMeans(
            n_clusters=k,
            random_state=42,
            n_init=20
        )

        labels = model.fit_predict(
            x_train_scaled
        )

        if len(np.unique(labels)) < 2:
            continue

        score = silhouette_score(
            x_train_scaled,
            labels
        )

        candidates.append({
            "k": k,
            "silhouette_score": float(score),
            "inertia": float(model.inertia_)
        })

        print(
            f"K={k} | "
            f"Silhouette={score:.4f} | "
            f"Inertia={model.inertia_:.4f}"
        )

        if score > best_score:

            best_score = score
            best_model = model
            best_k = k

    if best_model is None:
        raise ValueError(
            "Khong tim duoc cum hop le"
        )

    train_labels = best_model.predict(
        x_train_scaled
    )

    test_labels = best_model.predict(
        x_test_scaled
    )

    test_score = None

    unique_test_labels = len(
        np.unique(test_labels)
    )

    if 1 < unique_test_labels < len(test_labels):

        test_score = float(
            silhouette_score(
                x_test_scaled,
                test_labels
            )
        )

    centers = scaler.inverse_transform(
        best_model.cluster_centers_
    )

    cluster_profiles = []

    for cluster_id in range(best_k):

        center = centers[cluster_id]

        profile = {
            "cluster_id": cluster_id,

            "train_records": int(
                np.sum(train_labels == cluster_id)
            ),

            "averages": {
                feature: round(float(value), 2)
                for feature, value
                in zip(FEATURE_COLUMNS, center)
            }
        }

        cluster_profiles.append(profile)

    metrics = {
        "algorithm": "KMeans",
        "best_k": best_k,
        "train_records": len(train_df),
        "test_records": len(test_df),
        "train_silhouette": float(best_score),
        "test_silhouette": test_score,
        "candidates": candidates,
        "is_demo": demo,
        "model_version": "clustering-v1.0"
    }

    artifact = {
        "model": best_model,
        "scaler": scaler,
        "features": FEATURE_COLUMNS,
        "cluster_profiles": cluster_profiles,
        "metrics": metrics,
        "is_demo": demo,
        "model_version": "clustering-v1.0"
    }

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(
        artifact,
        MODEL_DIR / "model.joblib"
    )

    with open(
        MODEL_DIR / "metrics.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            metrics,
            f,
            indent=4
        )

    with open(
        MODEL_DIR / "cluster_profiles.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            cluster_profiles,
            f,
            indent=4
        )

    print("=" * 50)
    print("CLUSTERING TRAINING COMPLETED")
    print(f"Best K: {best_k}")
    print(f"Train records: {len(train_df)}")
    print(f"Test records: {len(test_df)}")
    print(f"Train silhouette: {best_score:.4f}")
    print(f"Test silhouette: {test_score}")
    print(f"Demo mode: {demo}")
    print(f"Model saved: {MODEL_DIR}")
    print("=" * 50)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--demo",
        action="store_true"
    )

    args = parser.parse_args()

    train_clustering(demo=args.demo)