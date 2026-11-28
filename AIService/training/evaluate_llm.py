import gc
import json
import math
import time

from datetime import datetime

from statistics import mean

import torch

from datasets import load_from_disk

from training.llm_loader import load_base_model

from training.llm_adapter_loader import (
    load_finetuned_model,
    get_latest_adapter
)

from training.llm_collator import LLMDataCollator

from training.test_base_model import TEST_CASES

from training.llm_test_cases import NEW_TEST_CASES

from training.llm_config import (
    MODEL_ID,
    SYSTEM_PROMPT,
    MAX_NEW_TOKENS,
    PROCESSED_DATA_DIR,
    REPORT_DIR,
    RANDOM_SEED
)


def release_gpu():

    gc.collect()

    torch.cuda.empty_cache()

    torch.cuda.synchronize()


def evaluate_test_loss(
    model,
    tokenizer,
    dataset
):

    model.eval()

    collator = LLMDataCollator(tokenizer)

    total_loss = 0.0

    total_tokens = 0

    with torch.inference_mode():

        for sample in dataset:

            batch = collator([sample])

            batch = {
                key: value.to("cuda:0")
                for key, value in batch.items()
            }

            supervised_tokens = int(
                (
                    batch["labels"][:, 1:] != -100
                ).sum().item()
            )

            outputs = model(
                **batch,
                use_cache=False
            )

            loss = float(
                outputs.loss.item()
            )

            if not math.isfinite(loss):

                raise RuntimeError(
                    "Non-finite test loss"
                )

            total_loss += (
                loss * supervised_tokens
            )

            total_tokens += supervised_tokens

            del outputs
            del batch

    if total_tokens == 0:

        raise RuntimeError(
            "No supervised test tokens"
        )

    test_loss = (
        total_loss / total_tokens
    )

    return {
        "test_samples": len(dataset),

        "supervised_tokens": total_tokens,

        "test_loss": test_loss,

        "perplexity": (
            math.exp(test_loss)
            if test_loss < 50
            else None
        )
    }


def generate_response(
    model,
    tokenizer,
    question
):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": question
        }
    ]

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        add_special_tokens=False
    ).to("cuda:0")

    input_length = (
        inputs["input_ids"].shape[1]
    )

    torch.cuda.synchronize()

    torch.cuda.reset_peak_memory_stats()

    start = time.perf_counter()

    with torch.inference_mode():

        outputs = model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            use_cache=True,
            pad_token_id=tokenizer.pad_token_id
        )

    torch.cuda.synchronize()

    elapsed = (
        time.perf_counter() - start
    )

    generated_ids = (
        outputs[0][input_length:]
    )

    generated_tokens = len(
        generated_ids
    )

    response = tokenizer.decode(
        generated_ids,
        skip_special_tokens=True
    ).strip()

    peak_vram = (
        torch.cuda.max_memory_allocated()
        / 1024**3
    )

    eos_ids = (
        model.generation_config.eos_token_id
    )

    if isinstance(eos_ids, int):

        eos_ids = [eos_ids]

    eos_ids = eos_ids or []

    ended_with_eos = (
        generated_tokens > 0
        and generated_ids[-1].item() in eos_ids
    )

    return {
        "response": response,

        "generated_tokens": generated_tokens,

        "generation_seconds": round(
            elapsed, 4
        ),

        "tokens_per_second": round(
            generated_tokens / elapsed, 2
        ),

        "peak_vram_gib": round(
            peak_vram, 3
        ),

        "ended_with_eos": ended_with_eos,

        "hit_token_limit": (
            generated_tokens >= MAX_NEW_TOKENS
            and not ended_with_eos
        )
    }


def evaluate_generation(
    model,
    tokenizer,
    cases
):

    results = []

    print("Running GPU warm-up...")

    generate_response(
        model,
        tokenizer,
        "Xin chào."
    )

    for case in cases:

        print("-" * 60)

        print("Test ID:", case["id"])

        print(
            "Category:",
            case["category"]
        )

        print(
            "Question:",
            case["question"]
        )

        result = generate_response(
            model,
            tokenizer,
            case["question"]
        )

        record = {
            **case,
            **result
        }

        results.append(record)

        print(
            "Response:",
            result["response"]
        )

        print(
            "Generation time:",
            result["generation_seconds"]
        )

        print(
            "Tokens/s:",
            result["tokens_per_second"]
        )

        print(
            "Peak VRAM:",
            result["peak_vram_gib"]
        )

        print(
            "Hit token limit:",
            result["hit_token_limit"]
        )

    return {
        "test_count": len(results),

        "average_generation_seconds": round(
            mean(
                item["generation_seconds"]
                for item in results
            ),
            4
        ),

        "average_tokens_per_second": round(
            mean(
                item["tokens_per_second"]
                for item in results
            ),
            2
        ),

        "max_peak_vram_gib": max(
            item["peak_vram_gib"]
            for item in results
        ),

        "token_limit_count": sum(
            item["hit_token_limit"]
            for item in results
        ),

        "results": results
    }


