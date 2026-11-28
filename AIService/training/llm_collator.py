import torch


class LLMDataCollator:

    def __init__(self, tokenizer):

        self.tokenizer = tokenizer

        self.pad_token_id = (
            tokenizer.pad_token_id
        )

        if self.pad_token_id is None:

            raise ValueError(
                "Tokenizer has no pad token"
            )

    def __call__(self, features):

        max_length = max(
            len(item["input_ids"])
            for item in features
        )

        # Round length to a multiple of 8
        max_length = (
            (max_length + 7) // 8
        ) * 8

        input_ids = []
        attention_masks = []
        labels = []

        for item in features:

            padding_length = (
                max_length
                - len(item["input_ids"])
            )

            input_ids.append(
                item["input_ids"]
                + [self.pad_token_id]
                * padding_length
            )

            attention_masks.append(
                item["attention_mask"]
                + [0] * padding_length
            )

            labels.append(
                item["labels"]
                + [-100] * padding_length
            )

        return {
            "input_ids": torch.tensor(
                input_ids,
                dtype=torch.long
            ),
            "attention_mask": torch.tensor(
                attention_masks,
                dtype=torch.long
            ),
            "labels": torch.tensor(
                labels,
                dtype=torch.long
            )
        }