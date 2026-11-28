from pathlib import Path
import json

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data/raw/meals.json"

MODEL_DIR = BASE_DIR / "models/recommendation"

MODEL_PATH = MODEL_DIR / "model.joblib"


def train_recommendation():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            "Chưa xuất dữ liệu meals.json từ SQL Server"
        )

    with open(
        DATA_PATH,
        "r",
        encoding="utf-8-sig"
    ) as f:
        meals = json.load(f)

    if not isinstance(meals, list) or not meals:
        raise ValueError(
            "Dataset món ăn không hợp lệ hoặc đang trống"
        )

    documents = []

    for meal in meals:

        name = meal["meal_name"]

        tag = meal.get("tag") or ""

        documents.append(f"{name} {tag}")

    vectorizer = TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 5),
        lowercase=True,
        sublinear_tf=True
    )

    matrix = vectorizer.fit_transform(documents)

    model = {
        "vectorizer": vectorizer,
        "meal_matrix": matrix,
        "meal_ids": [
            meal["meal_id"]
            for meal in meals
        ],
        "model_version": "recommendation-v1.0"
    }

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(model, MODEL_PATH)

    print("=" * 50)

    print("RECOMMENDATION TRAINING COMPLETED")

    print(f"Total meals: {len(meals)}")

    print(f"Features: {matrix.shape[1]}")

    print(f"Matrix shape: {matrix.shape}")

    print(f"Model saved: {MODEL_PATH}")

    print("=" * 50)


if __name__ == "__main__":
    train_recommendation()