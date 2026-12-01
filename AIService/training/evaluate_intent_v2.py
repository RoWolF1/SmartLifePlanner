import json
import time
from pathlib import Path

import joblib
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data/processed/intent_v2"
MODEL_DIR = ROOT / "models/intent_v2"
REPORT_DIR = ROOT / "reports/intent_v2"

MODEL_NAMES = [
    "LogisticRegression",
    "LinearSVM",
    "MultinomialNB",
]


def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    train = pd.read_csv(
        DATA_DIR / "train.csv",
        encoding="utf-8-sig",
    )

    validation = pd.read_csv(
        DATA_DIR / "validation.csv",
        encoding="utf-8-sig",
    )

    test = pd.read_csv(
        DATA_DIR / "test.csv",
        encoding="utf-8-sig",
    )

    assert len(test) == 300

    # Kiem tra ro ri du lieu
    for column in ["text", "family_id"]:

        assert not (
            set(train[column])
            & set(test[column])
        )

        assert not (
            set(validation[column])
            & set(test[column])
        )

    with (
        REPORT_DIR / "training_report.json"
    ).open(encoding="utf-8") as file:

        training_report = json.load(file)

    selected_model = training_report[
        "selected_model"
    ]

    x_test = test["text"].tolist()
    y_test = test["intent"].tolist()

    labels = sorted(set(y_test))

    results = {}

    print("=" * 60)
    print("INTENT V2.0 - INDEPENDENT TEST EVALUATION")
    print("=" * 60)

    print(f"Test samples: {len(test)}")
    print(f"Test classes: {len(labels)}")
    print(f"Selected model: {selected_model}")
    print("[PASS] No text or family leakage")

    for name in MODEL_NAMES:

        model = joblib.load(
            MODEL_DIR / f"{name}.joblib"
        )

        start = time.perf_counter()

        predictions = model.predict(x_test)

        inference_seconds = (
            time.perf_counter() - start
        )

        correct = sum(
            expected == predicted
            for expected, predicted
            in zip(y_test, predictions)
        )

        metrics = {
            "accuracy": float(
                accuracy_score(
                    y_test, predictions
                )
            ),
            "precision_macro": float(
                precision_score(
                    y_test,
                    predictions,
                    average="macro",
                    zero_division=0,
                )
            ),
            "recall_macro": float(
                recall_score(
                    y_test,
                    predictions,
                    average="macro",
                    zero_division=0,
                )
            ),
            "f1_macro": float(
                f1_score(
                    y_test,
                    predictions,
                    average="macro",
                    zero_division=0,
                )
            ),
            "correct": int(correct),
            "incorrect": int(
                len(test) - correct
            ),
            "inference_seconds": (
                inference_seconds
            ),
            "average_latency_ms": (
                inference_seconds
                / len(test) * 1000
            ),
        }

        results[name] = metrics

        print("\n" + "-" * 60)
        print(name)

        print(
            f"Accuracy: "
            f"{metrics['accuracy']:.2%}"
        )

        print(
            f"Precision: "
            f"{metrics['precision_macro']:.2%}"
        )

        print(
            f"Recall: "
            f"{metrics['recall_macro']:.2%}"
        )

        print(
            f"F1-score: "
            f"{metrics['f1_macro']:.2%}"
        )

        print(
            f"Correct: "
            f"{correct}/{len(test)}"
        )

        print(
            f"Incorrect: "
            f"{metrics['incorrect']}"
        )

        print(
            f"Average latency: "
            f"{metrics['average_latency_ms']:.4f} ms"
        )

    # Danh gia mo hinh da chon tu Validation
    model = joblib.load(
        MODEL_DIR / "model.joblib"
    )

    predictions = model.predict(x_test)

    # Bao cao chi tiet tung intent
    detailed_report = classification_report(
        y_test,
        predictions,
        labels=labels,
        output_dict=True,
        zero_division=0,
    )

    print("\n" + "=" * 60)
    print("SELECTED MODEL CLASSIFICATION REPORT")
    print("=" * 60)

    print(
        classification_report(
            y_test,
            predictions,
            labels=labels,
            zero_division=0,
        )
    )

    # Luu ket qua tung cau
    prediction_df = test.copy()

    prediction_df["predicted_intent"] = (
        predictions
    )

    prediction_df["correct"] = (
        prediction_df["intent"]
        == prediction_df["predicted_intent"]
    )

    prediction_df.to_csv(
        REPORT_DIR / "test_predictions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    errors = prediction_df[
        ~prediction_df["correct"]
    ]

    errors.to_csv(
        REPORT_DIR / "misclassified_samples.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Confusion Matrix
    cm = confusion_matrix(
        y_test,
        predictions,
        labels=labels,
    )

    pd.DataFrame(
        cm,
        index=labels,
        columns=labels,
    ).to_csv(
        REPORT_DIR / "confusion_matrix.csv"
    )

    plt.figure(figsize=(16, 13))

    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=labels,
        yticklabels=labels,
    )

    plt.title(
        f"Intent v2.0 - Confusion Matrix\n"
        f"{selected_model}"
    )

    plt.xlabel("Predicted Intent")
    plt.ylabel("Actual Intent")

    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)

    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "confusion_matrix.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    # Bieu do so sanh cac mo hinh
    comparison = pd.DataFrame({
        name: {
            "Accuracy": metrics["accuracy"] * 100,
            "Precision": metrics[
                "precision_macro"
            ] * 100,
            "Recall": metrics[
                "recall_macro"
            ] * 100,
            "F1-score": metrics[
                "f1_macro"
            ] * 100,
        }
        for name, metrics in results.items()
    }).T

    ax = comparison.plot(
        kind="bar",
        figsize=(12, 7),
        rot=0,
    )

    for container in ax.containers:

        ax.bar_label(
            container,
            fmt="%.1f",
            fontsize=8,
        )

    plt.title(
        "Intent v2.0 - Test Model Comparison"
    )

    plt.ylabel("Performance (%)")
    plt.xlabel("Machine Learning Models")
    plt.ylim(0, 110)

    plt.legend(loc="upper right")

    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "model_comparison.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    # Bieu do F1 tung intent
    f1_by_intent = pd.Series({
        label: detailed_report[label][
            "f1-score"
        ] * 100
        for label in labels
    }).sort_values()

    ax = f1_by_intent.plot(
        kind="barh",
        figsize=(12, 10),
    )

    ax.bar_label(
        ax.containers[0],
        fmt="%.1f",
        fontsize=9,
    )

    plt.title(
        f"F1-score by Intent - {selected_model}"
    )

    plt.xlabel("F1-score (%)")
    plt.xlim(0, 110)

    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "intent_f1_scores.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    # Luu bao cao tong hop
    report = {
        "model_version": "intent-v2.0",
        "data_source": "synthetic_template",
        "test_samples": len(test),
        "test_classes": len(labels),
        "test_families": int(
            test["family_id"].nunique()
        ),
        "selected_model": selected_model,
        "selection_source": "validation_f1_macro",
        "test_results": results,
        "selected_model_report": detailed_report,
        "misclassified_count": len(errors),
        "confusion_matrix": cm.tolist(),
        "labels": labels,
        "text_overlap": 0,
        "family_overlap": 0,
    }

    with (
        REPORT_DIR / "test_report.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    print("\n" + "=" * 60)
    print("FINAL SELECTED MODEL RESULTS")
    print("=" * 60)

    print(f"Model: {selected_model}")

    print(
        json.dumps(
            results[selected_model],
            indent=4,
        )
    )

    print(f"Reports saved: {REPORT_DIR}")

    print("=" * 60)
    print("TEST EVALUATION COMPLETED")


if __name__ == "__main__":
    main()