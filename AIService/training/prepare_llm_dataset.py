import json
import random
import hashlib

from collections import Counter
from statistics import mean

from datasets import Dataset, DatasetDict
from transformers import AutoTokenizer

from training.llm_config import (
    BASE_MODEL_DIR,
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    REPORT_DIR,
    RANDOM_SEED,
    MAX_SEQUENCE_LENGTH
)


INPUT_FILE = (
    RAW_DATA_DIR / "instruction_dataset.jsonl"
)

OUTPUT_DIR = (
    PROCESSED_DATA_DIR / "tokenized_dataset"
)


def load_dataset():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    records = []
    seen_questions = set()
    seen_ids = set()

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        for line_number, line in enumerate(file, 1):

            if not line.strip():
                continue

            sample = json.loads(line)

            messages = sample.get("messages", [])

            roles = [
                message.get("role")
                for message in messages
            ]

            if roles != [
                "system",
                "user",
                "assistant"
            ]:
                raise ValueError(
                    f"Invalid roles at line {line_number}"
                )

            for message in messages:

                content = message.get("content")

                if (
                    not isinstance(content, str)
                    or not content.strip()
                ):
                    raise ValueError(
                        f"Empty content at line {line_number}"
                    )

            sample_id = sample["id"]

            if sample_id in seen_ids:
                raise ValueError(
                    f"Duplicate ID: {sample_id}"
                )

            seen_ids.add(sample_id)

            question = (
                messages[1]["content"]
                .strip()
                .casefold()
            )

            if question in seen_questions:
                continue

            seen_questions.add(question)

            records.append(sample)

    if not records:
        raise ValueError("Dataset is empty")

    return records


def split_dataset(records):

    rng = random.Random(RANDOM_SEED)

    records = records.copy()

    rng.shuffle(records)

    total = len(records)

    train_end = int(total * 0.8)
    validation_end = int(total * 0.9)

    splits = {
        "train": records[:train_end],
        "validation": records[
            train_end:validation_end
        ],
        "test": records[validation_end:]
    }

    for name, items in splits.items():

        if not items:
            raise ValueError(
                f"Empty split: {name}"
            )

    return splits


def tokenize_sample(sample, tokenizer):

    messages = sample["messages"]

    prompt_text = tokenizer.apply_chat_template(
        messages[:2],
        tokenize=False,
        add_generation_prompt=True
    )

    full_text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=False
    )

    prompt_ids = tokenizer(
        prompt_text,
        add_special_tokens=False
    )["input_ids"]

    full_ids = tokenizer(
        full_text,
        add_special_tokens=False
    )["input_ids"]

    prompt_length = len(prompt_ids)

    if full_ids[:prompt_length] != prompt_ids:

        raise ValueError(
            f"Token prefix mismatch: {sample['id']}"
        )

    if len(full_ids) > MAX_SEQUENCE_LENGTH:

        raise ValueError(
            f"Sequence too long: {sample['id']}"
        )

    labels = (
        [-100] * prompt_length
        + full_ids[prompt_length:]
    )

    supervised_tokens = sum(
        label != -100
        for label in labels
    )

    if supervised_tokens == 0:

        raise ValueError(
            f"No supervised tokens: {sample['id']}"
        )

    assert len(full_ids) == len(labels)

    return {
        "input_ids": full_ids,
        "attention_mask": [1] * len(full_ids),
        "labels": labels
    }


def prepare_dataset():

    print("=" * 60)
    print("SMARTLIFEPLANNER LLM DATA PREPARATION")
    print("=" * 60)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    PROCESSED_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("Loading raw dataset...")

    records = load_dataset()

    print("Valid samples:", len(records))

    print("Loading tokenizer...")

    tokenizer = AutoTokenizer.from_pretrained(
        str(BASE_MODEL_DIR),
        local_files_only=True,
        trust_remote_code=False
    )

    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    splits = split_dataset(records)

    processed = {}
    statistics = {}

    for name, samples in splits.items():

        print("-" * 60)
        print("Processing:", name)

        tokenized = [
            tokenize_sample(sample, tokenizer)
            for sample in samples
        ]

        lengths = [
            len(item["input_ids"])
            for item in tokenized
        ]

        answer_lengths = [
            sum(
                label != -100
                for label in item["labels"]
            )
            for item in tokenized
        ]

        processed[name] = Dataset.from_list(
            tokenized
        )

        statistics[name] = {
            "samples": len(samples),
            "min_tokens": min(lengths),
            "max_tokens": max(lengths),
            "average_tokens": round(
                mean(lengths), 2
            ),
            "total_tokens": sum(lengths),
            "supervised_tokens": sum(
                answer_lengths
            ),
            "categories": dict(
                Counter(
                    item["category"]
                    for item in samples
                )
            )
        }

        raw_split_path = (
            PROCESSED_DATA_DIR
            / f"{name}.jsonl"
        )

        with raw_split_path.open(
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

        print("Samples:", len(samples))
        print("Min tokens:", min(lengths))
        print("Max tokens:", max(lengths))

        print(
            "Average tokens:",
            round(mean(lengths), 2)
        )

        print(
            "Supervised tokens:",
            sum(answer_lengths)
        )

    dataset = DatasetDict(processed)

    dataset.save_to_disk(
        str(OUTPUT_DIR)
    )

    report = {
        "dataset_version": "slp-dataset-v0.1",
        "source": "synthetic",
        "source_sha256": hashlib.sha256(
            INPUT_FILE.read_bytes()
        ).hexdigest(),
        "random_seed": RANDOM_SEED,
        "total_samples": len(records),
        "max_sequence_length": MAX_SEQUENCE_LENGTH,
        "split_ratio": {
            "train": 0.8,
            "validation": 0.1,
            "test": 0.1
        },
        "split_method": "random_sample_level",
        "label_masking": "assistant_only",
        "masked_label": -100,
        "statistics": statistics,
        "training_status": "not_trained",
        "evaluation_scope": "pipeline_smoke_test"
    }

    report_path = (
        REPORT_DIR / "preprocessing_report.json"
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
    print("DATASET PREPARATION COMPLETED")
    print("Dataset:", OUTPUT_DIR)
    print("Report:", report_path)
    print("=" * 60)


if __name__ == "__main__":
    prepare_dataset()