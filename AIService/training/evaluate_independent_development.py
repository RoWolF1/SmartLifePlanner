import json
import hashlib
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay
)


ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT / "data/benchmark/intent_independent"
    / "development/development.csv"
)

REPORT_DIR = ROOT / "reports/intent_independent"

VALIDATION_PATH = (
    REPORT_DIR / "development_validation_report.json"
)

REPORT_DIR.mkdir(parents=True, exist_ok=True)

MODELS = {
    "v2.2": ROOT / "models/intent_v22/model.joblib",
    "v2.3": ROOT / "models/intent_v23/model.joblib"
}


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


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
        )
    }


def evaluate_model(version, model_path, df):

    print("\n" + "=" * 65)
    print(f"EVALUATING INTENT {version}")
    print("=" * 65)

    model = joblib.load(model_path)

    texts = df["text"].tolist()

    classes = np.asarray(model.classes_)

    start = time.perf_counter()

    predictions = model.predict(texts)

    elapsed = time.perf_counter() - start

    scores = np.asarray(
        model.decision_function(texts)
    )

    if scores.shape != (len(df), len(classes)):

        raise ValueError("Unexpected decision score shape")

    if not np.isfinite(scores).all():

        raise ValueError("Invalid decision scores")

    ranked = np.argsort(scores, axis=1)[:, ::-1]

    result = df.copy()

    result["predicted_intent"] = predictions

    result["top1_intent"] = classes[ranked[:, 0]]

    result["top2_intent"] = classes[ranked[:, 1]]

    result["top1_score"] = np.take_along_axis(
        scores,
        ranked[:, :1],
        axis=1
    ).ravel()

    result["top2_score"] = np.take_along_axis(
        scores,
        ranked[:, 1:2],
        axis=1
    ).ravel()

    result["score_margin"] = (
        result["top1_score"]
        - result["top2_score"]
    )

    for index, label in enumerate(classes):

        result[f"score_{label}"] = scores[:, index]

    # ==============================================
    # SINGLE INTENT
    # ==============================================

    single = result[
        result["sample_type"] == "single"
    ].copy()

    single["correct"] = (
        single["intent"]
        == single["predicted_intent"]
    )

    metrics = calculate_metrics(
        single["intent"],
        single["predicted_intent"]
    )

    metrics["total_samples"] = len(single)

    metrics["correct"] = int(
        single["correct"].sum()
    )

    metrics["incorrect"] = int(
        (~single["correct"]).sum()
    )

    metrics["latency_ms_per_sample"] = (
        elapsed / len(df) * 1000
    )

    # ==============================================
    # LANGUAGE STYLE EVALUATION
    # ==============================================

    language_results = {}

    for style, group in single.groupby(
        "language_style"
    ):

        language_results[style] = {

            "samples": len(group),

            "correct": int(
                group["correct"].sum()
            ),

            "accuracy": float(
                group["correct"].mean()
            )
        }

    # ==============================================
    # PER-INTENT EVALUATION
    # ==============================================

    intent_results = {}

    for intent, group in single.groupby("intent"):

        intent_results[intent] = {

            "samples": len(group),

            "correct": int(
                group["correct"].sum()
            ),

            "recall": float(
                group["correct"].mean()
            )
        }

    # ==============================================
    # MULTI-INTENT EVALUATION
    # ==============================================

    multi = result[
        result["sample_type"] == "multi"
    ].copy()

    multi["both_intents_in_top2"] = multi.apply(

        lambda row: {
            row["intent"],
            row["secondary_intent"]
        } == {
            row["top1_intent"],
            row["top2_intent"]
        },

        axis=1
    )

    multi["at_least_one_intent_in_top2"] = multi.apply(

        lambda row: bool(
            {
                row["intent"],
                row["secondary_intent"]
            }
            & {
                row["top1_intent"],
                row["top2_intent"]
            }
        ),

        axis=1
    )

    multi_metrics = {

        "samples": len(multi),

        "both_intents_top2": int(
            multi["both_intents_in_top2"].sum()
        ),

        "both_intents_top2_rate": float(
            multi["both_intents_in_top2"].mean()
        ),

        "at_least_one_top2_rate": float(
            multi[
                "at_least_one_intent_in_top2"
            ].mean()
        )
    }

    # ==============================================
    # DECISION SCORE ANALYSIS
    # ==============================================

    score_summary = {}

    for sample_type, group in result.groupby(
        "sample_type"
    ):

        score_summary[sample_type] = {

            "samples": len(group),

            "mean_top1_score": float(
                group["top1_score"].mean()
            ),

            "mean_margin": float(
                group["score_margin"].mean()
            ),

            "median_margin": float(
                group["score_margin"].median()
            )
        }

    # ==============================================
    # EXPORT CSV
    # ==============================================

    prefix = version.replace(".", "")

    result.to_csv(
        REPORT_DIR / f"{prefix}_dev_predictions.csv",
        index=False,
        encoding="utf-8-sig"
    )

    single[
        ~single["correct"]
    ].to_csv(
        REPORT_DIR / f"{prefix}_dev_errors.csv",
        index=False,
        encoding="utf-8-sig"
    )

    multi.to_csv(
        REPORT_DIR / f"{prefix}_dev_multi.csv",
        index=False,
        encoding="utf-8-sig"
    )

    report = classification_report(
        single["intent"],
        single["predicted_intent"],
        labels=classes.tolist(),
        output_dict=True,
        zero_division=0
    )

    pd.DataFrame(report).T.to_csv(
        REPORT_DIR / f"{prefix}_dev_classification.csv",
        encoding="utf-8-sig"
    )

    # ==============================================
    # CONFUSION MATRIX
    # ==============================================

    cm = confusion_matrix(
        single["intent"],
        single["predicted_intent"],
        labels=classes
    )

    fig, ax = plt.subplots(figsize=(15, 12))

    display = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=classes
    )

    display.plot(
        ax=ax,
        xticks_rotation=90,
        cmap="Blues",
        colorbar=False
    )

    ax.set_title(
        f"Development Confusion Matrix - {version}"
    )

    fig.tight_layout()

    fig.savefig(
        REPORT_DIR / f"{prefix}_dev_confusion_matrix.png",
        dpi=200
    )

    plt.close(fig)

    # ==============================================
    # TERMINAL SUMMARY
    # ==============================================

    print(f"Single samples: {len(single)}")

    print(
        f"Correct: {metrics['correct']}/{len(single)}"
    )

    print(
        f"Accuracy: {metrics['accuracy']:.2%}"
    )

    print(
        f"Precision: {metrics['precision_macro']:.2%}"
    )

    print(
        f"Recall: {metrics['recall_macro']:.2%}"
    )

    print(
        f"Macro F1: {metrics['f1_macro']:.2%}"
    )

    print("\nLANGUAGE STYLE")

    for style, values in language_results.items():

        print(
            f"{style:15} "
            f"{values['correct']:3}/"
            f"{values['samples']:3} "
            f"{values['accuracy']:.2%}"
        )

    print("\nPER-INTENT RECALL")

    for intent, values in intent_results.items():

        print(
            f"{intent:25} "
            f"{values['correct']}/"
            f"{values['samples']} "
            f"{values['recall']:.2%}"
        )

    print("\nMULTI-INTENT")

    print(
        "Both intents in Top-2: "
        f"{multi_metrics['both_intents_top2_rate']:.2%}"
    )

    return {

        "model_sha256": sha256_file(model_path),

        "single_intent": metrics,

        "language_style": language_results,

        "per_intent": intent_results,

        "multi_intent": multi_metrics,

        "decision_score_summary": score_summary
    }


