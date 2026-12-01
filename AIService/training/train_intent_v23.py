import json
import time
import hashlib
from pathlib import Path
from datetime import datetime

import joblib
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sklearn

from sklearn.base import clone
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

ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data/processed/intent_v23"
OLD_DATA_DIR = ROOT_DIR / "data/processed/intent_v22"

OLD_MODEL_PATH = ROOT_DIR / "models/intent_v22/model.joblib"

MODEL_DIR = ROOT_DIR / "models/intent_v23"
REPORT_DIR = ROOT_DIR / "reports/intent_v23"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_VERSION = "intent-v2.3"
RANDOM_STATE = 42


# ==================================================
# 2. UTILITIES
# ==================================================

def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_dataset(name):
    path = DATA_DIR / f"{name}.csv"

    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path, encoding="utf-8-sig")

    required = {"text", "intent", "family_id"}

    if not required.issubset(df.columns):
        raise ValueError(f"Invalid columns: {path}")

    if df[list(required)].isna().any().any():
        raise ValueError(f"Missing values: {path}")

    df["text"] = df["text"].map(normalize_text)

    if df["text"].eq("").any():
        raise ValueError(f"Empty text: {path}")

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
        "total": int(len(y_true))
    }


def print_metrics(name, metrics):
    print(f"\n{name}")
    print("-" * 50)

    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"{key:20}: {value:.4%}")
        else:
            print(f"{key:20}: {value}")


# ==================================================
# 3. LOAD DATASETS
# ==================================================

print("=" * 70)
print("SMARTLIFEPLANNER - INTENT TRAINING V2.3")
print("=" * 70)

train_df = load_dataset("train")
val_df = load_dataset("validation")
test_df = load_dataset("test")

datasets = {
    "train": train_df,
    "validation": val_df,
    "test": test_df
}

expected_sizes = {
    "train": 4700,
    "validation": 900,
    "test": 900
}

expected_families = {
    "train": 380,
    "validation": 60,
    "test": 60
}

labels = sorted(train_df["intent"].unique())

assert len(labels) == 20

for name, df in datasets.items():

    assert len(df) == expected_sizes[name]
    assert df["family_id"].nunique() == expected_families[name]
    assert set(df["intent"]) == set(labels)
    assert not df["text"].duplicated().any()

    print(
        f"{name:12}: {len(df)} samples | "
        f"{df['family_id'].nunique()} families | "
        f"{df['intent'].nunique()} classes"
    )


# ==================================================
# 4. DATA LEAKAGE CHECK
# ==================================================

pairs = [
    ("train", "validation"),
    ("train", "test"),
    ("validation", "test")
]

for left, right in pairs:

    a = datasets[left]
    b = datasets[right]

    assert not (
        set(a["text"]) & set(b["text"])
    ), f"Text leakage: {left} - {right}"

    assert not (
        set(a["family_id"]) & set(b["family_id"])
    ), f"Family leakage: {left} - {right}"

    a_no_accent = set(
        a["text"].map(remove_vietnamese_accents)
    )

    b_no_accent = set(
        b["text"].map(remove_vietnamese_accents)
    )

    assert not (
        a_no_accent & b_no_accent
    ), f"Accent-free leakage: {left} - {right}"

    print(f"[PASS] Leakage check: {left} - {right}")


# Verify unchanged validation and test datasets

for name in ["validation", "test"]:

    old_hash = sha256_file(
        OLD_DATA_DIR / f"{name}.csv"
    )

    new_hash = sha256_file(
        DATA_DIR / f"{name}.csv"
    )

    assert old_hash == new_hash, (
        f"{name} dataset has changed!"
    )

    print(f"[PASS] {name} SHA256 unchanged")


# Verify old training data is preserved

old_train = pd.read_csv(
    OLD_DATA_DIR / "train.csv",
    encoding="utf-8-sig"
)

old_train["text"] = old_train["text"].map(
    normalize_text
)

columns = ["text", "intent", "family_id"]

old_rows = set(
    old_train[columns].itertuples(
        index=False, name=None
    )
)

new_rows = set(
    train_df[columns].itertuples(
        index=False, name=None
    )
)

assert len(old_train) == 4200
assert old_rows.issubset(new_rows)
assert len(new_rows - old_rows) == 500

print("[PASS] Original 4200 training samples preserved")
print("[PASS] Exactly 500 additional training samples")


# ==================================================
# 5. CLONE V2.2 ARCHITECTURE
# ==================================================

if not OLD_MODEL_PATH.exists():
    raise FileNotFoundError(OLD_MODEL_PATH)

old_model = joblib.load(OLD_MODEL_PATH)

# Clone hyperparameters without fitted weights
model = clone(old_model)

print("\nMODEL ARCHITECTURE")
print(model)

print("\n[PASS] V2.2 configuration cloned")
print("[PASS] No fitted weights reused")


# ==================================================
# 6. TRAIN MODEL
# ==================================================

X_train = train_df["text"]
y_train = train_df["intent"]

