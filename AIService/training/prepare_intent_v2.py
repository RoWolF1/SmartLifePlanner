import json
import random
import hashlib
import unicodedata
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/raw/intent_v2/intents.csv"
OUTPUT = ROOT / "data/processed/intent_v2"
REPORT = ROOT / "reports/intent_v2"

SEED = 42


def normalize_text(text):
    text = unicodedata.normalize("NFC", str(text))
    text = text.lower().strip()
    return " ".join(text.split())


def main():
    random.seed(SEED)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INPUT, encoding="utf-8-sig")

    print("=" * 50)
    print("INTENT V2 - DATA PREPROCESSING")
    print("=" * 50)

    required_columns = {
        "text",
        "intent",
        "family_id",
        "source",
    }

    if not required_columns.issubset(df.columns):
        raise ValueError("Dataset thiếu cột bắt buộc.")

    if df[list(required_columns)].isna().any().any():
        raise ValueError("Dataset chứa dữ liệu null.")

    # Chuẩn hóa văn bản
    df["text"] = df["text"].map(normalize_text)

    if df["text"].eq("").any():
        raise ValueError("Dataset chứa câu rỗng.")

    # Kiểm tra mẫu trùng lặp
    duplicate_count = int(
        df.duplicated(subset=["text"]).sum()
    )

    if duplicate_count > 0:
        raise ValueError(
            f"Phát hiện {duplicate_count} mẫu trùng."
        )

    # Kiểm tra family không thuộc nhiều intent
    family_labels = df.groupby("family_id")[
        "intent"
    ].nunique()

    assert family_labels.max() == 1

    assert len(df) == 2000
    assert df["intent"].nunique() == 20

    print(f"[PASS] Total samples: {len(df)}")
    print("[PASS] Required columns")
    print("[PASS] No missing values")
    print("[PASS] No duplicate samples")

    train_parts = []
    val_parts = []
    test_parts = []

    intents = sorted(df["intent"].unique())

    # Chia dữ liệu theo family_id
    for index, intent in enumerate(intents):

        subset = df[df["intent"] == intent]

        families = sorted(
            subset["family_id"].unique()
        )

        assert len(families) == 10
        assert len(subset) == 100

        random.shuffle(families)

        train_families = families[:7]

        if index % 2 == 0:
            val_families = families[7:8]
            test_families = families[8:]
        else:
            val_families = families[7:9]
            test_families = families[9:]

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

    train = pd.concat(train_parts).sample(
        frac=1, random_state=SEED
    ).reset_index(drop=True)

    val = pd.concat(val_parts).sample(
        frac=1, random_state=SEED
    ).reset_index(drop=True)

    test = pd.concat(test_parts).sample(
        frac=1, random_state=SEED
    ).reset_index(drop=True)

    # Kiểm tra số lượng
    assert len(train) == 1400
    assert len(val) == 300
    assert len(test) == 300

    # Kiểm tra rò rỉ dữ liệu
    for column in ["text", "family_id"]:

        train_values = set(train[column])
        val_values = set(val[column])
        test_values = set(test[column])

        assert not train_values & val_values
        assert not train_values & test_values
        assert not val_values & test_values

    print("[PASS] No text overlap")
    print("[PASS] No family overlap")

    # Kiểm tra đủ 20 intent trong mỗi tập
    for split in [train, val, test]:
        assert set(split["intent"]) == set(intents)

    print("[PASS] All 20 intents in each split")

    # Xuất dữ liệu
    train.to_csv(
        OUTPUT / "train.csv",
        index=False,
        encoding="utf-8-sig",
    )

    val.to_csv(
        OUTPUT / "validation.csv",
        index=False,
        encoding="utf-8-sig",
    )

    test.to_csv(
        OUTPUT / "test.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Báo cáo phục vụ đồ án
    report = {
        "dataset_version": "intent-v2.0",
        "random_seed": SEED,
        "source": "synthetic_template",
        "total_samples": len(df),
        "total_intents": len(intents),
        "total_families": int(
            df["family_id"].nunique()
        ),
        "duplicate_count": duplicate_count,
        "split_method": "group_by_family_id",
        "train_samples": len(train),
        "validation_samples": len(val),
        "test_samples": len(test),
        "train_families": int(
            train["family_id"].nunique()
        ),
        "validation_families": int(
            val["family_id"].nunique()
        ),
        "test_families": int(
            test["family_id"].nunique()
        ),
        "text_overlap": 0,
        "family_overlap": 0,
        "dataset_sha256": hashlib.sha256(
            INPUT.read_bytes()
        ).hexdigest(),
        "class_distribution": {
            "train": train["intent"]
                .value_counts().to_dict(),
            "validation": val["intent"]
                .value_counts().to_dict(),
            "test": test["intent"]
                .value_counts().to_dict(),
        },
    }

    with (
        REPORT / "preprocessing_report.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    print("=" * 50)
    print(f"Train samples: {len(train)}")
    print(f"Validation samples: {len(val)}")
    print(f"Test samples: {len(test)}")

    print(
        "Train families:",
        train["family_id"].nunique()
    )

    print(
        "Validation families:",
        val["family_id"].nunique()
    )

    print(
        "Test families:",
        test["family_id"].nunique()
    )

    print("=" * 50)
    print("DATA PREPROCESSING COMPLETED")


if __name__ == "__main__":
    main()