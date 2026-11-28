import json
import random
import hashlib
import unicodedata

from collections import Counter

from training.llm_v2_config import (
    DATASET_VERSION,
    RANDOM_SEED,
    RAW_DATA_DIR,
    REPORT_DIR,
    CATEGORY_TARGETS,
    TOTAL_SAMPLES,
    SYSTEM_PROMPT
)

from training.llm_v2_numeric import (
    calorie_sample,
    meal_sample,
    water_sleep_sample,
    progress_sample,
    body_metrics_sample,
    activity_sample
)

from training.llm_v2_language import (
    missing_data_sample,
    safety_sample,
    nutrition_sample,
    planning_sample
)


GENERATORS = {
    "calorie_tracking": calorie_sample,
    "meal_recommendation": meal_sample,
    "water_sleep_tracking": water_sleep_sample,
    "progress_analysis": progress_sample,
    "missing_data": missing_data_sample,
    "health_safety": safety_sample,
    "nutrition_advice": nutrition_sample,
    "daily_planning": planning_sample,
    "body_metrics": body_metrics_sample,
    "activity_tracking": activity_sample
}


def normalize_text(text):

    text = unicodedata.normalize(
        "NFC",
        text
    )

    return " ".join(
        text.lower().split()
    )


def generate_dataset():

    rng = random.Random(RANDOM_SEED)

    RAW_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    samples = []

    seen_questions = set()

    duplicates = 0

    attempts = 0

    print("=" * 60)
    print("SMARTLIFEPLANNER DATASET V0.2")
    print("=" * 60)

    for category, target in CATEGORY_TARGETS.items():

        generator = GENERATORS[category]

        generated = 0

        category_attempts = 0

        while generated < target:

            category_attempts += 1

            attempts += 1

            if category_attempts > target * 500:

                raise RuntimeError(
                    f"Cannot generate enough "
                    f"unique samples: {category}"
                )

            variant = generated % 5

            question, answer = generator(
                rng,
                variant
            )

            question = question.strip()

            answer = answer.strip()

            if not question or not answer:

                raise ValueError(
                    "Empty question or answer"
                )

            normalized = normalize_text(
                question
            )

            if normalized in seen_questions:

                duplicates += 1

                continue

            seen_questions.add(normalized)

            family = (
                f"{category}_variant_{variant}"
            )

            sample = {
                "id": (
                    f"SLP_V2_{len(samples) + 1:06d}"
                ),

                "category": category,

                "template_family": family,

                "source": "synthetic",

                "dataset_version": DATASET_VERSION,

                "messages": [
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": question
                    },
                    {
                        "role": "assistant",
                        "content": answer
                    }
                ]
            }

            samples.append(sample)

            generated += 1

        print(
            f"{category}: "
            f"{generated}/{target}"
        )

    rng.shuffle(samples)

    if len(samples) != TOTAL_SAMPLES:

        raise RuntimeError(
            "Invalid dataset size"
        )

    category_counts = Counter(
        item["category"]
        for item in samples
    )

    family_counts = Counter(
        item["template_family"]
        for item in samples
    )

    answer_counts = Counter(
        normalize_text(
            item["messages"][2]["content"]
        )
        for item in samples
    )

    assert dict(category_counts) == CATEGORY_TARGETS

    assert len(seen_questions) == len(samples)

    dataset_path = (
        RAW_DATA_DIR
        / "instruction_dataset.jsonl"
    )

    with dataset_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        for sample in samples:

            file.write(
                json.dumps(
                    sample,
                    ensure_ascii=False
                ) + "\n"
            )

    checksum = hashlib.sha256(
        dataset_path.read_bytes()
    ).hexdigest()

    report = {
        "dataset_version": DATASET_VERSION,

        "source": "synthetic",

        "random_seed": RANDOM_SEED,

        "generation_attempts": attempts,

        "unique_samples": len(samples),

        "duplicates_rejected": duplicates,

        "unique_answers": len(answer_counts),

        "category_count": len(category_counts),

        "template_family_count": len(family_counts),

        "categories": dict(category_counts),

        "template_families": dict(family_counts),

        "dataset_sha256": checksum,

        "dataset_size_bytes": (
            dataset_path.stat().st_size
        ),

        "training_status": "not_trained",

        "validation_status": (
            "structural_checks_passed"
        ),

        "limitations": [
            "Synthetic data only",
            "Repeated answer patterns",
            "Limited semantic diversity",
            "Manual quality review required"
        ]
    }

    report_path = (
        REPORT_DIR / "dataset_info.json"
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

    print("Unique samples:", len(samples))

    print("Unique answers:", len(answer_counts))

    print("Categories:", len(category_counts))

    print("Template families:", len(family_counts))

    print("Duplicates rejected:", duplicates)

    print("SHA256:", checksum)

    print("Dataset:", dataset_path)

    print("Report:", report_path)

    print("=" * 60)

    print("DATASET V0.2 GENERATION COMPLETED")

    print("=" * 60)


if __name__ == "__main__":

    generate_dataset()