X_val = val_df["text"]
y_val = val_df["intent"]

print("\nTraining Intent Classification v2.3...")

start_time = time.perf_counter()

model.fit(X_train, y_train)

training_time = time.perf_counter() - start_time

print(f"Training completed in {training_time:.4f}s")


# ==================================================
# 7. TRAIN AND VALIDATION METRICS
# ==================================================

train_pred = model.predict(X_train)

start_time = time.perf_counter()

val_pred = model.predict(X_val)

inference_time = time.perf_counter() - start_time

train_metrics = calculate_metrics(
    y_train,
    train_pred
)

val_metrics = calculate_metrics(
    y_val,
    val_pred
)

old_val_pred = old_model.predict(X_val)

old_val_metrics = calculate_metrics(
    y_val,
    old_val_pred
)

print_metrics("V2.3 TRAIN METRICS", train_metrics)
print_metrics("V2.2 VALIDATION METRICS", old_val_metrics)
print_metrics("V2.3 VALIDATION METRICS", val_metrics)

latency_ms = (
    inference_time / len(val_df)
) * 1000

print(f"\nAverage batch latency: {latency_ms:.4f} ms/sample")


# ==================================================
# 8. CLASSIFICATION REPORT
# ==================================================

report = classification_report(
    y_val,
    val_pred,
    labels=labels,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report).transpose()

report_df.to_csv(
    REPORT_DIR / "validation_classification_report.csv",
    encoding="utf-8-sig"
)

predictions = val_df.copy()

predictions["predicted_v22"] = old_val_pred
predictions["predicted_intent"] = val_pred

predictions["correct"] = (
    predictions["intent"]
    == predictions["predicted_intent"]
)

predictions.to_csv(
    REPORT_DIR / "validation_predictions.csv",
    index=False,
    encoding="utf-8-sig"
)

errors = predictions[
    ~predictions["correct"]
]

errors.to_csv(
    REPORT_DIR / "validation_errors.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nCLASSIFICATION REPORT")

print(
    classification_report(
        y_val,
        val_pred,
        labels=labels,
        zero_division=0
    )
)


# ==================================================
# 9. SAVE TRAINED MODEL
# ==================================================

model_path = MODEL_DIR / "model.joblib"

joblib.dump(model, model_path)

model_size = model_path.stat().st_size

# Reload to verify saved model
reloaded_model = joblib.load(model_path)

assert (
    reloaded_model.predict(X_val) == val_pred
).all()

print("\n[PASS] Model saved and reloaded successfully")
print(f"Model path: {model_path}")
print(f"Model size: {model_size:,} bytes")


# ==================================================
# 10. CONFUSION MATRIX
# ==================================================

cm = confusion_matrix(
    y_val,
    val_pred,
    labels=labels
)

cm_df = pd.DataFrame(
    cm,
    index=labels,
    columns=labels
)

cm_df.to_csv(
    REPORT_DIR / "validation_confusion_matrix.csv",
    encoding="utf-8-sig"
)

plt.figure(figsize=(17, 14))

sns.heatmap(
    cm_df,
    annot=True,
    fmt="d",
    cmap="Blues",
    cbar=True
)

plt.title("Intent v2.3 - Validation Confusion Matrix")
plt.xlabel("Predicted Intent")
plt.ylabel("Actual Intent")

plt.xticks(rotation=45, ha="right")
plt.yticks(rotation=0)

plt.tight_layout()

plt.savefig(
    REPORT_DIR / "validation_confusion_matrix.png",
    dpi=200
)

plt.close()


# ==================================================
# 11. MODEL COMPARISON CHART
# ==================================================

metric_keys = [
    "accuracy",
    "precision_macro",
    "recall_macro",
    "f1_macro"
]

comparison = pd.DataFrame(
    {
        "v2.2": [
            old_val_metrics[k] * 100
            for k in metric_keys
        ],
        "v2.3": [
            val_metrics[k] * 100
            for k in metric_keys
        ]
    },
    index=[
        "Accuracy",
        "Precision",
        "Recall",
        "F1-score"
    ]
)

ax = comparison.plot(
    kind="bar",
    figsize=(11, 7),
    color=["#64748b", "#2563eb"],
    width=0.7
)

for container in ax.containers:
    ax.bar_label(
        container,
        fmt="%.2f%%",
        padding=3
    )

plt.title("Validation Comparison - Intent v2.2 vs v2.3")
plt.ylabel("Score (%)")
plt.ylim(0, 110)
plt.xticks(rotation=0)
plt.legend()
plt.tight_layout()

plt.savefig(
    REPORT_DIR / "validation_comparison.png",
    dpi=200
)

plt.close()


# ==================================================
# 12. PER-INTENT RECALL COMPARISON
# ==================================================

old_report = classification_report(
    y_val,
    old_val_pred,
    labels=labels,
    output_dict=True,
    zero_division=0
)

