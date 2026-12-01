import csv
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

BASE_DIR = (
    ROOT / "data/benchmark/intent_independent"
)

REPORT_DIR = (
    ROOT / "reports/intent_independent"
)

INTENTS = [
    "activity_tracking",
    "bmi_query",
    "bmr_query",
    "calorie_consumed",
    "calorie_remaining",
    "calorie_target",
    "daily_planning",
    "food_logging",
    "general_question",
    "meal_recommendation",
    "progress_analysis",
    "sleep_bedtime",
    "sleep_duration",
    "sleep_score",
    "sleep_waketime",
    "tdee_query",
    "water_consumed",
    "water_remaining",
    "weight_prediction",
    "weight_query"
]

COLUMNS = [
    "sample_id",
    "text",
    "sample_type",
    "intent",
    "secondary_intent",
    "language_style",
    "expected_action",
    "author",
    "reviewer",
    "review_status"
]

CONFIG = {
    "development": {
        "single_per_intent": 8,
        "ood": 20,
        "multi": 20,
        "ambiguous": 20
    },

    "final": {
        "single_per_intent": 20,
        "ood": 50,
        "multi": 50,
        "ambiguous": 50
    }
}


def create_row(
    sample_id,
    sample_type,
    intent="",
    language_style="",
    expected_action=""
):

    return {
        "sample_id": sample_id,
        "text": "",
        "sample_type": sample_type,
        "intent": intent,
        "secondary_intent": "",
        "language_style": language_style,
        "expected_action": expected_action,
        "author": "",
        "reviewer": "",
        "review_status": "pending"
    }


def get_language_styles(split):

    if split == "final":

        return (
            ["natural"] * 8
            + ["accent_free"] * 4
            + ["typo"] * 3
            + ["abbreviation"] * 2
            + ["complex"] * 3
        )

    return (
        ["natural"] * 3
        + ["accent_free"] * 2
        + ["typo"]
        + ["abbreviation"]
        + ["complex"]
    )


def build_dataset(split, config):

    rows = []

    prefix = (
        "DEV" if split == "development"
        else "FINAL"
    )

    styles = get_language_styles(split)

    assert len(styles) == config["single_per_intent"]

    # Single-intent samples

    for intent in INTENTS:

        for index, style in enumerate(styles, 1):

            rows.append(
                create_row(
                    sample_id=(
                        f"{prefix}_{intent}_{index:03d}"
                    ),
                    sample_type="single",
                    intent=intent,
                    language_style=style,
                    expected_action="route"
                )
            )

    # Out-of-domain samples

    for index in range(1, config["ood"] + 1):

        rows.append(
            create_row(
                sample_id=f"{prefix}_OOD_{index:03d}",
                sample_type="ood",
                intent="unknown",
                expected_action="reject_ood"
            )
        )

    # Multi-intent samples

    for index in range(1, config["multi"] + 1):

        rows.append(
            create_row(
                sample_id=f"{prefix}_MULTI_{index:03d}",
                sample_type="multi",
                expected_action="clarify"
            )
        )

    # Ambiguous samples

    for index in range(1, config["ambiguous"] + 1):

        rows.append(
            create_row(
                sample_id=f"{prefix}_AMB_{index:03d}",
                sample_type="ambiguous",
                intent="unknown",
                expected_action="clarify"
            )
        )

    return rows


def save_csv(path, rows):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if path.exists():

        print(f"[SKIP] Existing file: {path.name}")
        return

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"[PASS] Created: {path.name}")


def main():

    print("=" * 65)
    print("SMARTLIFEPLANNER - INDEPENDENT BENCHMARK")
    print("=" * 65)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    summary = {}

    all_ids = set()

    for split, config in CONFIG.items():

        rows = build_dataset(split, config)

        ids = {row["sample_id"] for row in rows}

        assert len(ids) == len(rows)
        assert not (all_ids & ids)

        all_ids.update(ids)

        expected_total = (
            len(INTENTS) * config["single_per_intent"]
            + config["ood"]
            + config["multi"]
            + config["ambiguous"]
        )

        assert len(rows) == expected_total

        distribution = Counter(
            row["sample_type"] for row in rows
        )

        language_distribution = Counter(
            row["language_style"]
            for row in rows
            if row["sample_type"] == "single"
        )

        output_path = (
            BASE_DIR
            / split
            / f"{split}_template.csv"
        )

        save_csv(output_path, rows)

        summary[split] = {
            "planned_samples": len(rows),
            "distribution": dict(distribution),
            "language_distribution": dict(
                language_distribution
            ),
            "template": str(output_path),
            "template_only": True
        }

        print(f"\n{split.upper()}")
        print("-" * 50)

        for name, count in distribution.items():
            print(f"{name:20}: {count}")

        print(f"{'Total':20}: {len(rows)}")

    report = {
        "benchmark_version": "1.0",
        "planned_total": len(all_ids),
        "intent_classes": len(INTENTS),
        "splits": summary,
        "dataset_ready": False,
        "human_review_required": True,
        "final_evaluation_ready": False
    }

    report_path = (
        REPORT_DIR / "benchmark_plan.json"
    )

    with report_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\n" + "=" * 65)
    print(f"Total planned samples: {len(all_ids)}")
    print(f"Intent classes: {len(INTENTS)}")
    print("[PASS] No duplicate sample IDs")
    print("[PASS] Split allocation completed")
    print("[PASS] Benchmark templates prepared")
    print("[PENDING] Question collection")
    print("[PENDING] Human review")
    print("[PENDING] Data leakage validation")
    print("[PENDING] Independent evaluation")
    print("=" * 65)


if __name__ == "__main__":
    main()