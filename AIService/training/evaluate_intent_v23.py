import json
import time
import hashlib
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
    confusion_matrix
)

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents
)


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = ROOT / "reports/intent_v23/evaluation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATHS = {
    "v2.0": ROOT / "models/intent_v2/model.joblib",
    "v2.1": ROOT / "models/intent_v21/model.joblib",
    "v2.2": ROOT / "models/intent_v22/model.joblib",
    "v2.3": ROOT / "models/intent_v23/model.joblib"
}

TEST_PATH = (
    ROOT / "data/processed/intent_v23/test.csv"
)

BENCHMARK_PATH = (
    ROOT / "data/benchmark/intent/benchmark.csv"
)


# ==================================================
# 2. UTILITIES
# ==================================================

def sha256_file(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def load_dataset(path):

    df = pd.read_csv(
        path,
        encoding="utf-8-sig"
    )

    required = {"text", "intent"}

    assert required.issubset(df.columns)
    assert not df[list(required)].isna().any().any()

    df["text"] = df["text"].map(normalize_text)

    assert not df["text"].eq("").any()
    assert not df["text"].duplicated().any()

    return df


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
                zero_division=0
            )
        ),

        "recall_macro": float(
            recall_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0
            )
        ),

        "f1_macro": float(
            f1_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0
            )
        ),

        "correct": int(
            sum(y_true.to_numpy() == y_pred)
        ),

        "total": len(y_true)
    }


# ==================================================
# 3. LOAD DATASETS
# ==================================================

print("=" * 70)
print("SMARTLIFEPLANNER - INTENT V2.3 EVALUATION")
print("=" * 70)

test_df = load_dataset(TEST_PATH)
benchmark_df = load_dataset(BENCHMARK_PATH)

assert len(test_df) == 900
assert len(benchmark_df) == 200

labels = sorted(test_df["intent"].unique())

assert len(labels) == 20
assert set(benchmark_df["intent"]) == set(labels)

assert test_df["intent"].value_counts().eq(45).all()
assert benchmark_df["intent"].value_counts().eq(10).all()

print(f"Test samples: {len(test_df)}")
print(f"Benchmark samples: {len(benchmark_df)}")
print(f"Intent classes: {len(labels)}")


# ==================================================
# 4. DATA LEAKAGE CHECK
# ==================================================

for version in ["v21", "v22", "v23"]:

    path = (
        ROOT /
        f"data/processed/intent_{version}/test.csv"
    )

    assert sha256_file(path) == sha256_file(TEST_PATH)

    print(f"[PASS] Test unchanged: {version}")


for split in ["train", "validation"]:

    path = (
        ROOT /
        f"data/processed/intent_v23/{split}.csv"
    )

    df = load_dataset(path)

    assert not (
        set(df["text"]) &
        set(test_df["text"])
    )

    assert not (
        set(df["family_id"]) &
        set(test_df["family_id"])
    )

    assert not (
        set(df["text"].map(remove_vietnamese_accents)) &
        set(test_df["text"].map(remove_vietnamese_accents))
    )

    print(f"[PASS] No checked leakage: {split}/test")


for version in ["v2", "v21", "v22", "v23"]:

    raw_path = (
        ROOT /
        f"data/raw/intent_{version}/intents.csv"
    )

    raw_df = load_dataset(raw_path)

    assert not (
        set(raw_df["text"]) &
        set(benchmark_df["text"])
    ), f"Benchmark overlap: {version}"

    print(f"[PASS] Benchmark exact overlap: {version}")


# ==================================================
# 5. LOAD MODELS
# ==================================================

models = {}

for version, path in MODEL_PATHS.items():

    if not path.exists():
        raise FileNotFoundError(path)

    models[version] = joblib.load(path)

    assert set(models[version].classes_) == set(labels)

    print(f"[PASS] Loaded model {version}")


# ==================================================
# 6. EVALUATION FUNCTION
# ==================================================

