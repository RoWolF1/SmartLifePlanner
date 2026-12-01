import csv
import json
import hashlib

from pathlib import Path
from collections import Counter

from training.prepare_independent_benchmark import (
    INTENTS,
    COLUMNS
)

from training.generate_independent_dev import (
    canonical,
    check_leakage
)

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents
)


ROOT = Path(__file__).resolve().parents[1]

BASE = ROOT / "data/benchmark/intent_independent"

DEV_PATH = BASE / "development/development.csv"

FINAL_PATH = BASE / "final/final.csv"

TEMPLATE_PATH = (
    BASE / "development/development_template.csv"
)

REVIEW_DIR = BASE / "review"

REPORT_DIR = ROOT / "reports/intent_independent"

REVIEW_DIR.mkdir(parents=True, exist_ok=True)

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# 1. CONFIGURATION
# ==================================================

EXPECTED_DISTRIBUTION = {
    "single": 160,
    "ood": 20,
    "multi": 20,
    "ambiguous": 20
}

EXPECTED_LANGUAGE = {
    "natural": 60,
    "accent_free": 40,
    "typo": 20,
    "abbreviation": 20,
    "complex": 20
}

EXPECTED_ACTIONS = {
    "single": "route",
    "ood": "reject_ood",
    "multi": "clarify",
    "ambiguous": "clarify"
}

VALID_REVIEW_STATUS = {
    "pending",
    "approved",
    "rejected"
}

VALID_STYLES = set(EXPECTED_LANGUAGE)

CHECKS = []


# ==================================================
# 2. UTILITIES
# ==================================================

def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        return list(reader), reader.fieldnames


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def check(name, condition, details=""):

    passed = bool(condition)

    CHECKS.append({
        "check": name,
        "passed": passed,
        "details": details
    })

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {name}")

    if details:

        print(f"       {details}")

    return passed


# ==================================================
# 3. VALIDATE INDIVIDUAL SAMPLES
# ==================================================

def validate_samples(rows):

    errors = []

    for row in rows:

        sample_id = row["sample_id"]

        sample_type = row["sample_type"]

        intent = row["intent"]

        secondary = row["secondary_intent"]

        style = row["language_style"]

        action = row["expected_action"]

        status = row["review_status"]

        text = row["text"]

        def add_error(message):

            errors.append({
                "sample_id": sample_id,
                "text": text,
                "error": message
            })

        if not text.strip():

            add_error("Empty question")

        if sample_type not in EXPECTED_ACTIONS:

            add_error("Invalid sample type")

        elif action != EXPECTED_ACTIONS[sample_type]:

            add_error("Invalid expected action")

        if style not in VALID_STYLES:

            add_error("Invalid language style")

        if status not in VALID_REVIEW_STATUS:

            add_error("Invalid review status")

        if not row["author"].strip():

            add_error("Missing author")

        if status == "approved":

            if not row["reviewer"].strip():

                add_error("Approved without reviewer")

        if sample_type == "single":

            if intent not in INTENTS:

                add_error("Invalid single intent")

            if secondary.strip():

                add_error("Unexpected secondary intent")

        elif sample_type == "multi":

            if intent not in INTENTS:

                add_error("Invalid primary intent")

            if secondary not in INTENTS:

                add_error("Invalid secondary intent")

            if intent == secondary:

                add_error("Repeated multi-intent label")

        elif sample_type in {"ood", "ambiguous"}:

            if intent != "unknown":

                add_error("Expected unknown intent")

            if secondary.strip():

                add_error("Unexpected secondary intent")

        if style == "accent_free":

            normalized = normalize_text(text)

            accent_free = remove_vietnamese_accents(
                normalized
            )

            if normalized != accent_free:

                add_error(
                    "Accent-free sample contains accents"
                )

    return errors


# ==================================================
# 4. EXPORT VALIDATION ERRORS
# ==================================================

def export_errors(errors):

    path = REPORT_DIR / "development_validation_errors.csv"

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "sample_id",
                "text",
                "error"
            ]
        )

        writer.writeheader()

        writer.writerows(errors)

    return path


# ==================================================
# 5. EXPORT HUMAN REVIEW SHEET
# ==================================================

def export_review_sheet(rows):

    path = REVIEW_DIR / "development_semantic_review.csv"

    if path.exists():

        print("[SKIP] Existing review sheet preserved")

        return path

    fields = [
        "sample_id",
        "text",
        "sample_type",
        "intent",
        "secondary_intent",
        "language_style",
        "expected_action",
        "author",
        "reviewer",
        "review_status",
        "label_correct",
        "language_natural",
        "semantic_duplicate",
        "action_correct",
        "review_notes"
    ]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        for row in rows:

            review_row = dict(row)

            review_row.update({
                "label_correct": "",
                "language_natural": "",
                "semantic_duplicate": "",
                "action_correct": "",
                "review_notes": ""
            })

            writer.writerow(review_row)

    print("[PASS] Human review sheet exported")

    return path


# ==================================================
# 6. MAIN VALIDATION
# ==================================================

