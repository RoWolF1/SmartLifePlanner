import json
import random
import hashlib

from collections import defaultdict, Counter

from training.llm_v2_config import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    REPORT_DIR,
    CATEGORY_TARGETS,
    RANDOM_SEED,
    DATASET_VERSION
)

from training.validate_llm_dataset_v2 import (
    validate_dataset,
    normalize_text
)


def split_dataset():

    records = validate_dataset()

    rng = random.Random(RANDOM_SEED)

    grouped = defaultdict(
        lambda: defaultdict(list)
    )

    for sample in records:

        grouped[
            sample["category"]
        ][
            sample["template_family"]
        ].append(sample)

    splits = {
        "train": [],
        "validation": [],
        "test": []
    }

    assignments = {}

    for category in CATEGORY_TARGETS:

        families = sorted(
            grouped[category].keys()
        )

        assert len(families) == 5

        rng.shuffle(families)

        family_assignment = {
            "train": families[:3],

            "validation": families[3:4],

            "test": families[4:5]
        }

        assignments[category] = family_assignment

        for split_name, selected_families in (
            family_assignment.items()
        ):

            for family in selected_families:

                splits[split_name].extend(
                    grouped[category][family]
                )

    for samples in splits.values():

        rng.shuffle(samples)

    family_sets = {}

    question_sets = {}

    id_sets = {}

    for name, samples in splits.items():

        family_sets[name] = {
            sample["template_family"]
            for sample in samples
        }

        question_sets[name] = {
            normalize_text(
                sample["messages"][1]["content"]
            )
            for sample in samples
        }

        id_sets[name] = {
            sample["id"]
            for sample in samples
        }

    pairs = [
        ("train", "validation"),
        ("train", "test"),
        ("validation", "test")
    ]

    for first, second in pairs:

        assert not (
            family_sets[first]
            & family_sets[second]
        )

        assert not (
            question_sets[first]
            & question_sets[second]
        )

        assert not (
            id_sets[first]
            & id_sets[second]
        )

    assert len(splits["train"]) == 1200

    assert len(splits["validation"]) == 400

    assert len(splits["test"]) == 400

    PROCESSED_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    statistics = {}

    for name, samples in splits.items():

        output_file = (
            PROCESSED_DATA_DIR
            / f"{name}.jsonl"
        )

        with output_file.open(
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

        category_counts = Counter(
            sample["category"]
            for sample in samples
        )

        assert len(category_counts) == 10

        statistics[name] = {
            "samples": len(samples),

            "categories": dict(category_counts),

            "template_families": sorted(
                family_sets[name]
            ),

            "family_count": len(
                family_sets[name]
            ),

            "sha256": hashlib.sha256(
                output_file.read_bytes()
            ).hexdigest()
        }

        print("-" * 60)

        print("Split:", name)

        print("Samples:", len(samples))

        print(
            "Template families:",
            len(family_sets[name])
        )

        print(
            "Categories:",
            dict(category_counts)
        )

    report = {
        "dataset_version": DATASET_VERSION,

        "random_seed": RANDOM_SEED,

        "split_method": "category_group_based",

        "group_column": "template_family",

        "split_ratio": {
            "train": 0.6,
            "validation": 0.2,
            "test": 0.2
        },

        "source_sha256": hashlib.sha256(
            (
                RAW_DATA_DIR
                / "instruction_dataset.jsonl"
            ).read_bytes()
        ).hexdigest(),

        "family_overlap": 0,

        "question_overlap": 0,

        "id_overlap": 0,

        "assignments": assignments,

        "statistics": statistics,

        "limitations": [
            "Synthetic dataset",
            "Different family IDs do not guarantee "
            "semantic independence"
        ]
    }

    report_path = (
        REPORT_DIR / "split_report.json"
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

    print("Train:", len(splits["train"]))

    print(
        "Validation:",
        len(splits["validation"])
    )

    print("Test:", len(splits["test"]))

    print("Family overlap: 0")

    print("Question overlap: 0")

    print("ID overlap: 0")

    print("Report:", report_path)

    print("=" * 60)

    print("GROUP SPLIT COMPLETED")

    print("=" * 60)


if __name__ == "__main__":

    split_dataset()