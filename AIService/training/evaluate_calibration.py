import json
import hashlib
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path

from scipy.special import softmax

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    log_loss
)


ROOT = Path(__file__).resolve().parents[1]

BASE_MODEL = ROOT / "models/intent_v22/model.joblib"

CALIBRATED_MODEL = (
    ROOT / "models/intent_calibrated/model.joblib"
)

REPORT_DIR = ROOT / "reports/intent_calibration"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

DATASETS = {
    "test": (
        ROOT / "data/processed/intent_v22/test.csv"
    ),
    "development": (
        ROOT / "data/benchmark/intent_independent"
        / "development/development.csv"
    )
}

N_BINS = 10


# ================================================
# 1. FILE HASH
# ================================================

def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


# ================================================
# 2. CALIBRATION METRICS
# ================================================

def calibration_metrics(y_true, probabilities, classes):

    indices = probabilities.argmax(axis=1)

    predictions = classes[indices]

    confidence = probabilities.max(axis=1)

    correct = (
        predictions == y_true
    ).astype(float)

    bins = np.linspace(0, 1, N_BINS + 1)

    bin_ids = np.digitize(
        confidence,
        bins[1:-1]
    )

    ece = 0.0

    mce = 0.0

    reliability = []

    for index in range(N_BINS):

        mask = bin_ids == index

        count = int(mask.sum())

        if count == 0:
            continue

        bin_accuracy = float(
            correct[mask].mean()
        )

        bin_confidence = float(
            confidence[mask].mean()
        )

        gap = abs(
            bin_accuracy - bin_confidence
        )

        ece += (
            count / len(y_true)
        ) * gap

        mce = max(mce, gap)

        reliability.append({

            "bin": index,

            "lower": float(bins[index]),

            "upper": float(bins[index + 1]),

            "samples": count,

            "accuracy": bin_accuracy,

            "confidence": bin_confidence,

            "gap": gap
        })

    # Multiclass Brier Score

    one_hot = (
        y_true[:, None] == classes[None, :]
    ).astype(float)

    brier = np.mean(
        np.sum(
            (probabilities - one_hot) ** 2,
            axis=1
        )
    )

    metrics = {

        "samples": len(y_true),

        "correct": int(correct.sum()),

        "accuracy": float(
            accuracy_score(y_true, predictions)
        ),

        "precision_macro": float(
            precision_score(
                y_true,
                predictions,
                labels=classes,
                average="macro",
                zero_division=0
            )
        ),

        "recall_macro": float(
            recall_score(
                y_true,
                predictions,
                labels=classes,
                average="macro",
                zero_division=0
            )
        ),

        "f1_macro": float(
            f1_score(
                y_true,
                predictions,
                labels=classes,
                average="macro",
                zero_division=0
            )
        ),

        "log_loss": float(
            log_loss(
                y_true,
                probabilities,
                labels=classes
            )
        ),

        "brier_score": float(brier),

        "ece": float(ece),

        "mce": float(mce),

        "mean_confidence": float(
            confidence.mean()
        )
    }

    return metrics, reliability


# ================================================
# 3. RELIABILITY DIAGRAM
# ================================================

def plot_reliability(name, baseline, calibrated):

    fig, ax = plt.subplots(
        figsize=(8, 7)
    )

    ax.plot(
        [0, 1],
        [0, 1],
        linestyle="--",
        color="gray",
        label="Perfect calibration"
    )

    for label, values in [

        ("Uncalibrated softmax", baseline),

        ("Sigmoid calibrated", calibrated)
    ]:

        ax.plot(

            [
                item["confidence"]
                for item in values
            ],

            [
                item["accuracy"]
                for item in values
            ],

            marker="o",

            linewidth=2,

            label=label
        )

    ax.set_xlim(0, 1)

    ax.set_ylim(0, 1.05)

    ax.set_xlabel("Mean predicted confidence")

    ax.set_ylabel("Actual accuracy")

    ax.set_title(
        f"Reliability Diagram - {name}"
    )

    ax.legend()

    ax.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        REPORT_DIR / f"{name}_reliability.png",
        dpi=200
    )

    plt.close(fig)


# ================================================
# 4. EVALUATE DATASET
# ================================================

