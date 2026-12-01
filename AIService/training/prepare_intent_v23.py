import json
import hashlib
import shutil

from pathlib import Path
from itertools import combinations

import pandas as pd

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents,
)


ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data/raw/intent_v23"

OLD_DATA = ROOT / "data/processed/intent_v22"

OUTPUT = ROOT / "data/processed/intent_v23"

REPORTS = ROOT / "reports/intent_v23"

SEED = 42

REQUIRED_COLUMNS = [
    "text",
    "intent",
    "family_id",
    "source",
]


# ============================================================
# UTILITIES
# ============================================================

def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def load_dataset(path):

    assert path.exists(), (
        f"Missing file: {path}"
    )

    df = pd.read_csv(
        path,
        encoding="utf-8-sig",
    )

    assert set(
        REQUIRED_COLUMNS
    ).issubset(df.columns)

    df = df[REQUIRED_COLUMNS].copy()

    assert not df.isna().any().any(), (
        f"Missing values: {path}"
    )

    for column in REQUIRED_COLUMNS:

        df[column] = (
            df[column]
            .astype(str)
            .str.strip()
        )

        assert df[column].ne("").all()

    df["text"] = df["text"].map(
        normalize_text
    )

    assert df["text"].is_unique, (
        f"Duplicate text: {path}"
    )

    assert df.groupby(
        "family_id"
    )["intent"].nunique().eq(1).all()

    return df


def row_set(df):

    return set(
        df[REQUIRED_COLUMNS]
        .itertuples(
            index=False,
            name=None,
        )
    )


def class_distribution(df):

    return {

        str(intent): int(count)

        for intent, count in (
            df["intent"]
            .value_counts()
            .sort_index()
            .items()
        )

    }


def split_statistics(df):

    return {

        "samples": len(df),

        "families": int(
            df["family_id"].nunique()
        ),

        "intents": int(
            df["intent"].nunique()
        ),

        "class_distribution": (
            class_distribution(df)
        ),

    }


# ============================================================
# MAIN
# ============================================================

