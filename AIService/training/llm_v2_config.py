from training.llm_config import *
from training.llm_config import (
    ROOT_DIR,
    SYSTEM_PROMPT
)

DATASET_VERSION = "slp-dataset-v0.2"

MODEL_VERSION = "slp-generative-v0.2"

RANDOM_SEED = 42

RAW_DATA_DIR = (
    ROOT_DIR / "data/raw/generative/v0.2"
)

PROCESSED_DATA_DIR = (
    ROOT_DIR / "data/processed/generative/v0.2"
)

REPORT_DIR = (
    ROOT_DIR / "reports/generative/v0.2"
)

ADAPTER_DIR = (
    ROOT_DIR / "models/generative/adapter/v0.2"
)

CHECKPOINT_DIR = (
    ROOT_DIR / "checkpoints/generative/v0.2"
)

OUTPUT_DIR = (
    ROOT_DIR / "outputs/generative/v0.2"
)

CATEGORY_TARGETS = {
    "calorie_tracking": 250,
    "meal_recommendation": 300,
    "water_sleep_tracking": 150,
    "progress_analysis": 200,
    "missing_data": 100,
    "health_safety": 100,
    "nutrition_advice": 300,
    "daily_planning": 250,
    "body_metrics": 200,
    "activity_tracking": 150
}

TOTAL_SAMPLES = sum(
    CATEGORY_TARGETS.values()
)