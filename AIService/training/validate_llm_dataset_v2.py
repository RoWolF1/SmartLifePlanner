import json
import random
import hashlib
import unicodedata

from collections import Counter, defaultdict

from training.llm_v2_config import (
    RAW_DATA_DIR,
    REPORT_DIR,
    CATEGORY_TARGETS,
    TOTAL_SAMPLES,
    DATASET_VERSION,
    RANDOM_SEED,
    SYSTEM_PROMPT
)

INPUT_FILE = (
    RAW_DATA_DIR / "instruction_dataset.jsonl"
)


def normalize_text(text):

    text = unicodedata.normalize("NFC", text)

    return " ".join(text.casefold().split())


def validate_dataset():

    records = []

    ids = set()

    questions = set()

    categories = Counter()

    families = defaultdict(list)

    answers = Counter()

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        for line_number, line in enumerate(file, 1):

            if not line.strip():
                continue

            sample = json.loads(line)

            sample_id = sample["id"]

            category = sample["category"]

            family = sample["template_family"]

            messages = sample["messages"]

            assert sample_id not in ids, (
                f"Duplicate ID: {sample_id}"
            )

            assert category in CATEGORY_TARGETS

            assert sample["source"] == "synthetic"

            assert (
                sample["dataset_version"]
                == DATASET_VERSION
            )

            assert len(messages) == 3

            assert [
                item["role"]
                for item in messages
            ] == [
                "system",
                "user",
                "assistant"
            ]

            for message in messages:

                assert isinstance(
                    message["content"],
                    str
                )

                assert message["content"].strip()

            assert (
                messages[0]["content"]
                == SYSTEM_PROMPT
            )

            question = normalize_text(
                messages[1]["content"]
            )

            answer = normalize_text(
                messages[2]["content"]
            )

            assert question not in questions, (
                f"Duplicate question at "
                f"line {line_number}"
            )

            assert family in {
                f"{category}_variant_{i}"
                for i in range(5)
            }

            ids.add(sample_id)

            questions.add(question)

            categories[category] += 1

            answers[answer] += 1

            families[family].append(sample)

            records.append(sample)

    assert len(records) == TOTAL_SAMPLES

    assert dict(categories) == CATEGORY_TARGETS

    assert len(families) == 50

    for category, target in CATEGORY_TARGETS.items():

        for variant in range(5):

            family = (
                f"{category}_variant_{variant}"
            )

            assert len(families[family]) == target // 5

    checksum = hashlib.sha256(
        INPUT_FILE.read_bytes()
    ).hexdigest()

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    rng = random.Random(RANDOM_SEED)

    review_samples = []

    for family, samples in sorted(families.items()):

        selected = rng.sample(
            samples,
            min(2, len(samples))
        )

        review_samples.extend(selected)

    review_path = (
        REPORT_DIR / "quality_review_samples.json"
    )

    review_path.write_text(
        json.dumps(
            review_samples,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    report = {
        "dataset_version": DATASET_VERSION,

        "total_samples": len(records),

        "unique_questions": len(questions),

        "unique_answers": len(answers),

        "categories": dict(categories),

        "template_families": len(families),

        "family_sizes": {
            family: len(samples)
            for family, samples in families.items()
        },

        "dataset_sha256": checksum,

        "structural_validation": "passed",

        "semantic_validation": "pending_review",

        "manual_review_samples": len(review_samples)
    }

    report_path = (
        REPORT_DIR / "quality_validation.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("=" * 60)

    print("DATASET V0.2 QUALITY VALIDATION")

    print("=" * 60)

    print("Total samples:", len(records))

    print("Unique questions:", len(questions))

    print("Unique answers:", len(answers))

    print("Template families:", len(families))

    print("Manual review samples:", len(review_samples))

    print("SHA256:", checksum)

    print("Review file:", review_path)

    print("Report:", report_path)

    print("=" * 60)

    print("STRUCTURAL VALIDATION PASSED")

    print("=" * 60)

    return records


if __name__ == "__main__":

    validate_dataset()