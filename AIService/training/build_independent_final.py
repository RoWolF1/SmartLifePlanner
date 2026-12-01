import json
import re
import unicodedata
from pathlib import Path
from collections import Counter

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

FINAL_DIR = (
    ROOT / "data/benchmark/intent_independent/final"
)

QUESTIONS_DIR = FINAL_DIR / "questions"

TEMPLATE_PATH = FINAL_DIR / "final_template.csv"

OUTPUT_PATH = FINAL_DIR / "final_candidate.csv"

EXPECTED_COUNTS = {
    "single": 400,
    "multi": 50,
    "ambiguous": 50,
    "ood": 50
}

EXPECTED_ACTIONS = {
    "single": "route",
    "multi": "multi_route",
    "ambiguous": "clarify",
    "ood": "reject_ood"
}


def normalize(text):

    text = unicodedata.normalize(
        "NFD", text.lower()
    )

    text = text.replace("đ", "d")

    text = "".join(
        c for c in text
        if unicodedata.category(c) != "Mn"
    )

    text = re.sub(r"[^\w\s]", " ", text)

    return " ".join(text.split())


def load_questions(filename):

    path = QUESTIONS_DIR / filename

    if not path.exists():
        raise FileNotFoundError(path)

    if not path.read_text(
        encoding="utf-8-sig"
    ).strip():
        raise ValueError(
            f"Empty question file: {filename}"
        )

    with open(
        path, encoding="utf-8-sig"
    ) as f:
        return json.load(f)


def main():

    template = pd.read_csv(
        TEMPLATE_PATH,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    assert len(template) == 550
    assert template["sample_id"].is_unique

    assert (
        template["sample_type"]
        .value_counts()
        .to_dict()
        == EXPECTED_COUNTS
    )

    labels = set(
        template.loc[
            template["sample_type"] == "single",
            "intent"
        ]
    )

    assert len(labels) == 20

    question_map = {}

    for sample_type in EXPECTED_COUNTS:

        filename = f"{sample_type}_questions.json"

        questions = load_questions(filename)

        assert isinstance(questions, list)

        assert len(questions) == (
            EXPECTED_COUNTS[sample_type]
        ), f"Invalid count: {sample_type}"

        valid_ids = set(
            template.loc[
                template["sample_type"] == sample_type,
                "sample_id"
            ]
        )

        for item in questions:

            sample_id = item["sample_id"]

            assert sample_id in valid_ids

            assert sample_id not in question_map

            question_map[sample_id] = item

        print(
            f"[PASS] {sample_type}: "
            f"{len(questions)} samples"
        )

    assert len(question_map) == 550

    records = []

    for _, row in template.iterrows():

        record = row.to_dict()

        item = question_map[row["sample_id"]]

        sample_type = row["sample_type"]

        text = item["text"].strip()

        assert text, row["sample_id"]

        record["text"] = text

        record["expected_action"] = (
            EXPECTED_ACTIONS[sample_type]
        )

        if sample_type == "multi":

            record["intent"] = item["intent"]

            record["secondary_intent"] = (
                item["secondary_intent"]
            )

            assert record["intent"] in labels

            assert (
                record["secondary_intent"] in labels
            )

            assert (
                record["intent"]
                != record["secondary_intent"]
            )

        if sample_type == "single":

            assert item.get(
                "intent", row["intent"]
            ) == row["intent"]

            assert item.get(
                "language_style",
                row["language_style"]
            ) == row["language_style"]

        record["language_style"] = (
            row["language_style"]
            or item.get("language_style", "natural")
        )

        record["author"] = item.get(
            "author", "AI_assisted"
        )

        record["reviewer"] = ""

        record["review_status"] = "pending"

        records.append(record)

    result = pd.DataFrame(
        records,
        columns=template.columns
    )

    normalized = result["text"].map(normalize)

    duplicates = [
        text for text, count
        in Counter(normalized).items()
        if count > 1
    ]

    assert not duplicates, (
        f"Duplicate normalized texts: {duplicates}"
    )

    assert normalized.str.len().gt(0).all()

    assert result["sample_id"].is_unique

    assert len(result) == 550

    result.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 65)

    print("FINAL DATASET CANDIDATE CREATED")

    print("=" * 65)

    print("Total samples:", len(result))

    print("Duplicate normalized texts: 0")

    print("Human review: PENDING")

    print("Data leakage check: PENDING")

    print("Final evaluation: NOT RUN")

    print("Output:", OUTPUT_PATH)

    print(
        result["sample_type"].value_counts()
    )


if __name__ == "__main__":
    main()