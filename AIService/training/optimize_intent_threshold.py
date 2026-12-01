import json
import time
import hashlib
import itertools

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = ROOT / "reports/intent_calibration"

OUTPUT_DIR = ROOT / "reports/intent_threshold"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PREDICTIONS_PATH = (
    REPORT_DIR / "development_predictions.csv"
)

MODEL_PATH = (
    ROOT / "models/intent_v22/model.joblib"
)

CALIBRATED_PATH = (
    ROOT / "models/intent_calibrated/model.joblib"
)

DEVELOPMENT_PATH = (
    ROOT / "data/benchmark/intent_independent"
    / "development/development.csv"
)

TARGETS = {
    "route_accuracy": 0.95,
    "single_coverage": 0.70,
    "ood_protection": 0.95,
    "multi_protection": 0.90,
    "ambiguous_protection": 0.90
}


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def safe_divide(a, b):

    return float(a / b) if b else 0.0


def main():

    print("=" * 65)
    print("SMARTLIFEPLANNER - THRESHOLD OPTIMIZATION")
    print("=" * 65)

    start = time.perf_counter()

    # ==========================================
    # 1. VERIFY INPUT DATA
    # ==========================================

    report = json.loads(
        (
            REPORT_DIR
            / "calibration_evaluation_report.json"
        ).read_text(encoding="utf-8-sig")
    )

    assert sha256_file(MODEL_PATH) == (
        report["base_model_sha256"]
    )

    assert sha256_file(CALIBRATED_PATH) == (
        report["calibrated_model_sha256"]
    )

    assert sha256_file(DEVELOPMENT_PATH) == (
        report["results"]["development"]["dataset_sha256"]
    )

    df = pd.read_csv(
        PREDICTIONS_PATH,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    source = pd.read_csv(
        DEVELOPMENT_PATH,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    assert len(df) == 220

    assert len(source) == 220

    assert df["sample_id"].is_unique

    for column in [
        "sample_id",
        "text",
        "intent",
        "sample_type"
    ]:

        assert df[column].equals(source[column])

    expected_counts = {
        "single": 160,
        "ood": 20,
        "multi": 20,
        "ambiguous": 20
    }

    assert (
        df["sample_type"].value_counts().to_dict()
        == expected_counts
    )

    print("[PASS] Dataset integrity verified")
    print("[PASS] 220 development samples")
    print("[PASS] Model hashes verified")

    # ==========================================
    # 2. PREPARE HYBRID FEATURES
    # ==========================================

    probability_columns = [
        column for column in df.columns
        if column.startswith("prob_")
    ]

    classes = [
        column[5:]
        for column in probability_columns
    ]

    assert len(classes) == 20

    probabilities = df[
        probability_columns
    ].to_numpy(dtype=float)

    assert np.isfinite(probabilities).all()

    assert (probabilities >= 0).all()

    assert (probabilities <= 1).all()

    assert np.allclose(
        probabilities.sum(axis=1),
        1.0,
        atol=1e-8
    )

    class_indices = {
        label: index
        for index, label in enumerate(classes)
    }

    base_indices = np.array([
        class_indices[label]
        for label in df["base_prediction"]
    ])

    rows = np.arange(len(df))

    # Probability of the ORIGINAL SVM prediction

    confidence = probabilities[
        rows,
        base_indices
    ]

    other_probabilities = probabilities.copy()

    other_probabilities[
        rows,
        base_indices
    ] = -np.inf

    second_probability = (
        other_probabilities.max(axis=1)
    )

    # Negative margin means calibration disagrees
    # with the original SVM prediction.

    probability_margin = (
        confidence - second_probability
    )

    raw_score = df[
        "raw_top1_score"
    ].to_numpy(dtype=float)

    raw_margin = df[
        "raw_score_margin"
    ].to_numpy(dtype=float)

    assert np.isfinite(raw_score).all()

    assert np.isfinite(raw_margin).all()

    assert (raw_margin >= 0).all()

    sample_type = df[
        "sample_type"
    ].to_numpy()

    single = sample_type == "single"

    ood = sample_type == "ood"

    multi = sample_type == "multi"

    ambiguous = sample_type == "ambiguous"

    correct = (
        df["base_prediction"].to_numpy()
        == df["intent"].to_numpy()
    )

    df["hybrid_confidence"] = confidence

    df["hybrid_probability_margin"] = (
        probability_margin
    )

    print("[PASS] Hybrid features prepared")

    print(
        "Base classifier accuracy:",
        round(correct[single].mean() * 100, 2),
        "%"
    )

    # ==========================================
    # 3. ROUTING POLICY
    # ==========================================

    def apply_policy(config):

        reject = (

            (raw_score < config["reject_raw_score"])

            &

            (
                confidence
                < config["reject_confidence"]
            )
        )

        route = (

            (~reject)

            &

            (
                confidence
                >= config["route_confidence"]
            )

            &

            (
                probability_margin
                >= config["probability_margin"]
            )

            &

            (
                raw_margin
                >= config["raw_margin"]
            )

            &

            (
                raw_score
                >= config["route_raw_score"]
            )
        )

        clarify = ~(reject | route)

        return route, clarify, reject

    # ==========================================
    # 4. EVALUATION METRICS
    # ==========================================

    def evaluate_policy(config):

        route, clarify, reject = (
            apply_policy(config)
        )

        routed_single = route & single

        correct_routes = (
            routed_single & correct
        )

        route_count = int(route.sum())

        correct_count = int(
            correct_routes.sum()
        )

        # Every routed non-single sample is
        # treated as an unsafe single route.

        metrics = {

            "routed_total": route_count,

            "correct_routes": correct_count,

            "unsafe_routes": (
                route_count - correct_count
            ),

            "route_accuracy": safe_divide(
                correct_count,
                route_count
            ),

            "single_coverage": safe_divide(
                routed_single.sum(),
                single.sum()
            ),

            "correct_single_coverage": safe_divide(
                correct_count,
                single.sum()
            ),

            "ood_protection": float(
                (~route[ood]).mean()
            ),

            "multi_protection": float(
                (~route[multi]).mean()
            ),

            "ambiguous_protection": float(
                (~route[ambiguous]).mean()
            ),

            "ood_reject_rate": float(
                reject[ood].mean()
            ),

            "single_false_reject_rate": float(
                reject[single].mean()
            ),

            "multi_false_reject_rate": float(
                reject[multi].mean()
            ),

            "ambiguous_false_reject_rate": float(
                reject[ambiguous].mean()
            ),

            "clarify_count": int(
                clarify.sum()
            ),

            "reject_count": int(
                reject.sum()
            )
        }

        checks = {

            key: metrics[key] >= target

            for key, target in TARGETS.items()
        }

        metrics["targets_passed"] = int(
            sum(checks.values())
        )

        metrics["all_targets_pass"] = (
            all(checks.values())
        )

        # Prevent a policy from passing simply
        # by rejecting valid requests.

        metrics["reject_constraints_pass"] = (

            metrics["single_false_reject_rate"]
            <= 0.05

            and

            metrics["multi_false_reject_rate"]
            <= 0.05

            and

            metrics["ambiguous_false_reject_rate"]
            <= 0.10
        )

        metrics["eligible"] = (

            metrics["all_targets_pass"]

            and

            metrics["reject_constraints_pass"]
        )

        return metrics

    # ==========================================
    # 5. GRID SEARCH
    # ==========================================

    grid = {

        "route_confidence": [
            0.30, 0.40, 0.50, 0.60,
            0.70, 0.80, 0.85, 0.90
        ],

        "probability_margin": [
            0.00, 0.05, 0.10, 0.20,
            0.30, 0.40, 0.50, 0.60
        ],

        "raw_margin": [
            0.00, 0.20, 0.40,
            0.60, 0.80, 1.00
        ],

        "route_raw_score": [
            -0.40, -0.20, 0.00,
            0.10, 0.20, 0.30
        ],

        "reject_raw_score": [
            -0.70, -0.50, -0.30, -0.10
        ],

        "reject_confidence": [
            0.20, 0.30, 0.40, 0.50
        ]
    }

    keys = list(grid.keys())

    combinations = list(
        itertools.product(
            *grid.values()
        )
    )

    print(
        "\nConfigurations:",
        len(combinations)
    )

    results = []

    for index, values in enumerate(
        combinations,
        start=1
    ):

        config = dict(
            zip(keys, values)
        )

        metrics = evaluate_policy(config)

        results.append({
            **config,
            **metrics
        })

        if index % 5000 == 0:

            print(
                f"Evaluated {index}"
                f"/{len(combinations)}"
            )

    results = pd.DataFrame(results)

    results.to_csv(

        OUTPUT_DIR / "grid_search_results.csv",

        index=False,

        encoding="utf-8-sig"
    )

    # ==========================================
    # 6. SELECT BEST CONFIGURATION
    # ==========================================

    eligible = results[
        results["eligible"]
    ]

    if not eligible.empty:

        ranked = eligible.sort_values(

            by=[
                "correct_single_coverage",
                "route_accuracy",
                "ood_reject_rate",
                "single_false_reject_rate"
            ],

            ascending=[
                False,
                False,
                False,
                True
            ]
        )

        selection_status = "targets_passed"

    else:

        # Diagnostic candidate only.
        # Do not approve integration.

        candidates = results[
            results["reject_constraints_pass"]
        ].copy()

        if candidates.empty:

            candidates = results.copy()

        ranked = candidates.sort_values(

            by=[
                "targets_passed",
                "unsafe_routes",
                "correct_single_coverage",
                "ood_reject_rate"
            ],

            ascending=[
                False,
                True,
                False,
                False
            ]
        )

        selection_status = (
            "development_targets_not_met"
        )

    best = ranked.iloc[0]

    best_config = {

        key: float(best[key])

        for key in keys
    }

    best_metrics = evaluate_policy(
        best_config
    )

    ranked.head(50).to_csv(

        OUTPUT_DIR / "top_configurations.csv",

        index=False,

        encoding="utf-8-sig"
    )

    print("\nBEST CONFIGURATION")

    print(
        json.dumps(
            best_config,
            indent=4
        )
    )

    print("\nBEST METRICS")

    print(
        json.dumps(
            best_metrics,
            indent=4
        )
    )

    # ==========================================
    # 7. EXPORT ROUTING PREDICTIONS
    # ==========================================

    route, clarify, reject = apply_policy(
        best_config
    )

    df["router_action"] = np.select(

        [route, reject],

        ["route", "reject"],

        default="clarify"
    )

    df["routed_intent"] = np.where(

        route,

        df["base_prediction"],

        ""
    )

    df["unsafe_route"] = (

        route

        &

        ~(single & correct)
    )

    df.to_csv(

        OUTPUT_DIR / "development_router_predictions.csv",

        index=False,

        encoding="utf-8-sig"
    )

    df[df["unsafe_route"]].to_csv(

        OUTPUT_DIR / "unsafe_routes.csv",

        index=False,

        encoding="utf-8-sig"
    )

    action_summary = pd.crosstab(

        df["sample_type"],

        df["router_action"]
    )

    action_summary = action_summary.reindex(

        index=[
            "single",
            "multi",
            "ambiguous",
            "ood"
        ],

        columns=[
            "route",
            "clarify",
            "reject"
        ],

        fill_value=0
    )

    print("\nROUTER ACTION SUMMARY")

    print(action_summary)

    action_summary.to_csv(

        OUTPUT_DIR / "router_action_summary.csv"
    )

    # ==========================================
    # 8. VISUALIZATION
    # ==========================================

    ax = action_summary.plot(

        kind="bar",

        stacked=True,

        figsize=(9, 6),

        color=[
            "#16a34a",
            "#eab308",
            "#dc2626"
        ],

        rot=0
    )

    ax.set_title(
        "Hybrid Intent Router - Development"
    )

    ax.set_ylabel("Number of samples")

    plt.tight_layout()

    plt.savefig(

        OUTPUT_DIR / "router_action_distribution.png",

        dpi=200
    )

    plt.close()

    # Accuracy versus Coverage

    frontier = (

        results.groupby("single_coverage")[
            "route_accuracy"
        ]

        .max()

        .reset_index()

        .sort_values("single_coverage")
    )

    frontier.to_csv(

        OUTPUT_DIR / "accuracy_coverage.csv",

        index=False
    )

    plt.figure(figsize=(9, 6))

    plt.plot(

        frontier["single_coverage"] * 100,

        frontier["route_accuracy"] * 100,

        marker="o",

        markersize=3
    )

    plt.scatter(

        best_metrics["single_coverage"] * 100,

        best_metrics["route_accuracy"] * 100,

        color="red",

        s=80,

        label="Selected configuration"
    )

    plt.axhline(
        95,
        linestyle="--",
        color="gray"
    )

    plt.axvline(
        70,
        linestyle="--",
        color="gray"
    )

    plt.xlabel("Single Intent Coverage (%)")

    plt.ylabel("Route Accuracy (%)")

    plt.title("Accuracy - Coverage Tradeoff")

    plt.legend()

    plt.grid(alpha=0.2)

    plt.tight_layout()

    plt.savefig(

        OUTPUT_DIR / "accuracy_coverage.png",

        dpi=200
    )

    plt.close()

    # ==========================================
    # 9. SAVE CONFIGURATION AND REPORT
    # ==========================================

    config_output = {

        "router_version": "hybrid-intent-v1.0-dev",

        "base_model": "intent-v2.2",

        "calibrated_model": (
            "intent-v2.2-calibrated-v1.0"
        ),

        "prediction_strategy": "base_svm",

        "confidence_strategy": (
            "calibrated_probability_of_base_prediction"
        ),

        "thresholds": best_config,

        "selection_status": selection_status,

        "development_criteria_pass": bool(
            best_metrics["eligible"]
        ),

        "integration_ready": False
    }

    (
        OUTPUT_DIR / "threshold_config.json"
    ).write_text(

        json.dumps(
            config_output,
            indent=4
        ),

        encoding="utf-8"
    )

    final_report = {

        "router_version": "hybrid-intent-v1.0-dev",

        "optimization_method": "grid_search",

        "development_samples": len(df),

        "sample_distribution": expected_counts,

        "configurations_evaluated": len(results),

        "eligible_configurations": len(eligible),

        "targets": TARGETS,

        "best_config": best_config,

        "best_metrics": best_metrics,

        "selection_status": selection_status,

        "base_model_sha256": sha256_file(
            MODEL_PATH
        ),

        "calibrated_model_sha256": sha256_file(
            CALIBRATED_PATH
        ),

        "development_sha256": sha256_file(
            DEVELOPMENT_PATH
        ),

        "predictions_sha256": sha256_file(
            PREDICTIONS_PATH
        ),

        "optimization_time_seconds": (
            time.perf_counter() - start
        ),

        "threshold_optimized": True,

        "base_model_retrained": False,

        "test_used_for_threshold_optimization": False,

        "final_dataset_used": False,

        "multi_intent_execution_implemented": False,

        "independent_final_test": False,

        "integration_ready": False
    }

    (
        OUTPUT_DIR / "threshold_optimization_report.json"
    ).write_text(

        json.dumps(
            final_report,
            indent=4
        ),

        encoding="utf-8"
    )

    print("\n" + "=" * 65)

    print("THRESHOLD OPTIMIZATION COMPLETED")

    print("=" * 65)

    print(
        "Configurations:",
        len(results)
    )

    print(
        "Eligible configurations:",
        len(eligible)
    )

    print(
        "Selection status:",
        selection_status
    )

    print(
        "Output directory:",
        OUTPUT_DIR
    )

    if best_metrics["eligible"]:

        print("[PASS] Development criteria met")

    else:

        print("[WARNING] Development criteria not met")

    print("[PENDING] Multi-intent router")

    print("[PENDING] Independent final evaluation")


if __name__ == "__main__":

    main()