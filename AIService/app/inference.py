
from pathlib import Path
from functools import lru_cache
import unicodedata
import re
import joblib


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = (
    BASE_DIR / "models" / "intent" / "model.joblib"
)

CONFIDENCE_THRESHOLD = 0.45


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)

    text = text.lower().strip()

    return re.sub(r"\s+", " ", text)


@lru_cache(maxsize=1)
def load_intent_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Intent model chưa được huấn luyện"
        )

    return joblib.load(MODEL_PATH)


def predict_intent(message: str):

    message = normalize_text(message)

    if not message:
        raise ValueError("Message không được để trống")

    model = load_intent_model()

    probabilities = model.predict_proba(
        [message]
    )[0]

    classes = model.classes_

    best_index = probabilities.argmax()

    predicted_intent = str(classes[best_index])

    confidence = float(probabilities[best_index])

    final_intent = predicted_intent

    if confidence < CONFIDENCE_THRESHOLD:
        final_intent = "unknown"

    scores = {
        str(label): round(float(probability), 4)
        for label, probability in zip(
            classes,
            probabilities
        )
    }

    return {
        "intent": final_intent,
        "predicted_intent": predicted_intent,
        "confidence": round(confidence, 4),
        "scores": scores,
        "model_version": "intent-v1.0"
    }