def evaluate_model(model, df, version, dataset_name):

    X = df["text"]
    y = df["intent"]

    # Warm-up
    model.predict(X.iloc[:5])

    start = time.perf_counter()

    predictions = model.predict(X)

    elapsed = time.perf_counter() - start

    metrics = calculate_metrics(y, predictions)

    metrics["batch_latency_ms_per_sample"] = (
        elapsed / len(df)
    ) * 1000

    report = classification_report(
        y,
        predictions,
        labels=labels,
        output_dict=True,
        zero_division=0
    )

    metrics["progress_recall"] = float(
        report["progress_analysis"]["recall"]
    )

    # Accent-free samples

    accent_mask = (
        X == X.map(remove_vietnamese_accents)
    )

    accent_count = int(accent_mask.sum())

    metrics["accent_free_samples"] = accent_count

    metrics["accent_free_accuracy"] = (
        float(
            accuracy_score(
                y[accent_mask],
                predictions[accent_mask.to_numpy()]
            )
        )
        if accent_count > 0
        else None
    )

    metrics["per_intent_recall"] = {
        label: float(report[label]["recall"])
        for label in labels
    }

    prefix = f"{dataset_name}_{version}"

    # Save predictions

    output = df.copy()

    output["predicted_intent"] = predictions

    output["correct"] = (
        output["intent"] ==
        output["predicted_intent"]
    )

    output.to_csv(
        REPORT_DIR / f"{prefix}_predictions.csv",
        index=False,
        encoding="utf-8-sig"
    )

    output[~output["correct"]].to_csv(
        REPORT_DIR / f"{prefix}_errors.csv",
        index=False,
        encoding="utf-8-sig"
    )

    pd.DataFrame(report).transpose().to_csv(
        REPORT_DIR / f"{prefix}_classification.csv",
        encoding="utf-8-sig"
    )

    # Confusion matrix

    cm = confusion_matrix(
        y,
        predictions,
        labels=labels
    )

    cm_df = pd.DataFrame(
        cm,
        index=labels,
        columns=labels
    )

    cm_df.to_csv(
        REPORT_DIR / f"{prefix}_confusion_matrix.csv",
        encoding="utf-8-sig"
    )

    plt.figure(figsize=(17, 14))

    sns.heatmap(
        cm_df,
        annot=True,
        fmt="d",
        cmap="Blues"
    )

    plt.title(
        f"Intent {version} - {dataset_name} Confusion Matrix"
    )

    plt.xlabel("Predicted Intent")
    plt.ylabel("Actual Intent")
    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)
    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / f"{prefix}_confusion_matrix.png",
        dpi=200
    )

    plt.close()

    print("\n" + "-" * 60)
    print(f"{dataset_name.upper()} - {version}")
    print("-" * 60)

    for key in [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
        "progress_recall",
        "accent_free_accuracy"
    ]:

        value = metrics[key]

        print(
            f"{key:25}: "
            + (
                f"{value:.2%}"
                if value is not None
                else "N/A"
            )
        )

    print(
        f"Correct: {metrics['correct']}/{len(df)}"
    )

    print(
        f"Latency: "
        f"{metrics['batch_latency_ms_per_sample']:.4f} ms"
    )

    return metrics, predictions


# ==================================================
# 7. RUN EVALUATION
# ==================================================

results = {
    "test": {},
    "benchmark": {}
}

all_predictions = {}

evaluation_sets = {
    "test": (
        test_df,
        ["v2.1", "v2.2", "v2.3"]
    ),

    "benchmark": (
        benchmark_df,
        ["v2.0", "v2.1", "v2.2", "v2.3"]
    )
}

for dataset_name, (df, versions) in evaluation_sets.items():

    combined = df.copy()

    for version in versions:

        metrics, predictions = evaluate_model(
            models[version],
            df,
            version,
            dataset_name
        )

        results[dataset_name][version] = metrics

        combined[version] = predictions

    all_predictions[dataset_name] = combined

    combined.to_csv(
        REPORT_DIR /
        f"{dataset_name}_all_predictions.csv",
        index=False,
        encoding="utf-8-sig"
    )


# ==================================================
# 8. PAIRED COMPARISON
# ==================================================

paired_results = {}

for dataset_name, df in all_predictions.items():

    old_correct = (
        df["v2.2"] == df["intent"]
    )

    new_correct = (
        df["v2.3"] == df["intent"]
    )

    improved = ~old_correct & new_correct

    regressed = old_correct & ~new_correct

    paired_results[dataset_name] = {
        "both_correct": int(
            (old_correct & new_correct).sum()
        ),

        "both_wrong": int(
            (~old_correct & ~new_correct).sum()
        ),

        "improved": int(improved.sum()),

        "regressed": int(regressed.sum())
    }

    df[improved].to_csv(
        REPORT_DIR /
        f"{dataset_name}_improvements.csv",
        index=False,
        encoding="utf-8-sig"
    )

    df[regressed].to_csv(
        REPORT_DIR /
        f"{dataset_name}_regressions.csv",
        index=False,
        encoding="utf-8-sig"
    )


# ==================================================
# 9. COMPARISON CHARTS
# ==================================================

for dataset_name, versions in results.items():

    comparison = pd.DataFrame({
        version: [
            metrics["accuracy"] * 100,
            metrics["precision_macro"] * 100,
            metrics["recall_macro"] * 100,
            metrics["f1_macro"] * 100
        ]

        for version, metrics in versions.items()

    }, index=[
        "Accuracy",
        "Precision",
        "Recall",
        "Macro F1"
    ])

    comparison.to_csv(
        REPORT_DIR /
        f"{dataset_name}_comparison.csv",
        encoding="utf-8-sig"
    )

    ax = comparison.plot(
        kind="bar",
        figsize=(14, 8)
    )

    for container in ax.containers:

        ax.bar_label(
            container,
            fmt="%.2f",
            padding=3,
            fontsize=8
        )

    plt.title(
        f"Intent Model Comparison - {dataset_name}"
    )

    plt.ylabel("Score (%)")
    plt.ylim(0, 110)
    plt.xticks(rotation=0)
    plt.tight_layout()

    plt.savefig(
        REPORT_DIR /
        f"{dataset_name}_comparison.png",
        dpi=200
    )

    plt.close()


