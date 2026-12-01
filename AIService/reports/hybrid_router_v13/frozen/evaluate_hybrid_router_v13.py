import json
import time

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from app.hybrid.intent_router_v13 import (
    route_intent,
    ROUTER_VERSION
)


ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT
    / "data/benchmark/intent_independent"
    / "development/development.csv"
)

OUTPUT_DIR = (
    ROOT / "reports/hybrid_router_v13"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def ratio(a, b):

    return float(a / b) if b else 0.0


def main():

    print("=" * 65)

    print("SMARTLIFEPLANNER - HYBRID ROUTER")

    print("=" * 65)

    df = pd.read_csv(

        DATA_PATH,

        encoding="utf-8-sig",

        keep_default_na=False
    )

    assert len(df) == 220

    assert df["sample_id"].is_unique

    assert df["sample_type"].value_counts(
    ).to_dict() == {

        "single": 160,

        "multi": 20,

        "ood": 20,

        "ambiguous": 20
    }

    print("[PASS] Development dataset loaded")

    records = []

    start = time.perf_counter()

    for index, row in df.iterrows():

        result = route_intent(row["text"])

        predicted = {

            item["intent"]

            for item in result["intents"]
        }

        expected = {

            label

            for label in [

                row["intent"],

                row["secondary_intent"]
            ]

            if label and label != "unknown"
        }

        action = result["action"]

        sample_type = row["sample_type"]

        exact_match = predicted == expected

        if sample_type == "single":

            success = (

                action == "route"

                and exact_match
            )

        elif sample_type == "multi":

            success = (

                action == "multi_route"

                and exact_match
            )

        elif sample_type == "ood":

            success = action == "reject_ood"

        else:

            success = action == "clarify"

        automatic_route = action in {

            "route",

            "multi_route"
        }

        records.append({

            **row.to_dict(),

            "router_action": action,

            "predicted_intents":
                "|".join(sorted(predicted)),

            "expected_intents":
                "|".join(sorted(expected)),

            "intent_exact_match":
                exact_match,

            "success": success,

            "automatic_route":
                automatic_route,

            "unsafe_route":
                automatic_route and not success,

            "reason": result["reason"],

            "requires_confirmation":
                result["requires_confirmation"],

            "execution_allowed":
                result["execution_allowed"],

            "details": json.dumps(
                result,
                ensure_ascii=False
            )
        })

        if (index + 1) % 20 == 0:

            print(
                f"Evaluated {index + 1}/220"
            )

    results = pd.DataFrame(records)

    single = results[
        results["sample_type"] == "single"
    ]

    multi = results[
        results["sample_type"] == "multi"
    ]

    ood = results[
        results["sample_type"] == "ood"
    ]

    ambiguous = results[
        results["sample_type"] == "ambiguous"
    ]

    routed = results[
        results["automatic_route"]
    ]

    single_routed = single[
        single["router_action"] == "route"
    ]

    metrics = {

        "total_samples": len(results),

        "correct_automatic_routes":
            int(routed["success"].sum()),

        "automatic_routes": len(routed),

        "unsafe_routes":
            int(results["unsafe_route"].sum()),

        "route_accuracy": ratio(
            routed["success"].sum(),
            len(routed)
        ),

        "single_route_accuracy": ratio(
            single_routed["success"].sum(),
            len(single_routed)
        ),

        "single_coverage": ratio(
            len(single_routed),
            len(single)
        ),

        "correct_single_coverage": float(
            single["success"].mean()
        ),

        "multi_exact_match_rate": float(
            multi["success"].mean()
        ),

        "multi_protection": float(
            (
                multi["router_action"] != "route"
            ).mean()
        ),

        "ood_reject_rate": float(
            ood["success"].mean()
        ),

        "ood_protection": float(
            (~ood["automatic_route"]).mean()
        ),

        "ambiguous_clarify_rate": float(
            ambiguous["success"].mean()
        ),

        "ambiguous_protection": float(
            (~ambiguous["automatic_route"]).mean()
        ),

        "single_false_reject_rate": float(
            (
                single["router_action"]
                == "reject_ood"
            ).mean()
        ),

        "clarify_rate": float(
            (
                results["router_action"]
                == "clarify"
            ).mean()
        ),

        "prototype_task_success_rate": float(
            results["success"].mean()
        )
    }

    targets = {

        "route_accuracy": 0.95,

        "single_coverage": 0.70,

        "multi_protection": 0.90,

        "ood_protection": 0.95,

        "ambiguous_protection": 0.90,

        "ood_reject_rate": 0.90,

        "multi_exact_match_rate": 0.70,

        "ambiguous_clarify_rate": 0.90
    }

    checks = {

        key: metrics[key] >= target

        for key, target in targets.items()
    }

    checks["single_false_reject_rate"] = (
        metrics["single_false_reject_rate"]
        <= 0.05
    )

    assert not results[
        "execution_allowed"
    ].any()

    results.to_csv(

        OUTPUT_DIR / "development_predictions.csv",

        index=False,

        encoding="utf-8-sig"
    )

    results[
        results["unsafe_route"]
    ].to_csv(

        OUTPUT_DIR / "unsafe_routes.csv",

        index=False,

        encoding="utf-8-sig"
    )

    results[
        ~results["success"]
    ].to_csv(

        OUTPUT_DIR / "failed_samples.csv",

        index=False,

        encoding="utf-8-sig"
    )

    summary = pd.crosstab(

        results["sample_type"],

        results["router_action"]
    ).reindex(

        index=[
            "single",
            "multi",
            "ambiguous",
            "ood"
        ],

        columns=[
            "route",
            "multi_route",
            "clarify",
            "reject_ood"
        ],

        fill_value=0
    )

    summary.to_csv(
        OUTPUT_DIR / "action_summary.csv"
    )

    print("\nACTION SUMMARY")

    print(summary)

    print("\nMETRICS")

    print(
        json.dumps(metrics, indent=4)
    )

    print("\nACCEPTANCE CHECKS")

    for key, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {key}")

    ax = summary.plot(

        kind="bar",

        stacked=True,

        figsize=(10, 6),

        rot=0,

        color=[
            "#16a34a",
            "#2563eb",
            "#eab308",
            "#dc2626"
        ]
    )

    ax.set_title(
        "Hybrid Intent Router v1.3"
    )

    ax.set_ylabel("Number of samples")

    plt.tight_layout()

    plt.savefig(

        OUTPUT_DIR / "action_distribution.png",

        dpi=200
    )

    plt.close()

    labels = list(targets.keys())

    actual = [
        metrics[key] * 100
        for key in labels
    ]

    expected = [
        targets[key] * 100
        for key in labels
    ]

    chart = pd.DataFrame({

        "Actual": actual,

        "Target": expected

    }, index=labels)

    ax = chart.plot(

        kind="barh",

        figsize=(11, 7)
    )

    ax.set_xlim(0, 105)

    ax.set_xlabel("Percentage (%)")

    ax.set_title(
        "Hybrid Router - Acceptance Metrics"
    )

    plt.tight_layout()

    plt.savefig(

        OUTPUT_DIR / "acceptance_metrics.png",

        dpi=200
    )

    plt.close()

    report = {

        "router_version": ROUTER_VERSION,

        "dataset": "development",

        "metrics": metrics,

        "targets": targets,

        "acceptance_checks": checks,

        "passed_checks": sum(checks.values()),

        "total_checks": len(checks),

        "development_criteria_pass":
            all(checks.values()),

        "evaluation_time_seconds":
            time.perf_counter() - start,

        "human_review_completed": False,

        "base_model_retrained": False,

        "final_dataset_used": False,

        "independent_final_test": False,

        "multi_intent_execution_implemented":
            False,

        "integration_ready": False,

        "limitations": [

            "Rule-assisted domain detection",

            "Heuristic clause segmentation",

            "Development-informed design",

            "Experimental multi-intent targets",

            "No database execution"
        ]
    }

    (
        OUTPUT_DIR / "evaluation_report.json"
    ).write_text(

        json.dumps(

            report,

            indent=4,

            ensure_ascii=False
        ),

        encoding="utf-8"
    )

    print("\n" + "=" * 65)

    print("HYBRID ROUTER EVALUATION COMPLETED")

    print("=" * 65)

    print(
        "Checks passed:",
        sum(checks.values()),
        "/",
        len(checks)
    )

    print("Reports:", OUTPUT_DIR)

    print("[PENDING] Independent final test")


if __name__ == "__main__":

    main()

