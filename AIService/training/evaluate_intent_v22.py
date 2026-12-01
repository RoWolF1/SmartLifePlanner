import json
import time
import hashlib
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

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents,
)


ROOT = Path(__file__).resolve().parents[1]

REPORTS = ROOT / "reports/intent_v22"

MODELS = {
    "v2.0": ROOT / "models/intent_v2/model.joblib",
    "v2.1": ROOT / "models/intent_v21/model.joblib",
    "v2.2": ROOT / "models/intent_v22/model.joblib",
}

DATASETS = {
    "test": ROOT / "data/processed/intent_v22/test.csv",
    "benchmark": ROOT / "data/benchmark/intent/benchmark.csv",
}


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


def evaluate_model(
    model,
    df,
    dataset_name,
    version,
):

    X = df["text"].map(normalize_text)
    y = df["intent"]

    labels = sorted(y.unique())

    assert set(model.classes_) == set(labels)

    start = time.perf_counter()

    predictions = model.predict(X)

    elapsed = time.perf_counter() - start

    metrics = calculate_metrics(
        y,
        predictions,
    )

    correct = int(
        (y == predictions).sum()
    )

    metrics.update({
        "samples": len(df),
        "correct": correct,
        "incorrect": len(df) - correct,
        "inference_seconds": elapsed,
        "average_latency_ms": (
            elapsed / len(df) * 1000
        ),
    })

    report = classification_report(
        y,
        predictions,
        labels=labels,
        output_dict=True,
        zero_division=0,
    )

    metrics["zero_recall_intents"] = [
        label
        for label in labels
        if report[label]["recall"] == 0
    ]

    metrics["progress_analysis_recall"] = (
        report["progress_analysis"]["recall"]
    )

    # Evaluate existing accent-free questions

    accent_free_mask = X.map(
        lambda text: (
            text == remove_vietnamese_accents(text)
        )
    )

    accent_free_count = int(
        accent_free_mask.sum()
    )

    metrics["accent_free_samples"] = (
        accent_free_count
    )

    if accent_free_count > 0:

        accent_free_correct = int(
            (
                y[accent_free_mask]
                == predictions[accent_free_mask]
            ).sum()
        )

        metrics["accent_free_correct"] = (
            accent_free_correct
        )

        metrics["accent_free_accuracy"] = (
            accent_free_correct
            / accent_free_count
        )

    else:

        metrics["accent_free_correct"] = 0
        metrics["accent_free_accuracy"] = None

    # Export predictions

    output = df.copy()

    output["predicted_intent"] = predictions

    output["correct"] = (
        output["intent"]
        == output["predicted_intent"]
    )

    prefix = f"{dataset_name}_{version}"

    output.to_csv(
        REPORTS / f"{prefix}_predictions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    output[~output["correct"]].to_csv(
        REPORTS / f"{prefix}_errors.csv",
        index=False,
        encoding="utf-8-sig",
    )

    pd.DataFrame(report).T.to_csv(
        REPORTS / f"{prefix}_classification.csv",
        encoding="utf-8-sig",
    )

    # Confusion matrix

    matrix = confusion_matrix(
        y,
        predictions,
        labels=labels,
    )

    pd.DataFrame(
        matrix,
        index=labels,
        columns=labels,
    ).to_csv(
        REPORTS / f"{prefix}_confusion_matrix.csv",
        encoding="utf-8-sig",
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
        f"{dataset_name.upper()} - Intent {version}"
    )

    plt.xlabel("Predicted Intent")
    plt.ylabel("Actual Intent")

    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)

    plt.tight_layout()

    plt.savefig(
        REPORTS / f"{prefix}_confusion_matrix.png",
        dpi=200,
    )

    plt.close()

    print("\n" + "-" * 60)
    print(f"MODEL: {version}")
    print(f"DATASET: {dataset_name}")
    print("-" * 60)

    for key in [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
    ]:

        print(
            f"{key}: {metrics[key]:.2%}"
        )

    print(
        f"Correct: {correct}/{len(df)}"
    )

    print(
        f"Incorrect: {metrics['incorrect']}"
    )

    print(
        f"Latency: "
        f"{metrics['average_latency_ms']:.4f} ms"
    )

    print(
        f"Zero recall intents: "
        f"{metrics['zero_recall_intents']}"
    )

    print(
        f"Progress analysis recall: "
        f"{metrics['progress_analysis_recall']:.2%}"
    )

    if accent_free_count:

        print(
            f"Accent-free accuracy: "
            f"{metrics['accent_free_accuracy']:.2%}"
            f" ({metrics['accent_free_correct']}"
            f"/{accent_free_count})"
        )

    print(
        classification_report(
            y,
            predictions,
            labels=labels,
            zero_division=0,
        )
    )

    return metrics, predictions


def save_comparison_chart(
    results,
    dataset_name,
):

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
        f"Intent Model Comparison - {dataset_name}"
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
        REPORTS / f"{dataset_name}_comparison.png",
        dpi=200,
    )

    plt.close()


