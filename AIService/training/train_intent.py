
from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from sklearn.model_selection import train_test_split

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score
)


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR / "data" / "processed" / "intents_clean.csv"
)

MODEL_DIR = BASE_DIR / "models" / "intent"

MODEL_PATH = MODEL_DIR / "model.joblib"

METRICS_PATH = MODEL_DIR / "metrics.json"


def train_model():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            "Hãy chạy training.prepare_data trước"
        )

    df = pd.read_csv(DATA_PATH)

    X = df["text"]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    features = FeatureUnion([
        (
            "word_tfidf",
            TfidfVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                sublinear_tf=True
            )
        ),
        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5),
                sublinear_tf=True
            )
        )
    ])

    model = Pipeline([
        ("features", features),

        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                C=5.0,
                class_weight="balanced",
                random_state=42
            )
        )
    ])

    print("Training Intent Classification model...")

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro"
    )

    report = classification_report(
        y_test,
        predictions,
        output_dict=True,
        zero_division=0
    )

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(model, MODEL_PATH)

    metrics = {
        "model_version": "intent-v1.0",
        "algorithm": "TF-IDF + Logistic Regression",
        "total_samples": len(df),
        "training_samples": len(X_train),
        "testing_samples": len(X_test),
        "accuracy": float(accuracy),
        "macro_f1": float(macro_f1),
        "classification_report": report
    }

    with open(
        METRICS_PATH,
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            metrics,
            f,
            ensure_ascii=False,
            indent=4
        )

    print("=" * 50)
    print("TRAINING COMPLETED")
    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples: {len(X_test)}")
    print(f"Accuracy: {accuracy:.2%}")
    print(f"Macro F1: {macro_f1:.4f}")
    print("=" * 50)

    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0
        )
    )

    print(f"Model saved: {MODEL_PATH}")
    print(f"Metrics saved: {METRICS_PATH}")


if __name__ == "__main__":
    train_model()