recall_comparison = pd.DataFrame(
    {
        "v2.2": [
            old_report[label]["recall"] * 100
            for label in labels
        ],
        "v2.3": [
            report[label]["recall"] * 100
            for label in labels
        ]
    },
    index=labels
)

recall_comparison.to_csv(
    REPORT_DIR / "validation_recall_comparison.csv",
    encoding="utf-8-sig"
)

ax = recall_comparison.plot(
    kind="barh",
    figsize=(13, 12),
    color=["#64748b", "#2563eb"]
)

plt.title("Recall by Intent - v2.2 vs v2.3")
plt.xlabel("Recall (%)")
plt.xlim(0, 105)
plt.legend()
plt.tight_layout()

plt.savefig(
    REPORT_DIR / "validation_recall_comparison.png",
    dpi=200
)

plt.close()


# ==================================================
# 13. TRAINING DISTRIBUTION
# ==================================================

distribution = pd.DataFrame({
    "v2.2": old_train["intent"].value_counts(),
    "v2.3": train_df["intent"].value_counts()
}).sort_index()

distribution.to_csv(
    REPORT_DIR / "training_distribution.csv",
    encoding="utf-8-sig"
)

distribution.plot(
    kind="barh",
    figsize=(12, 11),
    color=["#64748b", "#16a34a"]
)

plt.title("Training Dataset Distribution")
plt.xlabel("Number of Samples")
plt.tight_layout()

plt.savefig(
    REPORT_DIR / "training_distribution.png",
    dpi=200
)

plt.close()


# ==================================================
# 14. TRAINING REPORT JSON
# ==================================================

training_report = {
    "model_version": MODEL_VERSION,
    "created_at": datetime.now().isoformat(),
    "algorithm": "LinearSVC",
    "sklearn_version": sklearn.__version__,
    "random_state": RANDOM_STATE,

    "training_strategy": {
        "configuration_source": "intent-v2.2",
        "clone_unfitted": True,
        "grid_search": False,
        "additional_samples": 500,
        "model_parameters": repr(model)
    },

    "dataset": {
        "total_samples": 6500,
        "train_samples": len(train_df),
        "validation_samples": len(val_df),
        "test_samples": len(test_df),
        "intent_classes": len(labels),
        "train_families": 380,
        "validation_families": 60,
        "test_families": 60,
        "source": "synthetic",
        "labels": labels
    },

    "dataset_hashes": {
        name: sha256_file(
            DATA_DIR / f"{name}.csv"
        )
        for name in datasets
    },

    "checks": {
        "text_leakage": False,
        "family_leakage": False,
        "accent_free_leakage": False,
        "validation_unchanged": True,
        "test_unchanged": True,
        "original_train_preserved": True,
        "model_reload_verified": True
    },

    "metrics": {
        "train_v23": train_metrics,
        "validation_v22": old_val_metrics,
        "validation_v23": val_metrics
    },

    "improvement_percentage_points": {
        key: (
            val_metrics[key] - old_val_metrics[key]
        ) * 100
        for key in metric_keys
    },

    "progress_analysis": {
        "recall_v22": old_report[
            "progress_analysis"
        ]["recall"],
        "recall_v23": report[
            "progress_analysis"
        ]["recall"]
    },

    "training_time_seconds": training_time,
    "batch_latency_ms_per_sample": latency_ms,
    "model_size_bytes": model_size,
    "model_sha256": sha256_file(model_path),

    "test_evaluated": False,
    "benchmark_evaluated": False,
    "independent_evaluation_completed": False,
    "integration_ready": False
}

report_path = REPORT_DIR / "training_report.json"

with open(
    report_path,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        training_report,
        f,
        ensure_ascii=False,
        indent=4
    )


# ==================================================
# 15. FINAL SUMMARY
# ==================================================

print("\n" + "=" * 70)
print("INTENT V2.3 TRAINING COMPLETED")
print("=" * 70)

print(f"Training samples     : {len(train_df)}")
print(f"Validation samples   : {len(val_df)}")
print(f"Training time        : {training_time:.4f}s")

print(
    f"Train accuracy       : "
    f"{train_metrics['accuracy']:.2%}"
)

print(
    f"Validation accuracy  : "
    f"{val_metrics['accuracy']:.2%}"
)

print(
    f"Validation macro F1  : "
    f"{val_metrics['f1_macro']:.2%}"
)

print(
    f"Progress recall v2.2 : "
    f"{old_report['progress_analysis']['recall']:.2%}"
)

print(
    f"Progress recall v2.3 : "
    f"{report['progress_analysis']['recall']:.2%}"
)

print(f"Validation errors    : {len(errors)}")
print(f"Model size           : {model_size:,} bytes")

print("\nModel saved:", model_path)
print("Report saved:", report_path)

print("\n[PASS] TRAINING PIPELINE COMPLETED")
print("[PENDING] TEST EVALUATION")
print("[PENDING] BENCHMARK EVALUATION")
print("[PENDING] INDEPENDENT EVALUATION")