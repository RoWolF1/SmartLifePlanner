import json
import hashlib

from statistics import mean

from datasets import Dataset, DatasetDict

from transformers import AutoTokenizer

from training.llm_config import (
    BASE_MODEL_DIR,
    MAX_SEQUENCE_LENGTH
)

from training.llm_v2_config import (
    PROCESSED_DATA_DIR,
    REPORT_DIR,
    DATASET_VERSION
)

from training.prepare_llm_dataset import (
    tokenize_sample
)


def prepare_dataset():

    tokenizer = AutoTokenizer.from_pretrained(
        str(BASE_MODEL_DIR),
        local_files_only=True,
        trust_remote_code=False
    )

    if tokenizer.pad_token is None:

        tokenizer.pad_token = tokenizer.eos_token

    datasets = {}

    statistics = {}

    split_report = json.loads(
        (
            REPORT_DIR / "split_report.json"
        ).read_text(encoding="utf-8")
    )

    for name in [
        "train",
        "validation",
        "test"
    ]:

        input_file = (
            PROCESSED_DATA_DIR
            / f"{name}.jsonl"
        )

        checksum = hashlib.sha256(
            input_file.read_bytes()
        ).hexdigest()

        assert checksum == (
            split_report["statistics"][name]["sha256"]
        )

        records = [
            json.loads(line)
            for line in input_file.read_text(
                encoding="utf-8"
            ).splitlines()
            if line.strip()
        ]

        tokenized_records = []

        lengths = []

        supervised_lengths = []

        for sample in records:

            result = tokenize_sample(
                sample,
                tokenizer
            )

            input_ids = result["input_ids"]

            labels = result["labels"]

            attention_mask = result["attention_mask"]

            assert (
                len(input_ids)
                == len(labels)
                == len(attention_mask)
            )

            assert (
                len(input_ids)
                <= MAX_SEQUENCE_LENGTH
            )

            assert all(
                value == 1
                for value in attention_mask
            )

            supervised_count = sum(
                label != -100
                for label in labels
            )

            assert supervised_count > 0

            assert -100 in labels

            for token, label in zip(
                input_ids,
                labels
            ):

                assert label == -100 or label == token

            first_supervised = next(
                i for i, label in enumerate(labels)
                if label != -100
            )

            assert all(
                label == -100
                for label in labels[:first_supervised]
            )

            assert all(
                label != -100
                for label in labels[first_supervised:]
            )

            tokenized_records.append(result)

            lengths.append(len(input_ids))

            supervised_lengths.append(
                supervised_count
            )

        datasets[name] = Dataset.from_list(
            tokenized_records
        )

        statistics[name] = {
            "samples": len(tokenized_records),

            "min_tokens": min(lengths),

            "max_tokens": max(lengths),

            "average_tokens": round(
                mean(lengths),
                2
            ),

            "total_tokens": sum(lengths),

            "supervised_tokens": sum(
                supervised_lengths
            ),

            "source_sha256": checksum
        }

        print("-" * 60)

        print("Split:", name)

        print("Samples:", len(tokenized_records))

        print("Min tokens:", min(lengths))

        print("Max tokens:", max(lengths))

        print(
            "Average tokens:",
            round(mean(lengths), 2)
        )

        print("Total tokens:", sum(lengths))

        print(
            "Supervised tokens:",
            sum(supervised_lengths)
        )

    dataset = DatasetDict(datasets)

    output_dir = (
        PROCESSED_DATA_DIR
        / "tokenized_dataset"
    )

    dataset.save_to_disk(
        str(output_dir)
    )

    report = {
        "dataset_version": DATASET_VERSION,

        "dataset_source": "synthetic",

        "total_samples": sum(
            len(part)
            for part in dataset.values()
        ),

        "max_sequence_length": MAX_SEQUENCE_LENGTH,

        "label_masking": "assistant_only",

        "masked_label": -100,

        "split_method": "category_group_based",

        "statistics": statistics,

        "training_status": "not_trained",

        "semantic_review_status": "pending"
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

    example = dataset["train"][0]

    supervised_ids = [
        label
        for label in example["labels"]
        if label != -100
    ]

    print("=" * 60)

    print("FULL TRAINING EXAMPLE")

    print(
        tokenizer.decode(
            example["input_ids"]
        )
    )

    print("=" * 60)

    print("SUPERVISED ANSWER")

    print(
        tokenizer.decode(
            supervised_ids
        )
    )

    print("=" * 60)

    print("Dataset:", output_dir)

    print("Report:", report_path)

    print("DATASET V0.2 PREPARATION COMPLETED")

    print("=" * 60)


if __name__ == "__main__":

    prepare_dataset()