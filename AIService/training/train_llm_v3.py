import argparse
import json
import math
import time

from datetime import datetime

import torch

from datasets import load_from_disk

from transformers import (
    Trainer,
    TrainingArguments,
    TrainerCallback,
    set_seed
)

from peft import (
    LoraConfig,
    get_peft_model,
    prepare_model_for_kbit_training
)

from training.llm_loader import load_base_model

from training.llm_collator import LLMDataCollator

from training.llm_v3_config import (
    MODEL_ID,
    ADAPTER_DIR,
    PROCESSED_DATA_DIR,
    CHECKPOINT_DIR,
    OUTPUT_DIR,
    REPORT_DIR,
    RANDOM_SEED
)

from training.llm_v3_training_config import (
    LORA_RANK,
    LORA_ALPHA,
    LORA_DROPOUT,
    LORA_TARGET_MODULES,
    NUM_EPOCHS,
    LEARNING_RATE,
    TRAIN_BATCH_SIZE,
    EVAL_BATCH_SIZE,
    GRADIENT_ACCUMULATION_STEPS,
    WARMUP_RATIO,
    WEIGHT_DECAY,
    MAX_GRAD_NORM,
    LOGGING_STEPS,
    OPTIMIZER,
    LR_SCHEDULER,
    MODEL_VERSION
)


class TrainingMonitor(TrainerCallback):

    def on_log(
        self,
        args,
        state,
        control,
        logs=None,
        **kwargs
    ):

        if logs is None:
            return

        print("-" * 60)

        print("Global step:", state.global_step)

        for key, value in logs.items():

            print(f"{key}: {value}")

        if torch.cuda.is_available():

            allocated = (
                torch.cuda.memory_allocated()
                / 1024**3
            )

            reserved = (
                torch.cuda.memory_reserved()
                / 1024**3
            )

            print(
                "GPU allocated:",
                round(allocated, 3),
                "GB"
            )

            print(
                "GPU reserved:",
                round(reserved, 3),
                "GB"
            )


