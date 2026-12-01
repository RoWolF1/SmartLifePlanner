import json
import random
import hashlib
import unicodedata
from pathlib import Path
from itertools import combinations

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/raw/intent_v21/intents.csv"
OUTPUT = ROOT / "data/processed/intent_v21"
REPORT = ROOT / "reports/intent_v21"

SEED = 42


def normalize_text(text):
    text = unicodedata.normalize("NFC", str(text))
    text = text.lower().strip()

    return " ".join(text.split())


def main():

    rng = random.Random(SEED)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("INTENT V2.1 - DATA PREPROCESSING")
    print("=" * 60)

    df = pd.read_csv(
        INPUT,
        encoding="utf-8-sig"
    )

    # 1. Validate dataset structure

    required_columns = {
        "text",
        "intent",
        "family_id",
        "source",
    }

    assert required_columns.issubset(df.columns)

    assert not df[
        list(required_columns)
    ].isna().any().any()

    # 2. Normalize text

    df["text"] = df["text"].map(normalize_text)

    assert not df["text"].eq("").any()

    duplicate_count = int(
        df.duplicated(subset=["text"]).sum()
    )

    assert duplicate_count == 0

    print("[PASS] Required columns")
    print("[PASS] No missing values")
    print("[PASS] Text normalization")
    print("[PASS] No duplicate samples")

    # 3. Validate intent and family distribution

    assert len(df) == 6000
    assert df["intent"].nunique() == 20
    assert df["family_id"].nunique() == 400

    family_labels = df.groupby(
        "family_id"
    )["intent"].nunique()

    assert family_labels.max() == 1

    family_sizes = df.groupby(
        "family_id"
    ).size()

    assert family_sizes.eq(15).all()

    intent_sizes = df.groupby(
        "intent"
    ).size()

    assert intent_sizes.eq(300).all()

    print("[PASS] Total samples: 6000")
    print("[PASS] Total intents: 20")
    print("[PASS] Total families: 400")
    print("[PASS] Balanced class distribution")

    # 4. Split dataset by family

    train_parts = []
    val_parts = []
    test_parts = []

    intents = sorted(
        df["intent"].unique()
    )

    for intent in intents:

        subset = df[
            df["intent"] == intent
        ]

        families = sorted(
            subset["family_id"].unique()
        )

        assert len(families) == 20

        rng.shuffle(families)

        train_families = families[:14]
        val_families = families[14:17]
        test_families = families[17:20]

        train_parts.append(
            subset[
                subset["family_id"].isin(
                    train_families
                )
            ]
        )

        val_parts.append(
            subset[
                subset["family_id"].isin(
                    val_families
                )
            ]
        )

        test_parts.append(
            subset[
                subset["family_id"].isin(
                    test_families
                )
            ]
        )

    # 5. Shuffle each split

    train = pd.concat(train_parts).sample(
        frac=1,
        random_state=SEED
    ).reset_index(drop=True)

    val = pd.concat(val_parts).sample(
        frac=1,
        random_state=SEED
    ).reset_index(drop=True)

    test = pd.concat(test_parts).sample(
        frac=1,
        random_state=SEED
    ).reset_index(drop=True)

    splits = {
        "train": train,
        "validation": val,
        "test": test,
    }

    expected_samples = {
        "train": 4200,
        "validation": 900,
        "test": 900,
    }

    expected_per_intent = {
        "train": 210,
        "validation": 45,
        "test": 45,
    }

    expected_families = {
        "train": 280,
        "validation": 60,
        "test": 60,
    }

    # 6. Validate each split

    for name, split in splits.items():

        assert len(split) == expected_samples[name]

        assert set(split["intent"]) == set(intents)

        assert (
            split["family_id"].nunique()
            == expected_families[name]
        )

        counts = split["intent"].value_counts()

        assert counts.eq(
            expected_per_intent[name]
        ).all()

    print("[PASS] Train/Validation/Test sizes")
    print("[PASS] All 20 intents in each split")
    print("[PASS] Balanced split distribution")

    # 7. Data leakage checks

    leakage_report = {}

    for column in ["text", "family_id"]:

        leakage_report[column] = {}

        for left, right in combinations(splits, 2):

            overlap = set(
                splits[left][column]
            ) & set(
                splits[right][column]
            )

            overlap_count = len(overlap)

            leakage_report[column][
                f"{left}_vs_{right}"
            ] = overlap_count

            assert overlap_count == 0

    print("[PASS] No text overlap")
    print("[PASS] No family overlap")

    # 8. Export processed datasets

    for name, split in splits.items():

        split.to_csv(
            OUTPUT / f"{name}.csv",
            index=False,
            encoding="utf-8-sig"
        )

    # 9. Create preprocessing report

    report = {
        "dataset_version": "intent-v2.1",
        "random_seed": SEED,
        "source": "synthetic_template",
        "total_samples": len(df),
        "total_intents": len(intents),
        "total_families": 400,
        "families_per_intent": 20,
        "variants_per_family": 15,
        "duplicate_count": duplicate_count,
        "split_method": "group_by_family_id",
        "train_samples": len(train),
        "validation_samples": len(val),
        "test_samples": len(test),
        "train_families": 280,
        "validation_families": 60,
        "test_families": 60,
        "text_overlap": 0,
        "family_overlap": 0,
        "leakage_checks": leakage_report,
        "semantic_review": "pending",
        "dataset_sha256": hashlib.sha256(
            INPUT.read_bytes()
        ).hexdigest(),
        "class_distribution": {
            name: split["intent"]
            .value_counts()
            .to_dict()
            for name, split in splits.items()
        },
    }

    with (
        REPORT / "preprocessing_report.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    # 10. Export family assignment

    family_parts = []

    for name, split in splits.items():

        family_df = split[
            ["intent", "family_id"]
        ].drop_duplicates().copy()

        family_df["split"] = name

        family_parts.append(family_df)

    pd.concat(family_parts).sort_values(
        ["intent", "family_id"]
    ).to_csv(
        REPORT / "family_assignment.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("=" * 60)

    for name, split in splits.items():

        print(
            f"{name}: {len(split)} samples | "
            f"{split['family_id'].nunique()} families"
        )

    print("=" * 60)
    print(f"Output: {OUTPUT}")
    print(f"Reports: {REPORT}")
    print("DATA PREPROCESSING COMPLETED")


if __name__ == "__main__":
    main()