def evaluate_model(
    model,
    tokenizer,
    dataset,
    cases
):

    print("Evaluating test loss...")

    loss_metrics = evaluate_test_loss(
        model,
        tokenizer,
        dataset
    )

    print(
        "Test loss:",
        loss_metrics["test_loss"]
    )

    print(
        "Perplexity:",
        loss_metrics["perplexity"]
    )

    generation_metrics = evaluate_generation(
        model,
        tokenizer,
        cases
    )

    return {
        **loss_metrics,
        **generation_metrics
    }


def improvement_percentage(
    before,
    after
):

    if before is None or after is None:

        return None

    if before == 0:

        return None

    return round(
        (before - after) / before * 100,
        4
    )


def run_evaluation():

    if not torch.cuda.is_available():

        raise RuntimeError(
            "CUDA is unavailable"
        )

    torch.manual_seed(RANDOM_SEED)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    dataset = load_from_disk(
        str(
            PROCESSED_DATA_DIR
            / "tokenized_dataset"
        )
    )

    test_dataset = dataset["test"]

    cases = (
        TEST_CASES + NEW_TEST_CASES
    )

    adapter_path = get_latest_adapter()

    print("=" * 60)
    print("SMARTLIFEPLANNER LLM EVALUATION")
    print("=" * 60)

    print("Model:", MODEL_ID)

    print("Adapter:", adapter_path)

    print(
        "Test dataset:",
        len(test_dataset)
    )

    print(
        "Generation test cases:",
        len(cases)
    )

    print("=" * 60)
    print("EVALUATING BASE MODEL")
    print("=" * 60)

    base_model, tokenizer = load_base_model()

    base_model.config.use_cache = True

    base_results = evaluate_model(
        base_model,
        tokenizer,
        test_dataset,
        cases
    )

    del base_model
    del tokenizer

    release_gpu()

    print("=" * 60)
    print("EVALUATING FINE-TUNED MODEL")
    print("=" * 60)

    model, tokenizer = load_finetuned_model()

    finetuned_results = evaluate_model(
        model,
        tokenizer,
        test_dataset,
        cases
    )

    del model
    del tokenizer

    release_gpu()

    comparison = {
        "test_loss_reduction_percent":
            improvement_percentage(
                base_results["test_loss"],
                finetuned_results["test_loss"]
            ),

        "perplexity_reduction_percent":
            improvement_percentage(
                base_results["perplexity"],
                finetuned_results["perplexity"]
            )
    }

    report = {
        "project": "SmartLifePlanner",

        "base_model": MODEL_ID,

        "adapter_path": str(adapter_path),

        "model_version": "slp-generative-v0.1",

        "evaluated_at": (
            datetime.now().isoformat()
        ),

        "dataset_source": "synthetic",

        "evaluation_scope": "pilot_fine_tuning",

        "random_seed": RANDOM_SEED,

        "test_loss_method": (
            "supervised_token_weighted"
        ),

        "generation_config": {
            "max_new_tokens": MAX_NEW_TOKENS,
            "do_sample": False,
            "warmup": True
        },

        "base_model_results": base_results,

        "finetuned_model_results":
            finetuned_results,

        "comparison": comparison,

        "response_quality_status":
            "pending_manual_review",

        "limitations": [
            "Small synthetic dataset",
            "Shared template families across splits",
            "No health safety samples in training",
            "Not clinically validated"
        ]
    }

    report_path = (
        REPORT_DIR
        / "finetuned_evaluation.json"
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
    print("EVALUATION SUMMARY")
    print("=" * 60)

    print(
        "Base test loss:",
        base_results["test_loss"]
    )

    print(
        "Fine-tuned test loss:",
        finetuned_results["test_loss"]
    )

    print(
        "Base perplexity:",
        base_results["perplexity"]
    )

    print(
        "Fine-tuned perplexity:",
        finetuned_results["perplexity"]
    )

    print(
        "Loss reduction (%):",
        comparison["test_loss_reduction_percent"]
    )

    print(
        "Perplexity reduction (%):",
        comparison["perplexity_reduction_percent"]
    )

    print(
        "Base average tokens/s:",
        base_results["average_tokens_per_second"]
    )

    print(
        "Fine-tuned average tokens/s:",
        finetuned_results["average_tokens_per_second"]
    )

    print("Report:", report_path)

    print("=" * 60)
    print("LLM EVALUATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    run_evaluation()