import json
import time
from pathlib import Path
from itertools import combinations

import joblib
import pandas as pd
import matplotlib

matplotlib.use("Agg")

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

DATA = ROOT / "data/processed/intent_v21"
MODELS = ROOT / "models/intent_v21"
REPORTS = ROOT / "reports/intent_v21"

MODEL_NAMES = [
    "LogisticRegression",
    "LinearSVM",
    "MultinomialNB",
]


def evaluate_model(model, X, y):

    start = time.perf_counter()

    predictions = model.predict(X)

    elapsed = time.perf_counter() - start

    correct = int((predictions == y).sum())

    metrics = {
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
        "correct": correct,
        "incorrect": len(y) - correct,
        "inference_seconds": elapsed,
        "average_latency_ms": (
            elapsed / len(y) * 1000
        ),
    }

    return metrics, predictions


def save_confusion_matrix(y, predictions, labels):

    matrix = confusion_matrix(
        y,
        predictions,
        labels=labels,
    )

    plt.figure(figsize=(17, 14))

    sns.heatmap(
        matrix,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=labels,
        yticklabels=labels,
    )

    plt.title(
        "Intent v2.1 - Confusion Matrix"
    )

    plt.xlabel("Predicted Intent")
    plt.ylabel("Actual Intent")

    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)

    plt.tight_layout()

    plt.savefig(
        REPORTS / "confusion_matrix.png",
        dpi=200,
    )

    plt.close()


def save_comparison_chart(results):

    df = pd.DataFrame(results).T

    columns = [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
    ]

    chart = (df[columns] * 100).plot(
        kind="bar",
        figsize=(12, 7),
    )

    chart.set_title(
        "Intent v2.1 - Test Model Comparison"
    )

    chart.set_ylabel("Score (%)")
    chart.set_ylim(0, 110)

    plt.xticks(rotation=0)
    plt.legend(loc="lower right")

    for container in chart.containers:

        chart.bar_label(
            container,
            fmt="%.1f",
            fontsize=8,
        )

    plt.tight_layout()

    plt.savefig(
        REPORTS / "model_comparison.png",
        dpi=200,
    )

    plt.close()


def save_recall_chart(report, labels):

    values = [
        report[label]["recall"] * 100
        for label in labels
    ]

    plt.figure(figsize=(12, 9))

    colors = [
        "#16a34a" if value >= 90
        else "#d97706" if value >= 50
        else "#dc2626"
        for value in values
    ]

    bars = plt.barh(
        labels,
        values,
        color=colors,
    )

    plt.bar_label(
        bars,
        fmt="%.1f%%",
        padding=3,
    )

    plt.xlim(0, 110)
    plt.xlabel("Recall (%)")

    plt.title(
        "Intent v2.1 - Recall by Intent"
    )

    plt.tight_layout()

    plt.savefig(
        REPORTS / "recall_by_intent.png",
        dpi=200,
    )

    plt.close()


def main():

    REPORTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 60)
    print("INTENT V2.1 - TEST EVALUATION")
    print("=" * 60)

    splits = {
        name: pd.read_csv(
            DATA / f"{name}.csv",
            encoding="utf-8-sig",
        )
        for name in [
            "train",
            "validation",
            "test",
        ]
    }

    test = splits["test"]

    assert len(test) == 900
    assert test["intent"].nunique() == 20
    assert test["family_id"].nunique() == 60

    assert (
        test["intent"]
        .value_counts()
        .eq(45)
        .all()
    )

    # Check text and family leakage

    for column in ["text", "family_id"]:

        for left, right in combinations(
            splits, 2
        ):

            overlap = (
                set(splits[left][column])
                & set(splits[right][column])
            )

            assert not overlap, (
                f"Leakage: {column}, "
                f"{left}, {right}"
            )

    print("Test samples: 900")
    print("Test classes: 20")
    print("Test families: 60")
    print("[PASS] No text or family leakage")

    with (
        REPORTS / "training_report.json"
    ).open(
        encoding="utf-8"
    ) as file:

        training_report = json.load(file)

    selected_model = training_report[
        "selected_model"
    ]

    print(f"Selected model: {selected_model}")

    X_test = test["text"]
    y_test = test["intent"]

    labels = sorted(
        y_test.unique()
    )

    results = {}

    selected_predictions = None

    # Evaluate all trained models

    for name in MODEL_NAMES:

        model = joblib.load(
            MODELS / f"{name}.joblib"
        )

        metrics, predictions = evaluate_model(
            model,
            X_test,
            y_test,
        )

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
            f"{metrics['correct']}/900"
        )

        print(
            f"Incorrect: "
            f"{metrics['incorrect']}"
        )

        print(
            f"Average latency: "
            f"{metrics['average_latency_ms']:.4f} ms"
        )

        if name == selected_model:

            selected_predictions = predictions

    assert selected_predictions is not None

    # Classification report

    report = classification_report(
        y_test,
        selected_predictions,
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
            selected_predictions,
            labels=labels,
            zero_division=0,
        )
    )

    pd.DataFrame(report).T.to_csv(
        REPORTS / "classification_report.csv",
        encoding="utf-8-sig",
    )

    # Save predictions

    predictions_df = test.copy()

    predictions_df["predicted_intent"] = (
        selected_predictions
    )

    predictions_df["correct"] = (
        predictions_df["intent"]
        == predictions_df["predicted_intent"]
    )

    predictions_df.to_csv(
        REPORTS / "test_predictions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    errors = predictions_df[
        ~predictions_df["correct"]
    ]

    errors.to_csv(
        REPORTS / "misclassified_samples.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Family-level evaluation

    family_results = (
        predictions_df
        .groupby(["intent", "family_id"])
        ["correct"]
        .agg(["sum", "count", "mean"])
        .reset_index()
    )

    family_results.to_csv(
        REPORTS / "family_evaluation.csv",
        index=False,
        encoding="utf-8-sig",
    )

    zero_recall_intents = [
        label
        for label in labels
        if report[label]["recall"] == 0
    ]

    final_report = {
        "model_version": "intent-v2.1",
        "test_samples": len(test),
        "test_families": 60,
        "total_intents": 20,
        "selected_model": selected_model,
        "selection_metric": "validation_f1_macro",
        "data_source": "synthetic_template",
        "text_overlap": 0,
        "family_overlap": 0,
        "results": results,
        "selected_model_metrics": results[
            selected_model
        ],
        "zero_recall_intents": zero_recall_intents,
        "fully_correct_families": int(
            family_results["mean"].eq(1).sum()
        ),
        "fully_incorrect_families": int(
            family_results["mean"].eq(0).sum()
        ),
    }

    with (
        REPORTS / "evaluation_report.json"
    ).open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            final_report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    # Generate charts

    save_confusion_matrix(
        y_test,
        selected_predictions,
        labels,
    )

    save_comparison_chart(results)

    save_recall_chart(
        report,
        labels,
    )

    print("=" * 60)
    print("FINAL SELECTED MODEL RESULTS")
    print("=" * 60)

    print(f"Model: {selected_model}")

    print(
        json.dumps(
            results[selected_model],
            indent=4,
        )
    )

    print(
        f"Zero recall intents: "
        f"{zero_recall_intents}"
    )

    print(
        "Fully correct families: "
        f"{final_report['fully_correct_families']}/60"
    )

    print(
        "Fully incorrect families: "
        f"{final_report['fully_incorrect_families']}/60"
    )

    print(f"Reports saved: {REPORTS}")

    print("=" * 60)
    print("TEST EVALUATION COMPLETED")


if __name__ == "__main__":
    main()