def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 60)

    print(
        "INTENT V2.3 - DATA PREPROCESSING"
    )

    print("=" * 60)

    # 1. Load datasets

    full = load_dataset(
        RAW / "intents.csv"
    )

    new_samples = load_dataset(
        RAW / "new_samples.csv"
    )

    old_train = load_dataset(
        OLD_DATA / "train.csv"
    )

    old_val = load_dataset(
        OLD_DATA / "validation.csv"
    )

    old_test = load_dataset(
        OLD_DATA / "test.csv"
    )

    print("[PASS] Required columns")

    print("[PASS] No missing values")

    print("[PASS] Text normalization")

    print("[PASS] No duplicate samples")

    # 2. Validate dataset structure

    assert len(full) == 6500

    assert full["intent"].nunique() == 20

    assert full["family_id"].nunique() == 500

    assert len(new_samples) == 500

    assert new_samples[
        "family_id"
    ].nunique() == 100

    assert new_samples.groupby(
        "family_id"
    ).size().eq(5).all()

    assert new_samples[
        "source"
    ].eq(
        "synthetic_semantic_v23"
    ).all()

    assert new_samples[
        "family_id"
    ].str.startswith("v23_").all()

    print("[PASS] Total samples: 6500")

    print("[PASS] Total intents: 20")

    print("[PASS] Total families: 500")

    print("[PASS] New samples: 500")

    # 3. Validate old splits

    assert len(old_train) == 4200

    assert len(old_val) == 900

    assert len(old_test) == 900

    assert old_train[
        "family_id"
    ].nunique() == 280

    assert old_val[
        "family_id"
    ].nunique() == 60

    assert old_test[
        "family_id"
    ].nunique() == 60

    old_full = pd.concat(

        [
            old_train,
            old_val,
            old_test,
        ],

        ignore_index=True,

    )

    assert len(old_full) == 6000

    assert old_full["text"].is_unique

    assert old_full[
        "family_id"
    ].nunique() == 400

    assert not (

        set(old_full["family_id"])

        & set(new_samples["family_id"])

    )

    print("[PASS] Original v2.2 splits")

    # 4. Verify dataset consistency

    reconstructed = pd.concat(

        [
            old_full,
            new_samples,
        ],

        ignore_index=True,

    )

    assert len(reconstructed) == 6500

    assert reconstructed[
        "text"
    ].is_unique

    assert row_set(full) == row_set(
        reconstructed
    ), (
        "Raw dataset does not match "
        "old splits plus new samples"
    )

    print("[PASS] Dataset consistency")

    # 5. Create new training split

    train = pd.concat(

        [
            old_train,
            new_samples,
        ],

        ignore_index=True,

    )

    train = train.sample(

        frac=1,

        random_state=SEED,

    ).reset_index(drop=True)

    validation = old_val.copy()

    test = old_test.copy()

    splits = {

        "train": train,

        "validation": validation,

        "test": test,

    }

    # 6. Validate split sizes

    expected = {

        "train": (4700, 380),

        "validation": (900, 60),

        "test": (900, 60),

    }

    all_intents = set(full["intent"])

    for name, df in splits.items():

        expected_samples, expected_families = (
            expected[name]
        )

        assert len(df) == expected_samples

        assert df[
            "family_id"
        ].nunique() == expected_families

        assert set(
            df["intent"]
        ) == all_intents

        assert df["text"].is_unique

        assert df.groupby(
            "family_id"
        )["intent"].nunique().eq(1).all()

    print("[PASS] Train/Validation/Test sizes")

    print("[PASS] All 20 intents in each split")

    # 7. Check data leakage

    leakage_report = {}

    for first, second in combinations(
        splits.keys(),
        2,
    ):

        first_df = splits[first]

        second_df = splits[second]

        text_overlap = (

            set(first_df["text"])

            & set(second_df["text"])

        )

        family_overlap = (

            set(first_df["family_id"])

            & set(second_df["family_id"])

        )

        accent_free_overlap = (

            set(
                first_df["text"].map(
                    remove_vietnamese_accents
                )
            )

            & set(
                second_df["text"].map(
                    remove_vietnamese_accents
                )
            )

        )

        assert not text_overlap, (
            f"Text overlap: {first}/{second}"
        )

        assert not family_overlap, (
            f"Family overlap: {first}/{second}"
        )

        assert not accent_free_overlap, (
            f"Accent-free overlap: "
            f"{first}/{second}"
        )

        leakage_report[
            f"{first}_vs_{second}"
        ] = {

            "text_overlap": len(
                text_overlap
            ),

            "family_overlap": len(
                family_overlap
            ),

            "accent_free_overlap": len(
                accent_free_overlap
            ),

        }

    print("[PASS] No text overlap")

    print("[PASS] No family overlap")

    print("[PASS] No accent-free overlap")

    # 8. Verify new samples are train only

    new_families = set(
        new_samples["family_id"]
    )

    assert new_families.issubset(
        set(train["family_id"])
    )

    assert not (

        new_families

        & set(validation["family_id"])

    )

    assert not (

        new_families

        & set(test["family_id"])

    )

    assert row_set(
        train[
            train["family_id"].isin(
                new_families
            )
        ]
    ) == row_set(new_samples)

    print("[PASS] All 500 new samples in Train")

    # 9. Validate class distribution

    expected_train_counts = (

        old_train["intent"]
        .value_counts()
        .add(

            new_samples["intent"]
            .value_counts(),

            fill_value=0,

        )
        .astype(int)
        .sort_index()

    )

    actual_train_counts = (

        train["intent"]
        .value_counts()
        .sort_index()

    )

    assert actual_train_counts.equals(
        expected_train_counts
    )

    assert validation[
        "intent"
    ].value_counts().eq(45).all()

    assert test[
        "intent"
    ].value_counts().eq(45).all()

    print("[PASS] Expected class distribution")

    # 10. Export datasets

    train.to_csv(

        OUTPUT / "train.csv",

        index=False,

        encoding="utf-8-sig",

    )

    # Preserve original validation/test bytes

    for name in [
        "validation",
        "test",
    ]:

        shutil.copyfile(

            OLD_DATA / f"{name}.csv",

            OUTPUT / f"{name}.csv",

        )

    # 11. Verify unchanged validation/test

    for name in [
        "validation",
        "test",
    ]:

        old_hash = sha256_file(
            OLD_DATA / f"{name}.csv"
        )

        new_hash = sha256_file(
            OUTPUT / f"{name}.csv"
        )

        assert old_hash == new_hash

        print(
            f"[PASS] {name} SHA256 unchanged"
        )

    # 12. Export family assignments

    family_assignments = []

    for name, df in splits.items():

        for family_id, group in df.groupby(
            "family_id"
        ):

            family_assignments.append({

                "family_id": family_id,

                "intent": group[
                    "intent"
                ].iloc[0],

                "split": name,

                "samples": len(group),

                "is_new_family": (
                    family_id in new_families
                ),

            })

    assignment_df = pd.DataFrame(
        family_assignments
    )

    assert len(assignment_df) == 500

    assert assignment_df[
        "family_id"
    ].is_unique

    assignment_df.to_csv(

        REPORTS / "family_assignment.csv",

        index=False,

        encoding="utf-8-sig",

    )

    # 13. Export class distribution

    distribution_df = pd.DataFrame({

        name: df["intent"].value_counts()

        for name, df in splits.items()

    }).fillna(0).astype(int)

    distribution_df["total"] = (
        distribution_df.sum(axis=1)
    )

    distribution_df = (
        distribution_df.sort_index()
    )

    distribution_df.to_csv(

        REPORTS / "class_distribution.csv",

        encoding="utf-8-sig",

    )

    # 14. Export preprocessing report

    report = {

        "dataset_version": "intent-v2.3",

        "base_dataset": "intent-v2.2",

        "random_seed": SEED,

        "total_samples": 6500,

        "total_intents": 20,

        "total_families": 500,

        "new_samples": 500,

        "new_families": 100,

        "split_method": (
            "preserve_v22_splits_"
            "append_new_train_families"
        ),

        "new_samples_train_only": True,

        "validation_unchanged": True,

        "test_unchanged": True,

        "train_balanced": False,

        "validation_balanced": True,

        "test_balanced": True,

        "semantic_review": "pending",

        "independent_final_test": False,

        "leakage_checks": leakage_report,

        "splits": {

            name: split_statistics(df)

            for name, df in splits.items()

        },

        "sha256": {

            name: sha256_file(
                OUTPUT / f"{name}.csv"
            )

            for name in splits

        },

        "raw_dataset_sha256": sha256_file(
            RAW / "intents.csv"
        ),

    }

    with (

        REPORTS / "preprocessing_report.json"

    ).open(

        "w",

        encoding="utf-8",

    ) as file:

        json.dump(

            report,

            file,

            ensure_ascii=False,

            indent=4,

        )

    # 15. Print final results

    print("=" * 60)

    print("SPLIT SUMMARY")

    print("=" * 60)

    for name, df in splits.items():

        print(

            f"{name:12s}: "

            f"{len(df):4d} samples | "

            f"{df['family_id'].nunique()} families"

        )

    print("=" * 60)

    print("CLASS DISTRIBUTION")

    print("=" * 60)

    print(distribution_df.to_string())

    print("=" * 60)

    print("Validation preserved: True")

    print("Test preserved: True")

    print("New samples train only: True")

    print("Semantic review: PENDING")

    print(f"Output: {OUTPUT}")

    print(f"Reports: {REPORTS}")

    print("=" * 60)

    print(
        "INTENT V2.3 DATA PREPROCESSING COMPLETED"
    )


if __name__ == "__main__":

    main()