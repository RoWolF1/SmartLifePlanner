import json
import gc
from datetime import datetime

import torch

from datasets import load_from_disk
from peft import PeftModel

from training.llm_loader import load_base_model

from training.evaluate_llm import (
    evaluate_test_loss,
    evaluate_generation
)

from training.llm_config import ROOT_DIR

from training.llm_v2_config import (
    PROCESSED_DATA_DIR,
    REPORT_DIR
)

from training.llm_v2_test_cases import V2_TEST_CASES

from training.llm_test_cases import NEW_TEST_CASES


ADAPTER_V1 = (
    ROOT_DIR
    / "models/generative/adapter"
    / "train_20261126_050200_558513"
)

ADAPTER_V2 = (
    ROOT_DIR
    / "models/generative/adapter/v0.2"
    / "train_20261126_061545_275501"
)


def release_gpu():
    gc.collect()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.synchronize()


def check_adapter(path):

    required_files = [
        "adapter_config.json",
        "adapter_model.safetensors"
    ]

    for filename in required_files:

        if not (path / filename).exists():

            raise FileNotFoundError(
                f"Missing adapter file: {path / filename}"
            )


def evaluate_single_model(
    name,
    dataset,
    adapter_path=None
):

    print("\n" + "=" * 60)
    print(f"EVALUATING: {name}")
    print("=" * 60)

    model = None
    tokenizer = None

    try:

        model, tokenizer = load_base_model()

        if adapter_path is not None:

            model = PeftModel.from_pretrained(
                model,
                str(adapter_path),
                is_trainable=False
            )

        model.config.use_cache = True
        model.eval()

        print("Evaluating test loss...")

        loss_results = evaluate_test_loss(
            model,
            tokenizer,
            dataset
        )

        print("Evaluating new test cases...")

        generation_results = evaluate_generation(
            model,
            tokenizer,
            V2_TEST_CASES
        )

        print("Evaluating regression cases...")

        regression_results = evaluate_generation(
            model,
            tokenizer,
            NEW_TEST_CASES
        )

        return {
            "model_name": name,
            "adapter_path": (
                str(adapter_path)
                if adapter_path is not None
                else None
            ),
            "test_loss_results": loss_results,
            "new_generation_results": generation_results,
            "regression_results": regression_results
        }

    finally:

        del model
        del tokenizer

        release_gpu()


def run_evaluation():

    if not torch.cuda.is_available():

        raise RuntimeError("CUDA is not available.")

    check_adapter(ADAPTER_V1)
    check_adapter(ADAPTER_V2)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    dataset = load_from_disk(
        str(
            PROCESSED_DATA_DIR
            / "tokenized_dataset"
        )
    )["test"]

    if len(dataset) != 400:

        raise ValueError(
            f"Expected 400 test samples, got {len(dataset)}"
        )

    print("=" * 60)
    print("SMARTLIFEPLANNER MODEL COMPARISON")
    print("=" * 60)

    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"Test samples: {len(dataset)}")
    print(f"New cases: {len(V2_TEST_CASES)}")
    print(f"Regression cases: {len(NEW_TEST_CASES)}")

    report = {
        "project": "SmartLifePlanner",
        "evaluated_at": datetime.now().isoformat(),
        "dataset_version": "slp-dataset-v0.2",
        "dataset_source": "synthetic",
        "test_samples": len(dataset),
        "new_test_cases": len(V2_TEST_CASES),
        "regression_cases": len(NEW_TEST_CASES),
        "evaluation_status": "running",
        "manual_review_status": "pending",
        "models": {},
        "limitations": [
            "Synthetic test dataset",
            "Possible semantic template similarity",
            "Manual response review required",
            "Regression cases are not independent tests"
        ]
    }

    report_path = (
        REPORT_DIR
        / "model_comparison.json"
    )

    model_configs = [
        (
            "base_model",
            None
        ),
        (
            "slp_generative_v0.1",
            ADAPTER_V1
        ),
        (
            "slp_generative_v0.2",
            ADAPTER_V2
        )
    ]

    for name, adapter_path in model_configs:

        result = evaluate_single_model(
            name,
            dataset,
            adapter_path
        )

        report["models"][name] = result

        with report_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                ensure_ascii=False,
                indent=4
            )

        print(f"Saved results: {name}")

    report["evaluation_status"] = "completed"

    with report_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\n" + "=" * 60)
    print("MODEL COMPARISON COMPLETED")
    print("=" * 60)

    print(f"Report: {report_path}")


if __name__ == "__main__":

    run_evaluation()