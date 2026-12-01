import re
from pathlib import Path
from functools import lru_cache

import joblib
import numpy as np

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents
)


ROOT = Path(__file__).resolve().parents[2]

BASE_MODEL_PATH = (
    ROOT / "models/intent_v22/model.joblib"
)

CALIBRATED_MODEL_PATH = (
    ROOT / "models/intent_calibrated/model.joblib"
)

ROUTER_VERSION = "hybrid-intent-v1.1-dev"


# ==========================================
# 1. DOMAIN KNOWLEDGE
# ==========================================

DOMAIN_TERMS = (
    "calo", "calorie", "kcal", "nang luong",
    "bmi", "bmr", "tdee",
    "can nang", "so can", "giam can", "tang can",
    "dinh duong", "protein", "chat dam",
    "chat beo", "vitamin", "chat xo",
    "khoang chat", "carbohydrate",
    "an uong", "bua an", "bua sang",
    "bua trua", "bua toi", "mon an",
    "thuc pham", "thuc don",
    "uong nuoc", "luong nuoc", "nuoc da uong",
    "giac ngu", "di ngu", "thuc day",
    "ngu", "diem ngu",
    "van dong", "tap luyen", "the duc",
    "di bo", "so buoc", "buoc chan",
    "suc khoe", "sinh hoat",
    "thoi quen", "tien do",
    "thit", "com", "rau", "trai cay",
    "chuoi", "ca hoi", "thit bo"
)


OOD_TERMS = (
    "lap trinh", "thuat toan",
    "python", "java", "javascript",
    "sql", "git", "unity",
    "driver", "card do hoa",
    "may tinh", "ban phim", "may in",
    "windows", "wifi", "tcp",
    "phuong trinh", "giai thua",
    "dich van ban", "dich tieng anh",
    "tieng anh sang tieng viet",
    "powerpoint", "logo",
    "dong co dien", "lai suat",
    "ngan hang", "bo phim",
    "viet email"
)


# ==========================================
# 2. TEXT UTILITIES
# ==========================================

def contains_term(text, term):

    pattern = (
        r"(?<!\w)"
        + re.escape(term)
        + r"(?!\w)"
    )

    return bool(re.search(pattern, text))


def get_domain_terms(text):

    normalized = remove_vietnamese_accents(
        normalize_text(text)
    )

    return [
        term for term in DOMAIN_TERMS
        if contains_term(normalized, term)
    ]


def get_ood_terms(text):

    normalized = remove_vietnamese_accents(
        normalize_text(text)
    )

    return [
        term for term in OOD_TERMS
        if contains_term(normalized, term)
    ]


def split_clauses(text):

    # Giữ nguyên dấu tiếng Việt khi phân loại.

    pattern = (
        r"\s+(?:và|va|rồi|roi|"
        r"sau đó|sau do|"
        r"đồng thời|dong thoi|"
        r"cũng như|cung nhu)\s+"
        r"|[;!?]+"
    )

    parts = re.split(
        pattern,
        text,
        flags=re.IGNORECASE
    )

    return [
        part.strip(" ,.")
        for part in parts
        if part.strip(" ,.")
    ]


# ==========================================
# 3. LOAD TRAINED MODELS
# ==========================================

@lru_cache(maxsize=1)
def load_models():

    base = joblib.load(BASE_MODEL_PATH)

    calibrated = joblib.load(
        CALIBRATED_MODEL_PATH
    )

    if set(base.classes_) != set(
        calibrated.classes_
    ):
        raise ValueError(
            "Model classes do not match"
        )

    return base, calibrated


# ==========================================
# 4. INTENT PREDICTION
# ==========================================

def predict_intent(text):

    base, calibrated = load_models()

    text = normalize_text(text)

    prediction = str(
        base.predict([text])[0]
    )

    scores = np.asarray(
        base.decision_function([text])[0],
        dtype=float
    )

    probabilities = np.asarray(
        calibrated.predict_proba([text])[0],
        dtype=float
    )

    if not (
        np.isfinite(scores).all()
        and np.isfinite(probabilities).all()
    ):
        raise ValueError(
            "Invalid model output"
        )

    class_index = list(
        calibrated.classes_
    ).index(prediction)

    confidence = float(
        probabilities[class_index]
    )

    alternatives = probabilities.copy()

    alternatives[class_index] = -np.inf

    probability_margin = float(
        confidence - alternatives.max()
    )

    sorted_scores = np.sort(scores)[::-1]

    raw_margin = float(
        sorted_scores[0] - sorted_scores[1]
    )

    top_indices = np.argsort(
        probabilities
    )[::-1][:3]

    return {

        "intent": prediction,

        "confidence": confidence,

        "probability_margin":
            probability_margin,

        "raw_score":
            float(sorted_scores[0]),

        "raw_margin": raw_margin,

        "top_candidates": [

            {
                "intent": str(
                    calibrated.classes_[i]
                ),

                "probability": float(
                    probabilities[i]
                )
            }

            for i in top_indices
        ]
    }