def evaluate_dataset(
    name,
    path,
    base_model,
    calibrated_model
):

    print("\n" + "=" * 65)

    print(f"EVALUATING: {name.upper()}")

    print("=" * 65)

    df = pd.read_csv(
        path,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    if name == "development":

        assert len(df) == 220

    else:

        assert len(df) == 900

    classes = np.asarray(
        base_model.classes_
    )

    texts = df["text"].tolist()

    # Original SVM decision scores

    scores = np.asarray(
        base_model.decision_function(texts)
    )

    # Softmax is only an uncalibrated baseline

    baseline_prob = softmax(
        scores,
        axis=1
    )

    # Calibrated probabilities

    start = time.perf_counter()

    calibrated_prob = (
        calibrated_model.predict_proba(texts)
    )

    elapsed = time.perf_counter() - start

    assert calibrated_prob.shape == (
        len(df),
        len(classes)
    )

    assert np.isfinite(calibrated_prob).all()

    assert (calibrated_prob >= 0).all()

    assert (calibrated_prob <= 1).all()

    assert np.allclose(
        calibrated_prob.sum(axis=1),
        1.0
    )

    # ============================================
    # EXPORT ALL PREDICTIONS
    # ============================================

    result = df.copy()

    ranking = np.argsort(
        calibrated_prob,
        axis=1
    )[:, ::-1]

    result["base_prediction"] = (
        base_model.predict(texts)
    )

    result["calibrated_prediction"] = (
        classes[ranking[:, 0]]
    )

    result["top2_intent"] = (
        classes[ranking[:, 1]]
    )

    result["confidence"] = (
        calibrated_prob.max(axis=1)
    )

    result["second_probability"] = (
        np.take_along_axis(
            calibrated_prob,
            ranking[:, 1:2],
            axis=1
        ).ravel()
    )

    result["probability_margin"] = (

        result["confidence"]

        - result["second_probability"]
    )

    result["raw_top1_score"] = scores.max(
        axis=1
    )

    sorted_scores = np.sort(
        scores,
        axis=1
    )

    result["raw_score_margin"] = (

        sorted_scores[:, -1]

        - sorted_scores[:, -2]
    )

    for index, label in enumerate(classes):

        result[f"prob_{label}"] = (
            calibrated_prob[:, index]
        )

    result.to_csv(

        REPORT_DIR / f"{name}_predictions.csv",

        index=False,

        encoding="utf-8-sig"
    )

    # ============================================
    # SINGLE INTENT METRICS
    # ============================================

    if name == "development":

        mask = (
            df["sample_type"] == "single"
        ).to_numpy()

        assert mask.sum() == 160

    else:

        mask = np.ones(
            len(df),
            dtype=bool
        )

    y_true = df.loc[
        mask,
        "intent"
    ].to_numpy()

    assert set(y_true) == set(classes)

    baseline_metrics, baseline_bins = (
        calibration_metrics(
            y_true,
            baseline_prob[mask],
            classes
        )
    )

    calibrated_metrics, calibrated_bins = (
        calibration_metrics(
            y_true,
            calibrated_prob[mask],
            classes
        )
    )

    calibrated_metrics[
        "latency_ms_per_sample"
    ] = elapsed / len(df) * 1000

    pd.DataFrame(baseline_bins).to_csv(

        REPORT_DIR / f"{name}_baseline_bins.csv",

        index=False
    )

    pd.DataFrame(calibrated_bins).to_csv(

        REPORT_DIR / f"{name}_calibrated_bins.csv",

        index=False
    )

    plot_reliability(

        name,

        baseline_bins,

        calibrated_bins
    )

    # ============================================
    # COMPARE METRICS
    # ============================================

    comparison = pd.DataFrame({

        "baseline": baseline_metrics,

        "calibrated": calibrated_metrics
    })

    print(comparison.round(6))

    comparison.to_csv(
        REPORT_DIR / f"{name}_metrics.csv"
    )

    # ============================================
    # CONFIDENCE BY SAMPLE TYPE
    # ============================================

    type_summary = {}

    if name == "development":

        for sample_type, group in result.groupby(
            "sample_type"
        ):

            type_summary[sample_type] = {

                "samples": len(group),

                "mean_confidence": float(
                    group["confidence"].mean()
                ),

                "mean_probability_margin": float(
                    group["probability_margin"].mean()
                ),

                "mean_raw_top1_score": float(
                    group["raw_top1_score"].mean()
                ),

                "mean_raw_score_margin": float(
                    group["raw_score_margin"].mean()
                )
            }

        print("\nCONFIDENCE BY SAMPLE TYPE")

        print(
            pd.DataFrame(type_summary).T.round(6)
        )

    return {

        "dataset_sha256": sha256_file(path),

        "total_samples": len(df),

        "evaluated_single_samples": int(mask.sum()),

        "baseline": baseline_metrics,

        "calibrated": calibrated_metrics,

        "confidence_by_sample_type": type_summary
    }


# ================================================
# 5. COMPARISON CHART
# ================================================

def plot_metric_comparison(results):

    metrics = [
        "log_loss",
        "brier_score",
        "ece"
    ]

    for dataset, values in results.items():

        comparison = pd.DataFrame({

            "Baseline": {
                metric: values["baseline"][metric]
                for metric in metrics
            },

            "Calibrated": {
                metric: values["calibrated"][metric]
                for metric in metrics
            }
        })

        ax = comparison.plot(

            kind="bar",

            figsize=(9, 6),

            rot=0
        )

        ax.set_title(
            f"Calibration Metrics - {dataset}"
        )

        ax.set_ylabel(
            "Error (lower is better)"
        )

        for container in ax.containers:

            ax.bar_label(
                container,
                fmt="%.4f",
                padding=3
            )

        plt.tight_layout()

        plt.savefig(

            REPORT_DIR / f"{dataset}_comparison.png",

            dpi=200
        )

        plt.close()


# ================================================
# 6. MAIN
# ================================================

def main():

    print("=" * 65)

    print("SMARTLIFEPLANNER - CALIBRATION EVALUATION")

    print("=" * 65)

    training_report = json.loads(

        (
            REPORT_DIR
            / "calibration_training_report.json"
        ).read_text(encoding="utf-8-sig")
    )

    assert sha256_file(BASE_MODEL) == (
        training_report["base_model_sha256"]
    )

    assert sha256_file(CALIBRATED_MODEL) == (
        training_report["calibrated_model_sha256"]
    )

    development_report = json.loads(

        (
            ROOT / "reports/intent_independent"
            / "development_validation_report.json"
        ).read_text(encoding="utf-8-sig")
    )

    assert sha256_file(DATASETS["development"]) == (
        development_report["development_sha256"]
    )

    assert development_report[
        "technical_validation_passed"
    ]

    assert sha256_file(DATASETS["test"]) == (
        "d2fa1225ddcd5070072f53c84705c7556853d27dc42da43f3c3bc7fe59237807"
    )

    base_model = joblib.load(BASE_MODEL)

    calibrated_model = joblib.load(
        CALIBRATED_MODEL
    )

    assert np.array_equal(

        base_model.classes_,

        calibrated_model.classes_
    )

    print("[PASS] Model integrity verified")

    print("[PASS] Evaluation dataset hashes verified")

    results = {}

    for name, path in DATASETS.items():

        results[name] = evaluate_dataset(

            name,

            path,

            base_model,

            calibrated_model
        )

    plot_metric_comparison(results)

    report = {

        "model_version": (
            "intent-v2.2-calibrated-v1.0"
        ),

        "calibration_method": "sigmoid",

        "baseline_method": (
            "softmax_of_raw_svm_scores"
        ),

        "base_model_sha256": (
            sha256_file(BASE_MODEL)
        ),

        "calibrated_model_sha256": (
            sha256_file(CALIBRATED_MODEL)
        ),

        "ece_bins": N_BINS,

        "brier_definition": (
            "mean_sum_squared_error_across_classes"
        ),

        "calibration_quality_evaluated": True,

        "calibration_fit_dataset_evaluated": False,

        "final_dataset_used": False,

        "human_review_completed": False,

        "threshold_optimized": False,

        "ood_detection_evaluated": False,

        "independent_final_test": False,

        "integration_ready": False,

        "results": results
    }

    report_path = (

        REPORT_DIR
        / "calibration_evaluation_report.json"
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

    print("CALIBRATION EVALUATION COMPLETED")

    print("=" * 65)

    print("Report:", report_path)

    print("[PENDING] Threshold optimization")

    print("[PENDING] Unknown detection")

    print("[PENDING] Multi-intent router")

    print("[PENDING] Independent final evaluation")


if __name__ == "__main__":

    main()