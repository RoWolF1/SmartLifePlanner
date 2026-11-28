import json

from pathlib import Path

from peft import PeftModel

from training.llm_loader import load_base_model

from training.llm_config import REPORT_DIR


def get_latest_training_report():

    reports = sorted(
        REPORT_DIR.glob(
            "train_*/training_metrics.json"
        ),
        key=lambda path: path.stat().st_mtime,
        reverse=True
    )

    for path in reports:

        report = json.loads(
            path.read_text(encoding="utf-8")
        )

        if (
            report.get("training_status") == "completed"
            and report.get("smoke_test") is False
        ):
            return report

    raise FileNotFoundError(
        "No completed training report found"
    )


def get_latest_adapter():

    report = get_latest_training_report()

    adapter_path = Path(
        report["adapter_path"]
    )

    required_files = [
        "adapter_config.json",
        "adapter_model.safetensors"
    ]

    for filename in required_files:

        if not (adapter_path / filename).exists():

            raise FileNotFoundError(
                adapter_path / filename
            )

    return adapter_path


def load_finetuned_model():

    adapter_path = get_latest_adapter()

    print("Loading fine-tuned model...")

    print("Adapter:", adapter_path)

    model, tokenizer = load_base_model()

    model = PeftModel.from_pretrained(
        model,
        str(adapter_path),
        is_trainable=False
    )

    model.config.use_cache = True

    model.eval()

    print("FINE-TUNED MODEL LOADED")

    return model, tokenizer