def main():

    print("=" * 70)

    print("SMARTLIFEPLANNER - BENCHMARK VALIDATION")

    print("=" * 70)

    rows, columns = read_csv(DEV_PATH)

    template_rows, _ = read_csv(TEMPLATE_PATH)

    dev_hash_before = sha256_file(DEV_PATH)

    final_hash_before = sha256_file(FINAL_PATH)

    # 1. Schema

    if not check(
        "CSV schema",
        columns == COLUMNS
    ):

        raise ValueError("Invalid CSV schema")

    # 2. Total samples

    check(
        "Total samples = 220",
        len(rows) == 220
    )

    # 3. Unique sample IDs

    ids = [
        row["sample_id"]
        for row in rows
    ]

    check(
        "Unique sample IDs",
        len(ids) == len(set(ids))
    )

    # 4. Template IDs

    template_ids = {
        row["sample_id"]
        for row in template_rows
    }

    check(
        "Template IDs preserved",
        set(ids) == template_ids
    )

    # 5. Non-empty questions

    check(
        "No empty questions",
        all(
            row["text"].strip()
            for row in rows
        )
    )

    # 6. Sample distribution

    distribution = Counter(
        row["sample_type"]
        for row in rows
    )

    check(
        "Sample type distribution",
        distribution == EXPECTED_DISTRIBUTION
    )

    # 7. Intent classes

    intent_distribution = Counter(
        row["intent"]
        for row in rows
        if row["sample_type"] == "single"
    )

    check(
        "All 20 intent classes",
        set(intent_distribution) == set(INTENTS)
    )

    # 8. Samples per intent

    check(
        "8 samples per intent",
        intent_distribution == {
            intent: 8
            for intent in INTENTS
        }
    )

    # 9. Language distribution

    language_distribution = Counter(
        row["language_style"]
        for row in rows
        if row["sample_type"] == "single"
    )

    check(
        "Language style distribution",
        language_distribution == EXPECTED_LANGUAGE
    )

    # 10. Validate individual samples

    errors = validate_samples(rows)

    check(
        "Individual sample validation",
        len(errors) == 0,
        f"Errors: {len(errors)}"
    )

    # 11. Canonical duplicates

    canonical_texts = [
        canonical(row["text"])
        for row in rows
    ]

    duplicate_count = (
        len(canonical_texts)
        - len(set(canonical_texts))
    )

    check(
        "Internal canonical duplicates",
        duplicate_count == 0,
        f"Duplicates: {duplicate_count}"
    )

    # 12. Compare against previous datasets

    print("\nDATA LEAKAGE CHECK")

    questions = {
        row["sample_id"]: row
        for row in rows
    }

    try:

        check_leakage(questions)

        leakage_passed = True

    except (ValueError, FileNotFoundError, AssertionError) as error:

        leakage_passed = False

        print(error)

    check(
        "Previous dataset text overlap",
        leakage_passed
    )

    # 13. Development unchanged

    check(
        "Development dataset unchanged",
        dev_hash_before == sha256_file(DEV_PATH)
    )

    # 14. Final unchanged

    check(
        "Final dataset unchanged",
        final_hash_before == sha256_file(FINAL_PATH)
    )

    # Review status

    review_distribution = Counter(
        row["review_status"]
        for row in rows
    )

    approved = review_distribution.get(
        "approved", 0
    )

    pending = review_distribution.get(
        "pending", 0
    )

    rejected = review_distribution.get(
        "rejected", 0
    )

    technical_passed = all(
        item["passed"]
        for item in CHECKS
    )

    human_review_completed = (
        approved == len(rows)
        and pending == 0
        and rejected == 0
        and all(
            row["reviewer"].strip()
            for row in rows
        )
    )

    errors_path = export_errors(errors)

    review_path = export_review_sheet(rows)

    # Save report

    report = {

        "dataset_version": "development-v1.0",

        "total_samples": len(rows),

        "intent_classes": len(intent_distribution),

        "distribution": dict(distribution),

        "intent_distribution": dict(
            intent_distribution
        ),

        "language_distribution": dict(
            language_distribution
        ),

        "validation_checks": CHECKS,

        "total_checks": len(CHECKS),

        "passed_checks": sum(
            item["passed"]
            for item in CHECKS
        ),

        "technical_validation_passed": technical_passed,

        "sample_errors": len(errors),

        "canonical_duplicates": duplicate_count,

        "text_leakage_check_passed": leakage_passed,

        "semantic_leakage_reviewed": False,

        "human_review": {
            "approved": approved,
            "pending": pending,
            "rejected": rejected,
            "completed": human_review_completed
        },

        "development_sha256": sha256_file(DEV_PATH),

        "final_sha256": sha256_file(FINAL_PATH),

        "development_ready_for_provisional_evaluation": (
            technical_passed
        ),

        "development_ready_for_evaluation": False,

        "independent_final_test": False,

        "integration_ready": False,

        "review_file": str(review_path),

        "errors_file": str(errors_path)
    }

    report_path = (
        REPORT_DIR / "development_validation_report.json"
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

    print("\n" + "=" * 70)

    print("VALIDATION SUMMARY")

    print("=" * 70)

    print(
        f"Technical checks: "
        f"{report['passed_checks']}/{len(CHECKS)}"
    )

    print(f"Total samples: {len(rows)}")

    print(f"Approved: {approved}")

    print(f"Pending: {pending}")

    print(f"Rejected: {rejected}")

    print(f"Sample errors: {len(errors)}")

    if technical_passed:

        print("[PASS] Technical validation completed")

    else:

        print("[FAIL] Technical validation failed")

    if not human_review_completed:

        print("[PENDING] Human semantic review")

    print("[PENDING] Semantic leakage review")

    print("[PENDING] Final independent evaluation")

    print("\nReport:", report_path)

    print("Review:", review_path)

    if not technical_passed:

        raise SystemExit(1)


if __name__ == "__main__":

    main()