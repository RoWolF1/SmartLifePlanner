import json
import time
from pathlib import Path

import joblib
import pandas as pd

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)


ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "data/processed/intent_v21"
MODELS = ROOT / "models/intent_v21"
REPORTS = ROOT / "reports/intent_v21"

SEED = 42


def build_features():

    return FeatureUnion([
        (
            "word_tfidf",
            TfidfVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                min_df=1,
                sublinear_tf=True,
            ),
        ),
        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5),
                min_df=1,
                sublinear_tf=True,
            ),
        ),
    ])


def calculate_metrics(y_true, y_pred):

    return {
        "accuracy": float(
            accuracy_score(y_true, y_pred)
        ),
        "precision_macro": float(
            precision_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
        "recall_macro": float(
            recall_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
        "f1_macro": float(
            f1_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
    }


def main():

    MODELS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    train = pd.read_csv(
        DATA / "train.csv",
        encoding="utf-8-sig",
    )

    val = pd.read_csv(
        DATA / "validation.csv",
        encoding="utf-8-sig",
    )

    assert len(train) == 4200
    assert len(val) == 900

    assert train["intent"].nunique() == 20
    assert val["intent"].nunique() == 20

    assert not (
        set(train["family_id"])
        & set(val["family_id"])
    )

    X_train = train["text"]
    y_train = train["intent"]

    X_val = val["text"]
    y_val = val["intent"]

    classifiers = {
        "LogisticRegression": LogisticRegression(
            C=5.0,
            max_iter=2000,
            class_weight="balanced",
            random_state=SEED,
        ),

        "LinearSVM": LinearSVC(
            C=1.0,
            class_weight="balanced",
            random_state=SEED,
            max_iter=10000,
        ),

        "MultinomialNB": MultinomialNB(
            alpha=0.1,
        ),
    }

    results = {}
    best_name = None
    best_model = None
    best_f1 = -1.0

    print("=" * 60)
    print("INTENT V2.1 - MODEL TRAINING")
    print("=" * 60)

    print(f"Training samples: {len(train)}")
    print(f"Validation samples: {len(val)}")
    print("Total intents: 20")

    for name, classifier in classifiers.items():

        print("\n" + "-" * 60)
        print(f"Training: {name}")

        pipeline = Pipeline([
            ("features", build_features()),
            ("classifier", classifier),
        ])

        start = time.perf_counter()

        pipeline.fit(X_train, y_train)

        training_seconds = (
            time.perf_counter() - start
        )

        train_pred = pipeline.predict(X_train)
        val_pred = pipeline.predict(X_val)

        train_metrics = calculate_metrics(
            y_train,
            train_pred,
        )

        val_metrics = calculate_metrics(
            y_val,
            val_pred,
        )

        results[name] = {
            "training_seconds": training_seconds,
            "train_metrics": train_metrics,
            "validation_metrics": val_metrics,
        }

        joblib.dump(
            pipeline,
            MODELS / f"{name}.joblib",
        )

        print(
            f"Train Accuracy: "
            f"{train_metrics['accuracy']:.2%}"
        )

        print(
            f"Validation Accuracy: "
            f"{val_metrics['accuracy']:.2%}"
        )

        print(
            f"Validation Precision: "
            f"{val_metrics['precision_macro']:.2%}"
        )

        print(
            f"Validation Recall: "
            f"{val_metrics['recall_macro']:.2%}"
        )

        print(
            f"Validation F1: "
            f"{val_metrics['f1_macro']:.2%}"
        )

        print(
            f"Training time: "
            f"{training_seconds:.4f} seconds"
        )

        if val_metrics["f1_macro"] > best_f1:

            best_f1 = val_metrics["f1_macro"]
            best_name = name
            best_model = pipeline

    joblib.dump(
        best_model,
        MODELS / "model.joblib",
    )

    report = {
        "model_version": "intent-v2.1",
        "random_seed": SEED,
        "train_samples": len(train),
        "validation_samples": len(val),
        "total_intents": 20,
        "selection_metric": "validation_f1_macro",
        "selected_model": best_name,
        "selected_f1_macro": best_f1,
        "test_used_for_selection": False,
        "results": results,
    }

    with (
        REPORTS / "training_report.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    print("\n" + "=" * 60)
    print("MODEL SELECTION RESULTS")
    print("=" * 60)

    print(f"Selected model: {best_name}")
    print(f"Best validation F1: {best_f1:.2%}")

    print(f"Models saved: {MODELS}")
    print(f"Reports saved: {REPORTS}")

    print("=" * 60)
    print("TRAINING COMPLETED")


if __name__ == "__main__":
    main()