def main():

    REPORTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 60)
    print("INTENT V2.2 - MODEL EVALUATION")
    print("=" * 60)

    models = {}
    model_hashes = {}

    for version, path in MODELS.items():

        assert path.exists(), (
            f"Missing model: {path}"
        )

        models[version] = joblib.load(path)

        model_hashes[version] = (
            hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
        )

        print(f"[PASS] Loaded {version}")

    train = pd.read_csv(
        ROOT / "data/processed/intent_v22/train.csv",
        encoding="utf-8-sig",
    )

    val = pd.read_csv(
        ROOT / "data/processed/intent_v22/validation.csv",
        encoding="utf-8-sig",
    )

    results = {}
    dataset_hashes = {}
    paired_comparisons = {}

    for dataset_name, path in DATASETS.items():

        df = pd.read_csv(
            path,
            encoding="utf-8-sig",
        )

        assert df["intent"].nunique() == 20

        assert not df[
            ["text", "intent"]
        ].isna().any().any()

        assert df["text"].map(
            normalize_text
        ).is_unique

        dataset_hashes[dataset_name] = (
            hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
        )

        if dataset_name == "test":

            assert len(df) == 900

            assert df["family_id"].nunique() == 60

            assert df["intent"].value_counts().eq(
                45
            ).all()

            assert not (
                set(df["family_id"])
                & set(train["family_id"])
            )

            assert not (
                set(df["family_id"])
                & set(val["family_id"])
            )

            assert not (
                set(df["text"].map(normalize_text))
                & set(train["text"].map(normalize_text))
            )

            assert not (
                set(df["text"].map(normalize_text))
                & set(val["text"].map(normalize_text))
            )

            print(
                "[PASS] No test/train/validation overlap"
            )

            versions = ["v2.1", "v2.2"]

        else:

            assert len(df) == 200

            assert df["intent"].value_counts().eq(
                10
            ).all()

            benchmark_texts = set(
                df["text"].map(normalize_text)
            )

            for version_dir in [
                "intent_v2",
                "intent_v21",
                "intent_v22",
            ]:

                original = pd.read_csv(
                    ROOT / "data/raw"
                    / version_dir / "intents.csv",
                    encoding="utf-8-sig",
                )

                assert not (
                    benchmark_texts
                    & set(
                        original["text"].map(
                            normalize_text
                        )
                    )
                )

            print(
                "[PASS] No exact benchmark overlap"
            )

            versions = [
                "v2.0",
                "v2.1",
                "v2.2",
            ]

        results[dataset_name] = {}

        output = df.copy()

        for version in versions:

            metrics, predictions = evaluate_model(
                models[version],
                df,
                dataset_name,
                version,
            )

            results[dataset_name][version] = (
                metrics
            )

            output[f"prediction_{version}"] = (
                predictions
            )

            output[f"correct_{version}"] = (
                output["intent"] == predictions
            )

        output.to_csv(
            REPORTS
            / f"{dataset_name}_all_predictions.csv",
            index=False,
            encoding="utf-8-sig",
        )

        old = output["correct_v2.1"]
        new = output["correct_v2.2"]

        paired_comparisons[dataset_name] = {
            "both_correct": int(
                (old & new).sum()
            ),
            "both_wrong": int(
                (~old & ~new).sum()
            ),
            "improved_by_v22": int(
                (~old & new).sum()
            ),
            "regressed_by_v22": int(
                (old & ~new).sum()
            ),
        }

        output[
            old & ~new
        ].to_csv(
            REPORTS
            / f"{dataset_name}_regressions.csv",
            index=False,
            encoding="utf-8-sig",
        )

        output[
            ~old & new
        ].to_csv(
            REPORTS
            / f"{dataset_name}_improvements.csv",
            index=False,
            encoding="utf-8-sig",
        )

        save_comparison_chart(
            results[dataset_name],
            dataset_name,
        )

    # Acceptance criteria

    test_v22 = results["test"]["v2.2"]

    benchmark_v22 = results[
        "benchmark"
    ]["v2.2"]

    benchmark_v21 = results[
        "benchmark"
    ]["v2.1"]

    accent_accuracy = benchmark_v22[
        "accent_free_accuracy"
    ]

    checks = {
        "test_accuracy_at_least_90": (
            test_v22["accuracy"] >= 0.90
        ),
        "test_f1_at_least_85": (
            test_v22["f1_macro"] >= 0.85
        ),
        "benchmark_accuracy_at_least_85": (
            benchmark_v22["accuracy"] >= 0.85
        ),
        "benchmark_f1_at_least_85": (
            benchmark_v22["f1_macro"] >= 0.85
        ),
        "benchmark_better_than_v21": (
            benchmark_v22["accuracy"]
            > benchmark_v21["accuracy"]
        ),
        "accent_free_accuracy_at_least_85": (
            accent_accuracy is not None
            and accent_accuracy >= 0.85
        ),
        "progress_analysis_recall_at_least_80": (
            benchmark_v22[
                "progress_analysis_recall"
            ] >= 0.80
        ),
        "no_zero_recall": (
            not test_v22["zero_recall_intents"]
            and not benchmark_v22[
                "zero_recall_intents"
            ]
        ),
    }

    final_report = {
        "model_version": "intent-v2.2",
        "evaluation_type": "development_evaluation",
        "independent_final_test": False,
        "model_hashes": model_hashes,
        "dataset_hashes": dataset_hashes,
        "results": results,
        "paired_comparisons": paired_comparisons,
        "acceptance_checks": checks,
        "development_criteria_pass": all(
            checks.values()
        ),
        "integration_ready": False,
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

    print("\n" + "=" * 60)
    print("FINAL MODEL COMPARISON")
    print("=" * 60)

    for dataset_name, metrics in results.items():

        print(f"\nDATASET: {dataset_name}")

        for version, values in metrics.items():

            print(
                f"{version}: "
                f"Accuracy={values['accuracy']:.2%} | "
                f"F1={values['f1_macro']:.2%} | "
                f"Correct={values['correct']}"
                f"/{values['samples']}"
            )

        print(
            "Paired comparison:",
            paired_comparisons[dataset_name],
        )

    print("\nACCEPTANCE CHECKS")

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    print(
        "\nDevelopment criteria:",
        "PASS" if all(checks.values()) else "FAIL",
    )

    print("Independent final test: False")
    print("Integration ready: False")

    print(f"Reports: {REPORTS}")

    print("=" * 60)
    print("INTENT V2.2 EVALUATION COMPLETED")


if __name__ == "__main__":
    main()