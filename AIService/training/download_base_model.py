import json
from pathlib import Path
from datetime import datetime, timezone

from huggingface_hub import snapshot_download, model_info


ROOT_DIR = Path(__file__).resolve().parents[1]

MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"

MODEL_DIR = ROOT_DIR / "models" / "generative" / "base"

REPORT_DIR = ROOT_DIR / "reports" / "generative"


def download_model():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("SMARTLIFEPLANNER BASE MODEL DOWNLOAD")
    print("=" * 60)

    print("Model:", MODEL_ID)
    print("Destination:", MODEL_DIR)

    info = model_info(MODEL_ID)
    revision = info.sha

    model_path = snapshot_download(
        repo_id=MODEL_ID,
        revision=revision,
        local_dir=str(MODEL_DIR),
        allow_patterns=[
            "*.json",
            "*.safetensors",
            "*.txt",
            "*.model",
            "*.tiktoken",
            "*.jinja",
            "LICENSE*",
            "README.md"
        ]
    )

    metadata = {
        "project": "SmartLifePlanner",
        "base_model": MODEL_ID,
        "revision": revision,
        "model_path": str(model_path),
        "downloaded_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "training_status": "not_fine_tuned"
    }

    metadata_path = REPORT_DIR / "base_model_info.json"

    metadata_path.write_text(
        json.dumps(
            metadata,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("Model saved:", model_path)
    print("Metadata saved:", metadata_path)

    print("=" * 60)
    print("BASE MODEL DOWNLOAD COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    download_model()