# ==================================================
# 10. PER-INTENT RECALL
# ==================================================

recall_df = pd.DataFrame({

    version: {
        label: value * 100

        for label, value in
        metrics["per_intent_recall"].items()
    }

    for version, metrics in
    results["benchmark"].items()
})

recall_df.to_csv(
    REPORT_DIR / "benchmark_recall_comparison.csv",
    encoding="utf-8-sig"
)

recall_df.plot(
    kind="barh",
    figsize=(15, 15)
)

plt.title("Benchmark Recall by Intent")
plt.xlabel("Recall (%)")
plt.xlim(0, 105)
plt.tight_layout()

plt.savefig(
    REPORT_DIR / "benchmark_recall_comparison.png",
    dpi=200
)

plt.close()


# ==================================================
# 11. ACCENT-FREE COMPARISON
# ==================================================

accent_scores = pd.Series({

    version: metrics["accent_free_accuracy"] * 100

    for version, metrics in
    results["benchmark"].items()

    if metrics["accent_free_accuracy"] is not None
})

if not accent_scores.empty:

    ax = accent_scores.plot(
        kind="bar",
        figsize=(10, 6)
    )

    for container in ax.containers:

        ax.bar_label(
            container,
            fmt="%.2f%%",
            padding=3
        )

    plt.title("Vietnamese Accent-free Accuracy")
    plt.ylabel("Accuracy (%)")
    plt.ylim(0, 110)
    plt.xticks(rotation=0)
    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "accent_free_comparison.png",
        dpi=200
    )

    plt.close()


# ==================================================
# 12. ACCEPTANCE CRITERIA
# ==================================================

v23_test = results["test"]["v2.3"]
v23_benchmark = results["benchmark"]["v2.3"]

checks = {
    "test_accuracy_at_least_90": (
        v23_test["accuracy"] >= 0.90
    ),

    "benchmark_accuracy_at_least_90": (
        v23_benchmark["accuracy"] >= 0.90
    ),

    "benchmark_macro_f1_at_least_89": (
        v23_benchmark["f1_macro"] >= 0.89
    ),

    "progress_recall_at_least_80": (
        v23_benchmark["progress_recall"] >= 0.80
    ),

    "accent_free_accuracy_at_least_85": (
        v23_benchmark["accent_free_accuracy"] is not None
        and v23_benchmark["accent_free_accuracy"] >= 0.85
    ),

    "calorie_target_recall_at_least_80": (
        v23_benchmark["per_intent_recall"][
            "calorie_target"
        ] >= 0.80
    ),

    "water_consumed_recall_at_least_80": (
        v23_benchmark["per_intent_recall"][
            "water_consumed"
        ] >= 0.80
    )
}


# ==================================================
# 13. SAVE FINAL REPORT
# ==================================================

final_report = {
    "model_version": "intent-v2.3",

    "dataset_hashes": {
        "test": sha256_file(TEST_PATH),
        "benchmark": sha256_file(BENCHMARK_PATH)
    },

    "model_hashes": {
        version: sha256_file(path)

        for version, path in MODEL_PATHS.items()
    },

    "results": results,

    "paired_comparison_v22_v23": paired_results,

    "acceptance_checks": checks,

    "development_criteria_pass": all(
        checks.values()
    ),

    "independent_final_test": False,

    "integration_ready": False,

    "limitations": [
        "Synthetic datasets",
        "Benchmark used in previous error analysis",
        "Independent human evaluation pending",
        "Confidence calibration pending",
        "Unknown and multi-intent detection pending"
    ]
}

with open(
    REPORT_DIR / "evaluation_report.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        final_report,
        f,
        ensure_ascii=False,
        indent=4
    )


# ==================================================
# 14. FINAL SUMMARY
# ==================================================

print("\n" + "=" * 70)
print("FINAL MODEL COMPARISON")
print("=" * 70)

for dataset_name, versions in results.items():

    print(f"\n{dataset_name.upper()}")

    print(
        f"{'Version':10}"
        f"{'Accuracy':12}"
        f"{'Precision':12}"
        f"{'Recall':12}"
        f"{'Macro F1':12}"
    )

    for version, metrics in versions.items():

        print(
            f"{version:10}"
            f"{metrics['accuracy']:12.2%}"
            f"{metrics['precision_macro']:12.2%}"
            f"{metrics['recall_macro']:12.2%}"
            f"{metrics['f1_macro']:12.2%}"
        )


print("\nPAIRED COMPARISON V2.2 VS V2.3")

for dataset_name, comparison in paired_results.items():

    print(f"\n{dataset_name.upper()}")

    for key, value in comparison.items():
        print(f"{key:20}: {value}")


print("\nACCEPTANCE CRITERIA")

for key, passed in checks.items():

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {key}")


print(
    f"\nPassed: {sum(checks.values())}/{len(checks)}"
)

print("\nReports:", REPORT_DIR)

print("\n[PASS] EVALUATION COMPLETED")
print("[PENDING] INDEPENDENT FINAL TEST")
print("[PENDING] CONFIDENCE CALIBRATION")
print("[PENDING] HYBRID ROUTER INTEGRATION")