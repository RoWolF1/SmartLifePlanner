import json
import time
import hashlib
import unicodedata
from pathlib import Path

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

DATA = ROOT / "data/benchmark/intent/benchmark.csv"
REPORTS = ROOT / "reports/intent_benchmark"

MODELS = {
    "v2.0": ROOT / "models/intent_v2/model.joblib",
    "v2.1": ROOT / "models/intent_v21/model.joblib",
}


def normalize(text):

    text = unicodedata.normalize(
        "NFC", str(text)
    )

    return " ".join(
        text.lower().strip().split()
    )


def evaluate(model, X, y, labels):

    start = time.perf_counter()

    predictions = model.predict(X)

    elapsed = time.perf_counter() - start

    correct = int((predictions == y).sum())

    report = classification_report(
        y,
        predictions,
        labels=labels,
        output_dict=True,
        zero_division=0,
    )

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
        "zero_recall_intents": [
            label
            for label in labels
            if report[label]["recall"] == 0
        ],
    }

    return metrics, predictions, report


def save_confusion_matrix(
    version, y, predictions, labels
):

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
        f"Intent {version} - Benchmark Confusion Matrix"
    )

    plt.xlabel("Predicted Intent")
    plt.ylabel("Actual Intent")

    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)

    plt.tight_layout()

    plt.savefig(
        REPORTS / f"confusion_matrix_{version}.png",
        dpi=200,
    )

    plt.close()


def save_comparison_chart(results):

    columns = [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
    ]

    df = pd.DataFrame(results).T

    chart = (
        df[columns].astype(float) * 100
    ).plot(
        kind="bar",
        figsize=(12, 7),
        color=[
            "#2563eb",
            "#16a34a",
            "#d97706",
            "#9333ea",
        ],
    )

    chart.set_title(
        "Intent v2.0 vs v2.1 - Common Benchmark"
    )

    chart.set_ylabel("Score (%)")
    chart.set_ylim(0, 110)

    plt.xticks(rotation=0)

    for container in chart.containers:

        chart.bar_label(
            container,
            fmt="%.2f",
            fontsize=9,
        )

    plt.tight_layout()

    plt.savefig(
        REPORTS / "benchmark_comparison.png",
        dpi=200,
    )

    plt.close()


def save_recall_chart(reports, labels):

    df = pd.DataFrame({
        version: [
            report[label]["recall"] * 100
            for label in labels
        ]
        for version, report in reports.items()
    }, index=labels)

    chart = df.plot(
        kind="barh",
        figsize=(13, 12),
        color=["#94a3b8", "#16a34a"],
    )

    chart.set_title(
        "Benchmark Recall by Intent"
    )

    chart.set_xlabel("Recall (%)")
    chart.set_xlim(0, 110)

    plt.tight_layout()

    plt.savefig(
        REPORTS / "recall_comparison.png",
        dpi=200,
    )

    plt.close()


