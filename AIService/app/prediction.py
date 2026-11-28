from pathlib import Path
from functools import lru_cache
from datetime import date, timedelta

import joblib
import numpy as np
import pandas as pd

from app.schemas import PredictionRequest

from app.prediction_features import (
    prepare_frame,
    extract_features,
    WINDOW_DAYS
)


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = (
    BASE_DIR / "models/prediction/model.joblib"
)


@lru_cache(maxsize=1)
def load_prediction_model():

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Prediction model chua duoc huan luyen"
        )

    return joblib.load(MODEL_PATH)


def predict_weight(request: PredictionRequest):

    artifact = load_prediction_model()

    if artifact["is_demo"] and not request.demo_mode:

        raise ValueError(
            "Model hien tai chi la model demo. "
            "Chua du dieu kien du doan cho nguoi dung that."
        )

    if request.horizon_days != artifact["horizon_days"]:

        raise ValueError(
            "Model hien tai chi ho tro du doan 7 ngay"
        )

    if (
        not artifact["beats_baseline"]
        and not request.demo_mode
    ):

        raise ValueError(
            "Model chua vuot qua baseline"
        )

    records = [
        item.model_dump()
        for item in request.history
    ]

    df = prepare_frame(records)

    reference_date = df.index[-1].date()

    if reference_date > date.today():

        raise ValueError(
            "Lich su khong duoc chua ngay tuong lai"
        )

    if (
        not request.demo_mode
        and (date.today() - reference_date).days > 2
    ):

        raise ValueError(
            "Can cap nhat lich su can nang moi nhat"
        )

    window = df.tail(WINDOW_DAYS)

    features = extract_features(window)

    X = pd.DataFrame(
        [features],
        columns=artifact["feature_names"]
    )

    predicted_change = float(
        artifact["model"].predict(X)[0]
    )

    current_weight = float(
        features["current_weight"]
    )

    predicted_weight = (
        current_weight + predicted_change
    )

    if (
        not np.isfinite(predicted_weight)
        or predicted_weight <= 0
    ):

        raise ValueError(
            "Model tra ve du doan khong hop le"
        )

    if predicted_change > 0.2:

        trend = "increasing"

    elif predicted_change < -0.2:

        trend = "decreasing"

    else:

        trend = "stable"

    warning = (
        "Mo hinh demo, khong dung de danh gia suc khoe."
        if artifact["is_demo"]
        else "Du doan thong ke, khong phai chan doan y khoa."
    )

    return {
        "current_weight": round(
            current_weight, 2
        ),

        "predicted_weight": round(
            predicted_weight, 2
        ),

        "predicted_change": round(
            predicted_change, 2
        ),

        "reference_date": reference_date,

        "prediction_date": (
            reference_date
            + timedelta(days=request.horizon_days)
        ),

        "horizon_days": request.horizon_days,

        "trend": trend,

        "model_name": artifact["model_name"],

        "model_version": artifact["model_version"],

        "is_demo": artifact["is_demo"],

        "test_mae": round(
            artifact["test_mae"], 4
        ),

        "warning": warning
    }