def train_model(smoke_test=False):

    if not torch.cuda.is_available():

        raise RuntimeError(
            "CUDA GPU is not available"
        )

    set_seed(RANDOM_SEED)

    run_name = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    if smoke_test:

        run_name = f"smoke_{run_name}"

    else:

        run_name = f"train_{run_name}"

    checkpoint_path = (
        CHECKPOINT_DIR / run_name
    )

    tensorboard_path = (
        OUTPUT_DIR / "tensorboard" / run_name
    )

    report_path = (
        REPORT_DIR / run_name
    )

    checkpoint_path.mkdir(
        parents=True,
        exist_ok=True
    )

    tensorboard_path.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 60)
    print("SMARTLIFEPLANNER QLORA TRAINING")
    print("=" * 60)

    print("Model:", MODEL_ID)

    print(
        "GPU:",
        torch.cuda.get_device_name(0)
    )

    print("Smoke test:", smoke_test)

    dataset = load_from_disk(
        str(
            PROCESSED_DATA_DIR
            / "tokenized_dataset"
        )
    )

    train_dataset = dataset["train"]

    eval_dataset = dataset["validation"]

    if smoke_test:

        train_dataset = train_dataset.select(
            range(min(16, len(train_dataset)))
        )

        eval_dataset = eval_dataset.select(
            range(min(4, len(eval_dataset)))
        )

    print("Train samples:", len(train_dataset))

    print(
        "Validation samples:",
        len(eval_dataset)
    )

    print("Loading base model...")

    model, tokenizer = load_base_model()

    tokenizer.padding_side = "right"

    model.config.use_cache = False

    print("Preparing model for QLoRA...")

    model = prepare_model_for_kbit_training(
        model,
        use_gradient_checkpointing=True,
        gradient_checkpointing_kwargs={
            "use_reentrant": False
        }
    )

    lora_config = LoraConfig(
        r=LORA_RANK,
        lora_alpha=LORA_ALPHA,
        lora_dropout=LORA_DROPOUT,
        target_modules=LORA_TARGET_MODULES,
        bias="none",
        task_type="CAUSAL_LM"
    )

    model = get_peft_model(
        model,
        lora_config
    )

    model.train()

    model.print_trainable_parameters()

    trainable_params, total_params = (
        model.get_nb_trainable_parameters()
    )

    if trainable_params <= 0:

        raise RuntimeError(
            "No trainable parameters"
        )

    collator = LLMDataCollator(
        tokenizer
    )

    training_args = TrainingArguments(
        output_dir=str(checkpoint_path),

        num_train_epochs=NUM_EPOCHS,

        max_steps=2 if smoke_test else -1,

        per_device_train_batch_size=(
            TRAIN_BATCH_SIZE
        ),

        per_device_eval_batch_size=(
            EVAL_BATCH_SIZE
        ),

        gradient_accumulation_steps=(
            GRADIENT_ACCUMULATION_STEPS
        ),

        learning_rate=LEARNING_RATE,

        warmup_ratio=WARMUP_RATIO,

        weight_decay=WEIGHT_DECAY,

        max_grad_norm=MAX_GRAD_NORM,

        optim=OPTIMIZER,

        lr_scheduler_type=LR_SCHEDULER,

        bf16=True,

        fp16=False,

        gradient_checkpointing=True,

        gradient_checkpointing_kwargs={
            "use_reentrant": False
        },

        logging_strategy="steps",

        logging_steps=LOGGING_STEPS,

        logging_first_step=True,

        eval_strategy=(
            "no" if smoke_test else "epoch"
        ),

        save_strategy=(
            "no" if smoke_test else "epoch"
        ),

        save_total_limit=2,

        load_best_model_at_end=(
            not smoke_test
        ),

        metric_for_best_model="eval_loss",

        greater_is_better=False,

        report_to=["tensorboard"],

        logging_dir=str(tensorboard_path),

        dataloader_num_workers=0,

        dataloader_pin_memory=True,

        prediction_loss_only=True,

        remove_unused_columns=False,

        seed=RANDOM_SEED,

        data_seed=RANDOM_SEED,

        save_safetensors=True
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        data_collator=collator,
        processing_class=tokenizer,
        callbacks=[TrainingMonitor()]
    )

    print("=" * 60)
    print("TRAINING STARTED")
    print("=" * 60)

    torch.cuda.empty_cache()

    torch.cuda.reset_peak_memory_stats()

    torch.cuda.synchronize()

    start_time = time.perf_counter()

    train_result = trainer.train()

    torch.cuda.synchronize()

    training_seconds = (
        time.perf_counter() - start_time
    )

    print("Evaluating validation dataset...")

    eval_metrics = trainer.evaluate()

    eval_loss = float(
        eval_metrics["eval_loss"]
    )

    train_loss = float(
        train_result.training_loss
    )

    if not math.isfinite(train_loss):

        raise RuntimeError(
            "Invalid training loss"
        )

    if not math.isfinite(eval_loss):

        raise RuntimeError(
            "Invalid validation loss"
        )

    perplexity = (
        math.exp(eval_loss)
        if eval_loss < 50
        else None
    )

    peak_allocated = round(
        torch.cuda.max_memory_allocated()
        / 1024**3,
        3
    )

    peak_reserved = round(
        torch.cuda.max_memory_reserved()
        / 1024**3,
        3
    )

    if smoke_test:

        adapter_path = (
            OUTPUT_DIR
            / "smoke_adapters"
            / run_name
        )

    else:

        adapter_path = (
            ADAPTER_DIR / run_name
        )

    adapter_path.mkdir(
        parents=True,
        exist_ok=True
    )

    model.save_pretrained(
        str(adapter_path),
        safe_serialization=True
    )

    tokenizer.save_pretrained(
        str(adapter_path)
    )

    trainer.save_state()

    report = {
        "model_version": MODEL_VERSION,

        "base_model": MODEL_ID,

        "dataset_version": (
            "slp-dataset-v0.3"
        ),

        "dataset_source": "synthetic",

        "evaluation_scope": (
            "pipeline_smoke_test"
            if smoke_test
            else "pilot_fine_tuning"
        ),

        "method": "QLoRA-SFT",

        "smoke_test": smoke_test,

        "gpu": torch.cuda.get_device_name(0),

        "quantization": "NF4",

        "compute_dtype": "BF16",

        "train_samples": len(train_dataset),

        "validation_samples": len(eval_dataset),

        "trainable_parameters": trainable_params,

        "total_parameters": total_params,

        "trainable_percentage": round(
            100 * trainable_params / total_params,
            6
        ),

        "lora_rank": LORA_RANK,

        "lora_alpha": LORA_ALPHA,

        "lora_dropout": LORA_DROPOUT,

        "learning_rate": LEARNING_RATE,

        "optimizer": OPTIMIZER,

        "epochs_completed": trainer.state.epoch,

        "global_steps": trainer.state.global_step,

        "train_loss": train_loss,

        "validation_loss": eval_loss,

        "validation_perplexity": perplexity,

        "training_seconds": round(
            training_seconds, 3
        ),

        "peak_allocated_vram_gb": peak_allocated,

        "peak_reserved_vram_gb": peak_reserved,

        "best_checkpoint": (
            trainer.state.best_model_checkpoint
        ),

        "adapter_path": str(adapter_path),

        "tensorboard_path": str(tensorboard_path),

        "train_metrics": train_result.metrics,

        "validation_metrics": eval_metrics,

        "training_history": trainer.state.log_history,

        "training_status": "completed"
    }

    metrics_path = (
        report_path / "training_metrics.json"
    )

    metrics_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("=" * 60)
    print("TRAINING COMPLETED")
    print("=" * 60)

    print("Training loss:", train_loss)

    print("Validation loss:", eval_loss)

    print("Perplexity:", perplexity)

    print(
        "Global steps:",
        trainer.state.global_step
    )

    print(
        "Training seconds:",
        round(training_seconds, 2)
    )

    print(
        "Peak allocated VRAM:",
        peak_allocated,
        "GB"
    )

    print(
        "Peak reserved VRAM:",
        peak_reserved,
        "GB"
    )

    print("Adapter:", adapter_path)

    print("Report:", metrics_path)

    print("=" * 60)

    if smoke_test:

        print("QLORA SMOKE TEST PASSED")

    else:

        print("QLORA FINE-TUNING COMPLETED")

    print("=" * 60)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--smoke-test",
        action="store_true"
    )

    args = parser.parse_args()

    train_model(
        smoke_test=args.smoke_test
    )