def main():

    REPORTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 60)
    print("INTENT BENCHMARK EVALUATION")
    print("=" * 60)

    df = pd.read_csv(
        DATA,
        encoding="utf-8-sig",
    )

    required = {
        "benchmark_id",
        "text",
        "intent",
        "source",
        "review_status",
    }

    assert required.issubset(df.columns)

    assert not df[
        list(required)
    ].isna().any().any()

    assert len(df) == 200
    assert df["intent"].nunique() == 20

    assert df[
        "benchmark_id"
    ].is_unique

    assert df[
        "intent"
    ].value_counts().eq(10).all()

    normalized = df["text"].map(normalize)

    assert normalized.is_unique
    assert not normalized.eq("").any()

    labels = sorted(
        df["intent"].unique()
    )

    approved_count = int(
        df["review_status"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("approved")
        .sum()
    )

    human_review_complete = (
        approved_count == len(df)
    )

    print("Benchmark samples: 200")
    print("Total intents: 20")
    print("Samples per intent: 10")

    print(
        f"Human reviewed: "
        f"{approved_count}/200"
    )

    if not human_review_complete:

        print(
            "[WARNING] Preliminary results: "
            "human review incomplete"
        )

    # Recheck overlap against original datasets

    for version in [
        "intent_v2",
        "intent_v21",
    ]:

        original = pd.read_csv(
            ROOT / "data/raw"
            / version / "intents.csv",
            encoding="utf-8-sig",
        )

        overlap = (
            set(normalized)
            & set(
                original["text"].map(normalize)
            )
        )

        assert not overlap, (
            f"Exact text overlap: {version}"
        )

        print(
            f"[PASS] No exact overlap: {version}"
        )

    X = normalized
    y = df["intent"]

    results = {}
    reports = {}
    model_hashes = {}

    output = df.copy()

    for version, path in MODELS.items():

        assert path.exists(), (
            f"Missing model: {path}"
        )

        model = joblib.load(path)

        assert set(
            model.classes_
        ) == set(labels)

        model_hashes[version] = (
            hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
        )

        metrics, predictions, report = evaluate(
            model,
            X,
            y,
            labels,
        )

        results[version] = metrics
        reports[version] = report

        output[f"prediction_{version}"] = (
            predictions
        )

        output[f"correct_{version}"] = (
            y == predictions
        )

        print("\n" + "-" * 60)
        print(f"MODEL: {version}")
        print("-" * 60)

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
            f"{metrics['correct']}/200"
        )

        print(
            f"Incorrect: "
            f"{metrics['incorrect']}"
        )

        print(
            f"Average latency: "
            f"{metrics['average_latency_ms']:.4f} ms"
        )

        print(
            f"Zero recall intents: "
            f"{metrics['zero_recall_intents']}"
        )

        print(
            classification_report(
                y,
                predictions,
                labels=labels,
                zero_division=0,
            )
        )

        pd.DataFrame(report).T.to_csv(
            REPORTS
            / f"classification_report_{version}.csv",
            encoding="utf-8-sig",
        )

        save_confusion_matrix(
            version,
            y,
            predictions,
            labels,
        )

    # Paired comparison on the same questions

    old_correct = output["correct_v2.0"]
    new_correct = output["correct_v2.1"]

    both_correct = int(
        (old_correct & new_correct).sum()
    )

    both_wrong = int(
        (~old_correct & ~new_correct).sum()
    )

    improved = int(
        (~old_correct & new_correct).sum()
    )

    regressed = int(
        (old_correct & ~new_correct).sum()
    )

    assert (
        both_correct
        + both_wrong
        + improved
        + regressed
    ) == 200

    accuracy_change = (
        results["v2.1"]["accuracy"]
        - results["v2.0"]["accuracy"]
    ) * 100

    f1_change = (
        results["v2.1"]["f1_macro"]
        - results["v2.0"]["f1_macro"]
    ) * 100

    output.to_csv(
        REPORTS / "benchmark_predictions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    output[~new_correct].to_csv(
        REPORTS / "v21_misclassified.csv",
        index=False,
        encoding="utf-8-sig",
    )

    output[
        old_correct & ~new_correct
    ].to_csv(
        REPORTS / "regression_samples.csv",
        index=False,
        encoding="utf-8-sig",
    )

    output[
        ~old_correct & new_correct
    ].to_csv(
        REPORTS / "improved_samples.csv",
        index=False,
        encoding="utf-8-sig",
    )

    per_intent = pd.DataFrame([
        {
            "intent": label,
            "recall_v20": reports[
                "v2.0"
            ][label]["recall"],
            "recall_v21": reports[
                "v2.1"
            ][label]["recall"],
            "f1_v20": reports[
                "v2.0"
            ][label]["f1-score"],
            "f1_v21": reports[
                "v2.1"
            ][label]["f1-score"],
        }
        for label in labels
    ])

    per_intent.to_csv(
        REPORTS / "per_intent_comparison.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Proposed acceptance criteria

    checks = {
        "accuracy_at_least_85": (
            results["v2.1"]["accuracy"] >= 0.85
        ),
        "f1_at_least_80": (
            results["v2.1"]["f1_macro"] >= 0.80
        ),
        "no_zero_recall": (
            len(
                results["v2.1"]["zero_recall_intents"]
            ) == 0
        ),
        "better_accuracy_than_v20": (
            accuracy_change > 0
        ),
        "better_f1_than_v20": (
            f1_change > 0
        ),
    }

    benchmark_pass = all(checks.values())

    final_report = {
        "benchmark_samples": len(df),
        "total_intents": len(labels),
        "human_reviewed_samples": approved_count,
        "human_review_complete": human_review_complete,
        "evaluation_status": (
            "reviewed"
            if human_review_complete
            else "preliminary"
        ),
        "benchmark_sha256": hashlib.sha256(
            DATA.read_bytes()
        ).hexdigest(),
        "model_sha256": model_hashes,
        "results": results,
        "paired_comparison": {
            "both_correct": both_correct,
            "both_wrong": both_wrong,
            "improved_by_v21": improved,
            "regressed_by_v21": regressed,
            "accuracy_change_pp": accuracy_change,
            "f1_change_pp": f1_change,
        },
        "acceptance_checks": checks,
        "benchmark_pass": benchmark_pass,
        "integration_ready": False,
    }

    with (
        REPORTS / "benchmark_evaluation.json"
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

    save_comparison_chart(results)

    save_recall_chart(
        reports,
        labels,
    )

    print("\n" + "=" * 60)
    print("PAIRED COMPARISON")
    print("=" * 60)

    print(f"Both correct: {both_correct}")
    print(f"Both wrong: {both_wrong}")
    print(f"Improved by v2.1: {improved}")
    print(f"Regressed by v2.1: {regressed}")

    print(
        f"Accuracy change: "
        f"{accuracy_change:+.2f} percentage points"
    )

    print(
        f"F1 change: "
        f"{f1_change:+.2f} percentage points"
    )

    print("\nACCEPTANCE CHECKS")

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    print(
        f"\nBenchmark criteria: "
        f"{'PASS' if benchmark_pass else 'FAIL'}"
    )

    print(
        f"Human review complete: "
        f"{human_review_complete}"
    )

    print(
        "Integration ready: False "
        "(router safety tests pending)"
    )

    print(f"Reports: {REPORTS}")

    print("=" * 60)
    print("BENCHMARK EVALUATION COMPLETED")


if __name__ == "__main__":
    main()