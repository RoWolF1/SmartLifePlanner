from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"

BASE_MODEL_DIR = ROOT_DIR / "models/generative/base"

ADAPTER_DIR = ROOT_DIR / "models/generative/adapter"

RAW_DATA_DIR = ROOT_DIR / "data/raw/generative"

PROCESSED_DATA_DIR = ROOT_DIR / "data/processed/generative"

CHECKPOINT_DIR = ROOT_DIR / "checkpoints/generative"

OUTPUT_DIR = ROOT_DIR / "outputs/generative"

REPORT_DIR = ROOT_DIR / "reports/generative"

RANDOM_SEED = 42

MAX_SEQUENCE_LENGTH = 1024

MAX_NEW_TOKENS = 256

SYSTEM_PROMPT = (
    "Bạn là trợ lý AI của SmartLifePlanner. "
    "Bạn hỗ trợ người dùng quản lý dinh dưỡng, "
    "vận động, giấc ngủ và kế hoạch sinh hoạt. "
    "Hãy trả lời bằng tiếng Việt, rõ ràng và dễ hiểu. "
    "Không tự bịa số liệu sức khỏe. "
    "Nếu thiếu dữ liệu, hãy nói rõ. "
    "Không đưa ra chẩn đoán bệnh hoặc kê đơn thuốc."
)