# ==========================================
# 5. DECISION THRESHOLDS
# ==========================================

SINGLE_THRESHOLDS = {

    "confidence": 0.50,

    "probability_margin": 0.60,

    "raw_margin": 0.60,

    "raw_score": 0.10
}


# Ngưỡng thử nghiệm cho từng mệnh đề.
# Chưa được tối ưu bằng thực nghiệm.

CLAUSE_THRESHOLDS = {

    "confidence": 0.55,

    "probability_margin": 0.15,

    "raw_margin": 0.20,

    "raw_score": -0.20
}


def passes_thresholds(
    prediction,
    thresholds
):

    return all(

        prediction[key] >= value

        for key, value
        in thresholds.items()
    )


# ==========================================
# 6. MULTI-INTENT DETECTION
# ==========================================

def analyze_clauses(text):

    clauses = split_clauses(text)

    if len(clauses) < 2:
        return []

    if len(clauses) > 5:
        return []

    results = []

    for clause in clauses:

        prediction = predict_intent(clause)

        results.append({

            "text": clause,

            "domain_terms":
                get_domain_terms(clause),

            "ood_terms":
                get_ood_terms(clause),

            "accepted": passes_thresholds(
                prediction,
                CLAUSE_THRESHOLDS
            ),

            **prediction
        })

    return results


# ==========================================
# 7. STANDARD ROUTER RESPONSE
# ==========================================

def build_response(
    action,
    reason,
    intents=None,
    prediction=None,
    clauses=None
):

    intents = intents or []

    return {

        "router_version": ROUTER_VERSION,

        "action": action,

        "reason": reason,

        "intents": intents,

        "prediction": prediction,

        "clauses": clauses or [],

        "requires_clarification":
            action == "clarify",

        "requires_confirmation": any(

            item["intent"] in {
                "food_logging",
                "daily_planning"
            }

            for item in intents
        ),

        "execution_allowed": False,

        "integration_ready": False
    }


# ==========================================
# 8. HYBRID ROUTER
# ==========================================

def route_intent(message):

    if not isinstance(message, str):

        return build_response(
            "clarify",
            "invalid_input"
        )

    text = normalize_text(message)

    if not text:

        return build_response(
            "clarify",
            "empty_message"
        )

    if len(text) > 2000:

        return build_response(
            "clarify",
            "message_too_long"
        )

    domain_terms = get_domain_terms(text)

    ood_terms = get_ood_terms(text)

    # Explicit out-of-domain request.

    if ood_terms and not domain_terms:

        return build_response(
            "reject_ood",
            "out_of_domain_terms"
        )

    # Mixed domain request.

    if ood_terms and domain_terms:

        return build_response(
            "clarify",
            "mixed_domain_request"
        )

    # Missing domain context.

    if not domain_terms:

        return build_response(
            "clarify",
            "insufficient_domain_context"
        )

    prediction = predict_intent(text)

    clauses = analyze_clauses(text)

    # Detect multiple distinct intents.

    if clauses:

        accepted = [

            clause for clause in clauses

            if clause["accepted"]
            and not clause["ood_terms"]
        ]

        unique_intents = {
            clause["intent"]
            for clause in accepted
        }

        if (
            len(unique_intents) >= 2
            and len(accepted) == len(clauses)
            and all(
                clause["domain_terms"]
                for clause in clauses
            )
        ):

            intents = [

                {
                    "intent": clause["intent"],

                    "text": clause["text"],

                    "confidence":
                        clause["confidence"]
                }

                for clause in accepted
            ]

            return build_response(

                "multi_route",

                "multiple_intents_detected",

                intents=intents,

                prediction=prediction,

                clauses=clauses
            )

        # Avoid dropping a possible second request.

        return build_response(

            "clarify",

            "uncertain_clause_segmentation",

            prediction=prediction,

            clauses=clauses
        )

    # Single-intent routing.

    if passes_thresholds(
        prediction,
        SINGLE_THRESHOLDS
    ):

        return build_response(

            "route",

            "single_intent_accepted",

            intents=[{

                "intent": prediction["intent"],

                "text": text,

                "confidence":
                    prediction["confidence"]
            }],

            prediction=prediction
        )

    return build_response(

        "clarify",

        "insufficient_model_confidence",

        prediction=prediction
    )