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
    classification_report,
)


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data/processed/intent_v2"
MODEL_DIR = ROOT / "models/intent_v2"
REPORT_DIR = ROOT / "reports/intent_v2"

SEED = 42


def build_pipeline(classifier):

    features = FeatureUnion([
        (
            "word_tfidf",
            TfidfVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                sublinear_tf=True,
                min_df=1,
            ),
        ),
        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5),
                sublinear_tf=True,
                min_df=1,
            ),
        ),
    ])

    return Pipeline([
        ("features", features),
        ("classifier", classifier),
    ])


def evaluate_model(model, x, y):

    predictions = model.predict(x)

    return {
        "accuracy": float(
            accuracy_score(y, predictions)
        ),
        "precision_macro": float(
            precision_score(
                y,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "recall_macro": float(
            recall_score(
                y,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "f1_macro": float(
            f1_score(
                y,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),
    }


def main():

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    train = pd.read_csv(
        DATA_DIR / "train.csv",
        encoding="utf-8-sig",
    )

    validation = pd.read_csv(
        DATA_DIR / "validation.csv",
        encoding="utf-8-sig",
    )

    x_train = train["text"].tolist()
    y_train = train["intent"].tolist()

    x_val = validation["text"].tolist()
    y_val = validation["intent"].tolist()

    assert len(train) == 1400
    assert len(validation) == 300

    assert not (
        set(train["family_id"])
        & set(validation["family_id"])
    )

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
            max_iter=10000,
            random_state=SEED,
        ),

        "MultinomialNB": MultinomialNB(
            alpha=0.1,
        ),
    }

    results = {}
    trained_models = {}

    print("=" * 60)
    print("INTENT CLASSIFICATION V2.0 - TRAINING")
    print("=" * 60)

    print(f"Train samples: {len(train)}")
    print(f"Validation samples: {len(validation)}")
    print(f"Intent classes: {train['intent'].nunique()}")

    for name, classifier in classifiers.items():

        print("\n" + "=" * 60)
        print(f"TRAINING: {name}")

        model = build_pipeline(classifier)

        start = time.perf_counter()

        model.fit(x_train, y_train)

        training_seconds = (
            time.perf_counter() - start
        )

        train_metrics = evaluate_model(
            model, x_train, y_train
        )

        val_metrics = evaluate_model(
            model, x_val, y_val
        )

        results[name] = {
            "training_seconds": training_seconds,
            "train_metrics": train_metrics,
            "validation_metrics": val_metrics,
        }

        trained_models[name] = model

        print(
            f"Training time: "
            f"{training_seconds:.4f}s"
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
            f"Validation F1-score: "
            f"{val_metrics['f1_macro']:.2%}"
        )

    # Chọn mô hình bằng Validation F1-score
    best_name = max(
        results,
        key=lambda name: (
            results[name]["validation_metrics"][
                "f1_macro"
            ],
            results[name]["validation_metrics"][
                "accuracy"
            ],
        ),
    )

    best_model = trained_models[best_name]

    # Lưu mô hình tốt nhất
    model_path = MODEL_DIR / "model.joblib"

    joblib.dump(
        best_model,
        model_path,
        compress=3,
    )

    # Lưu mô hình ứng viên để phục vụ so sánh
    for name, model in trained_models.items():

        joblib.dump(
            model,
            MODEL_DIR / f"{name}.joblib",
            compress=3,
        )

    val_predictions = best_model.predict(x_val)

    detailed_report = classification_report(
        y_val,
        val_predictions,
        output_dict=True,
        zero_division=0,
    )

    report = {
        "model_version": "intent-v2.0",
        "data_source": "synthetic_template",
        "random_seed": SEED,
        "train_samples": len(train),
        "validation_samples": len(validation),
        "total_classes": int(
            train["intent"].nunique()
        ),
        "feature_extraction": {
            "word_ngram_range": [1, 2],
            "char_ngram_range": [2, 5],
        },
        "selection_metric": "validation_f1_macro",
        "selected_model": best_name,
        "results": results,
        "classification_report": detailed_report,
        "model_size_bytes": (
            model_path.stat().st_size
        ),
        "test_set_used": False,
    }

    report_path = (
        REPORT_DIR / "training_report.json"
    )

    with report_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    print("\n" + "=" * 60)
    print("MODEL COMPARISON")
    print("=" * 60)

    for name, result in results.items():

        metrics = result["validation_metrics"]

        print(
            f"{name}: "
            f"Accuracy={metrics['accuracy']:.2%}, "
            f"F1={metrics['f1_macro']:.2%}"
        )

    print("=" * 60)
    print(f"BEST MODEL: {best_name}")

    print(
        "Best Validation F1:",
        f"{results[best_name]['validation_metrics']['f1_macro']:.2%}"
    )

    print(f"Model saved: {model_path}")
    print(f"Report saved: {report_path}")
    print("TRAINING COMPLETED")


if __name__ == "__main__":
    main()