import csv
import gc
import json
import re
import time
import unicodedata
from pathlib import Path

import torch
from peft import PeftModel

from training.llm_loader import load_base_model


ROOT = Path(__file__).resolve().parents[1]

TEST_FILE = (
    ROOT / "data/processed/generative/v0.2/test.jsonl"
)

REPORT_DIR = ROOT / "reports/generative/v0.2"

MODELS = {
    "base": None,

    "v0.1": ROOT / (
        "models/generative/adapter/"
        "train_20261126_050200_558513"
    ),

    "v0.2": ROOT / (
        "models/generative/adapter/v0.2/"
        "train_20261126_061545_275501"
    ),
}

MAX_NEW_TOKENS = 256


def normalize(text):
    text = unicodedata.normalize("NFC", text)
    text = text.casefold().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def load_dataset():
    with open(TEST_FILE, "r", encoding="utf-8") as f:
        samples = [
            json.loads(line)
            for line in f
            if line.strip()
        ]

    assert len(samples) == 400

    return samples


def load_model(adapter_path):
    first, second = load_base_model()

    if hasattr(first, "generate"):
        model, tokenizer = first, second
    else:
        tokenizer, model = first, second

    if adapter_path is not None:
        model = PeftModel.from_pretrained(
            model,
            str(adapter_path)
        )

    model.eval()
    model.config.use_cache = True

    return model, tokenizer


def generate_answer(model, tokenizer, messages):
    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        add_special_tokens=False
    ).to(model.device)

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id
        )

    new_tokens = outputs[
        0, inputs["input_ids"].shape[1]:
    ]

    return tokenizer.decode(
        new_tokens,
        skip_special_tokens=True
    ).strip()


def evaluate_token_accuracy(
    model, tokenizer, messages
):
    prompt_ids = tokenizer.apply_chat_template(
        messages[:-1],
        tokenize=True,
        add_generation_prompt=True
    )

    full_ids = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=False
    )

    assert full_ids[:len(prompt_ids)] == prompt_ids

    input_ids = torch.tensor(
        [full_ids],
        device=model.device
    )

    with torch.inference_mode():
        outputs = model(
            input_ids=input_ids,
            use_cache=False
        )

    start = len(prompt_ids)

    predictions = outputs.logits[
        0, start - 1:-1
    ].argmax(dim=-1)

    targets = input_ids[0, start:]

    correct = (
        predictions == targets
    ).sum().item()

    total = targets.numel()

    return correct, total


def evaluate_model(name, adapter_path, samples):
    print(f"\n===== EVALUATING {name} =====")

    model, tokenizer = load_model(adapter_path)

    exact_correct = 0
    token_correct = 0
    token_total = 0

    start_time = time.perf_counter()

    csv_path = REPORT_DIR / f"accuracy_{name}.csv"

    fields = [
        "id",
        "category",
        "question",
        "expected_answer",
        "generated_answer",
        "exact_match",
        "content_correct",
        "review_note"
    ]

    with open(
        csv_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()

        for index, sample in enumerate(samples, 1):
            messages = sample["messages"]

            question = messages[-2]["content"]
            expected = messages[-1]["content"]

            answer = generate_answer(
                model,
                tokenizer,
                messages[:-1]
            )

            exact_match = int(
                normalize(answer)
                == normalize(expected)
            )

            correct, total = evaluate_token_accuracy(
                model,
                tokenizer,
                messages
            )

            exact_correct += exact_match
            token_correct += correct
            token_total += total

            writer.writerow({
                "id": sample["id"],
                "category": sample["category"],
                "question": question,
                "expected_answer": expected,
                "generated_answer": answer,
                "exact_match": exact_match,
                "content_correct": "",
                "review_note": ""
            })

            f.flush()

            print(
                f"[{name}] {index}/400 | "
                f"Exact Match: "
                f"{exact_correct / index * 100:.2f}% | "
                f"Token Accuracy: "
                f"{token_correct / token_total * 100:.2f}%",
                flush=True
            )

    result = {
        "model": name,
        "total_questions": len(samples),
        "exact_correct": exact_correct,
        "exact_incorrect": len(samples) - exact_correct,
        "exact_match_accuracy": round(
            exact_correct / len(samples) * 100, 4
        ),
        "correct_tokens": token_correct,
        "total_tokens": token_total,
        "token_accuracy": round(
            token_correct / token_total * 100, 4
        ),
        "content_accuracy": None,
        "evaluation_seconds": round(
            time.perf_counter() - start_time, 2
        )
    }

    print(json.dumps(
        result,
        ensure_ascii=False,
        indent=4
    ))

    del model
    del tokenizer

    gc.collect()
    torch.cuda.empty_cache()

    return result


def main():
    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    samples = load_dataset()
    results = {}

    for name, adapter_path in MODELS.items():
        results[name] = evaluate_model(
            name,
            adapter_path,
            samples
        )

        with open(
            REPORT_DIR / "accuracy_report.json",
            "w",
            encoding="utf-8"
        ) as f:
            json.dump(
                results,
                f,
                ensure_ascii=False,
                indent=4
            )

    print("\n===== FINAL RESULTS =====")

    for name, result in results.items():
        print(
            f"{name}: "
            f"Exact Match = "
            f"{result['exact_match_accuracy']}% | "
            f"Token Accuracy = "
            f"{result['token_accuracy']}%"
        )


if __name__ == "__main__":
    main()