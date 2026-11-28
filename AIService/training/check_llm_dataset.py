from datasets import load_from_disk
from transformers import AutoTokenizer

from training.llm_config import (
    BASE_MODEL_DIR,
    PROCESSED_DATA_DIR,
    MAX_SEQUENCE_LENGTH
)


def check_dataset():

    dataset_path = (
        PROCESSED_DATA_DIR / "tokenized_dataset"
    )

    dataset = load_from_disk(
        str(dataset_path)
    )

    tokenizer = AutoTokenizer.from_pretrained(
        str(BASE_MODEL_DIR),
        local_files_only=True
    )

    print("=" * 60)
    print("SMARTLIFEPLANNER DATASET VALIDATION")
    print("=" * 60)

    total_samples = 0

    for split_name, split in dataset.items():

        for sample in split:

            input_ids = sample["input_ids"]
            labels = sample["labels"]
            mask = sample["attention_mask"]

            assert len(input_ids) == len(labels)
            assert len(input_ids) == len(mask)

            assert len(input_ids) <= MAX_SEQUENCE_LENGTH

            assert all(
                value == 1
                for value in mask
            )

            assert any(
                label == -100
                for label in labels
            )

            assert any(
                label != -100
                for label in labels
            )

            assert all(
                label == -100 or label == token
                for token, label in zip(
                    input_ids,
                    labels
                )
            )

            first_answer = next(
                i for i, label in enumerate(labels)
                if label != -100
            )

            assert all(
                label == -100
                for label in labels[:first_answer]
            )

            assert all(
                label != -100
                for label in labels[first_answer:]
            )

        total_samples += len(split)

        print(
            f"{split_name}: "
            f"{len(split)} samples - PASSED"
        )

    sample = dataset["train"][0]

    answer_ids = [
        label
        for label in sample["labels"]
        if label != -100
    ]

    print("-" * 60)
    print("FULL CONVERSATION:")

    print(
        tokenizer.decode(
            sample["input_ids"],
            skip_special_tokens=False
        )
    )

    print("-" * 60)
    print("SUPERVISED ANSWER:")

    print(
        tokenizer.decode(
            answer_ids,
            skip_special_tokens=True
        )
    )

    print("-" * 60)
    print("Total samples:", total_samples)

    print("=" * 60)
    print("DATASET VALIDATION PASSED")
    print("=" * 60)


if __name__ == "__main__":
    check_dataset()