def main():

    validation = json.loads(
        VALIDATION_PATH.read_text(encoding="utf-8-sig")
    )

    if not validation[
        "development_ready_for_provisional_evaluation"
    ]:

        raise RuntimeError(
            "Development validation has not passed"
        )

    if sha256_file(DATA_PATH) != validation[
        "development_sha256"
    ]:

        raise RuntimeError(
            "Dataset changed. Run validation again."
        )

    df = pd.read_csv(
        DATA_PATH,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    expected = {
        "single": 160,
        "ood": 20,
        "multi": 20,
        "ambiguous": 20
    }

    if df["sample_type"].value_counts().to_dict() != expected:

        raise ValueError("Invalid dataset distribution")

    results = {}

    for version, path in MODELS.items():

        results[version] = evaluate_model(
            version,
            path,
            df
        )

    # ==============================================
    # MODEL COMPARISON CHART
    # ==============================================

    metric_names = [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro"
    ]

    comparison = pd.DataFrame({

        version: {
            metric: results[version][
                "single_intent"
            ][metric] * 100

            for metric in metric_names
        }

        for version in MODELS
    })

    ax = comparison.plot(
        kind="bar",
        figsize=(10, 6),
        rot=0
    )

    ax.set_ylim(0, 110)

    ax.set_ylabel("Percentage (%)")

    ax.set_title("Development Model Comparison")

    for container in ax.containers:

        ax.bar_label(
            container,
            fmt="%.1f%%",
            padding=3
        )

    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "development_model_comparison.png",
        dpi=200
    )

    plt.close()

    # ==============================================
    # FINAL REPORT
    # ==============================================

    report = {

        "dataset": "development-v1.0",

        "dataset_sha256": sha256_file(DATA_PATH),

        "total_samples": len(df),

        "evaluation_type": "provisional_development",

        "human_review_completed": False,

        "semantic_leakage_reviewed": False,

        "calibrated": False,

        "ood_detection_evaluated": False,

        "router_evaluated": False,

        "independent_final_test": False,

        "integration_ready": False,

        "results": results
    }

    report_path = (
        REPORT_DIR / "development_evaluation_report.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)

    print("DEVELOPMENT EVALUATION COMPLETED")

    print("=" * 65)

    print(comparison.round(2))

    print("\nReport:", report_path)

    print(
        "[PENDING] Probability calibration"
    )

    print(
        "[PENDING] Unknown and multi-intent routing"
    )

    print(
        "[PENDING] Independent final evaluation"
    )


if __name__ == "__main__":

    main()