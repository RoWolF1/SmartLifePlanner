from pathlib import Path
from functools import lru_cache

import joblib
import numpy as np

from app.mining_features import (
    prepare_frame,
    FEATURE_COLUMNS
)

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "models/clustering/model.joblib"


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Clustering model chua duoc huan luyen"
        )

    return joblib.load(MODEL_PATH)


def mine_lifestyle(request):
    artifact = load_model()

    is_demo = artifact["is_demo"]

    if is_demo != request.demo_mode:
        raise ValueError(
            "Demo model chi dung cho demo data. "
            "Can huan luyen model that "
            "de phan tich du lieu nguoi dung."
        )

    records = [
        record.model_dump()
        for record in request.history
    ]

    df = prepare_frame(records)

    total_records = len(df)

    df = df.dropna(
        subset=FEATURE_COLUMNS
    ).reset_index(drop=True)

    if len(df) < 14:
        raise ValueError(
            "Can it nhat 14 ngay co du du lieu"
        )

    model = artifact["model"]
    scaler = artifact["scaler"]

    features = artifact["features"]

    x = df[features]

    x_scaled = scaler.transform(x)

    labels = model.predict(x_scaled)

    df["cluster_id"] = labels

    distances = model.transform(x_scaled)

    df["cluster_distance"] = distances.min(
        axis=1
    )

    cluster_counts = df[
        "cluster_id"
    ].value_counts()

    dominant_cluster = int(
        cluster_counts.idxmax()
    )

    distribution = []

    for cluster_id in range(model.n_clusters):

        count = int(
            cluster_counts.get(cluster_id, 0)
        )

        distribution.append({
            "cluster_id": cluster_id,
            "days": count,
            "percentage": round(
                count / len(df) * 100,
                2
            )
        })

    averages = {
        feature: round(
            float(df[feature].mean()),
            2
        )
        for feature in features
    }

    latest_date = df["date"].max()

    recent_start = latest_date - np.timedelta64(
        6, "D"
    )

    previous_start = latest_date - np.timedelta64(
        13, "D"
    )

    recent = df[
        df["date"] >= recent_start
    ]

    previous = df[
        (df["date"] >= previous_start) &
        (df["date"] < recent_start)
    ]

    trends = []

    if len(recent) >= 4 and len(previous) >= 4:

        for feature in features:

            recent_mean = float(
                recent[feature].mean()
            )

            previous_mean = float(
                previous[feature].mean()
            )

            change = recent_mean - previous_mean

            percent = None

            if previous_mean != 0:

                percent = round(
                    change / previous_mean * 100,
                    2
                )

            trends.append({
                "feature": feature,
                "previous_average": round(
                    previous_mean, 2
                ),
                "recent_average": round(
                    recent_mean, 2
                ),
                "change": round(change, 2),
                "change_percent": percent
            })

    daily_clusters = []

    for _, row in df.iterrows():

        daily_clusters.append({
            "date": row["date"].date().isoformat(),

            "cluster_id": int(
                row["cluster_id"]
            ),

            "distance": round(
                float(row["cluster_distance"]),
                4
            )
        })

    dominant_profile = next(
        profile
        for profile in artifact["cluster_profiles"]
        if profile["cluster_id"] == dominant_cluster
    )

    return {
        "total_records": total_records,

        "analyzed_days": len(df),

        "excluded_days": total_records - len(df),

        "dominant_cluster": dominant_cluster,

        "latest_cluster": int(labels[-1]),

        "cluster_distribution": distribution,

        "cluster_profile": dominant_profile,

        "user_averages": averages,

        "trends": trends,

        "daily_clusters": daily_clusters,

        "model_version": artifact["model_version"],

        "is_demo": is_demo,

        "warning": (
            "Synthetic demo model. "
            "Not for health assessment."
            if is_demo
            else
            "Behavior analysis only. "
            "Not a medical diagnosis."
        )
    }