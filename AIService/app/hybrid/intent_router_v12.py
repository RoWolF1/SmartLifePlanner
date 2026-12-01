import re
from pathlib import Path
from functools import lru_cache

import joblib
import numpy as np

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents
)

from app.hybrid.intent_router_v11 import (
    DOMAIN_TERMS as OLD_DOMAIN_TERMS,
    OOD_TERMS
)


ROOT = Path(__file__).resolve().parents[2]

BASE_MODEL_PATH = (
    ROOT / "models/intent_v22/model.joblib"
)

CALIBRATED_MODEL_PATH = (
    ROOT / "models/intent_calibrated/model.joblib"
)

ROUTER_VERSION = "hybrid-intent-v1.2-dev"


# ==========================================
# 1. EXTENDED DOMAIN KNOWLEDGE
# ==========================================

DOMAIN_TERMS = tuple(set(OLD_DOMAIN_TERMS) | {

    # Nutrition
    "calories", "carb", "carbs",
    "carbohydrate", "duong",
    "dam", "tinh bot", "dau mo",
    "chat dinh duong",
    "chuyen hoa", "chuyen hoa co ban",

    # Meals
    "mon sang", "mon trua", "mon toi",
    "an sang", "an trua", "an toi",
    "khau phan", "che bien",
    "thuc don", "an kieng",

    # Hydration
    "nuoc", "uong", "hydratation",
    "hydration", "mililit",
    "ml nuoc", "lit nuoc",

    # Sleep
    "sleep", "sleep score",
    "gio day", "tinh day",
    "thuc dayy", "len giuong",
    "thoi luong ngu",
    "chat luong ngu",

    # Weight
    "can nag", "can nang",
    "lan can", "kilogram",
    "trong luong", "kg",

    # Activity
    "hoat dong the chat",
    "buoc di", "chay bo",
    "tap gym", "the thao",

    # Lifestyle analysis
    "nhat ky", "lich sinh hoat",
    "lich su suc khoe",
    "muc tieu suc khoe",
    "thoi quen sinh hoat"
})


# ==========================================
# 2. REQUEST STRUCTURE
# ==========================================

REQUEST_START_PATTERN = re.compile(

    r"^(?:"
    r"hay\s+|"
    r"giup\s+(?:toi|minh)\s+|"
    r"toi\s+muon\s+|"
    r"minh\s+muon\s+"
    r")*"
    r"(?:"
    r"xem|kiem tra|tinh|"
    r"cho biet|giai thich|"
    r"phan tich|so sanh|"
    r"du bao|du doan|"
    r"goi y|chon|"
    r"lap lich|len lich|"
    r"ghi|luu|cap nhat|"
    r"thong ke|danh gia|"
    r"tu van|kiem dem|"
    r"predict|check"
    r")\b"
)


QUESTION_PATTERN = re.compile(

    r"\b(?:"
    r"bao nhieu|may gio|"
    r"may tieng|may phut|"
    r"may lit|may ml|"
    r"the nao|khi nao|"
    r"luc nao|la gi|"
    r"nhu the nao"
    r")\b"
)


CONTEXT_PREFIX_PATTERN = re.compile(

    r"^(?:"
    r"neu|dua vao|"
    r"voi|su dung|"
    r"theo du lieu|"
    r"trong lan ghi nhan|"
    r"sau khi|tu du lieu"
    r")\b"
)


CONNECTOR_PATTERN = re.compile(

    r"\s+(?:"
    r"và|va|rồi|roi|"
    r"sau đó|sau do|"
    r"đồng thời|dong thoi|"
    r"cũng như|cung nhu"
    r")\s+"
    r"|[;!?]+",

    flags=re.IGNORECASE
)


# ==========================================
# 3. TEXT NORMALIZATION
# ==========================================

def plain_text(text):

    return remove_vietnamese_accents(
        normalize_text(text)
    )


def contains_term(text, term):

    return bool(re.search(

        r"(?<!\w)"
        + re.escape(term)
        + r"(?!\w)",

        text
    ))


def get_domain_terms(text):

    normalized = plain_text(text)

    return sorted([

        term for term in DOMAIN_TERMS

        if contains_term(
            normalized,
            term
        )
    ])


def get_ood_terms(text):

    normalized = plain_text(text)

    return [

        term for term in OOD_TERMS

        if contains_term(
            normalized,
            term
        )
    ]


def has_request_start(text):

    return bool(
        REQUEST_START_PATTERN.search(
            plain_text(text)
        )
    )


def has_question(text):

    return bool(
        QUESTION_PATTERN.search(
            plain_text(text)
        )
    )


def is_context_prefix(text):

    return bool(
        CONTEXT_PREFIX_PATTERN.search(
            plain_text(text)
        )
    )


# ==========================================
# 4. CONTEXT-AWARE SEGMENTATION
# ==========================================

def split_clauses(text):

    text = normalize_text(text)

    parts = []

    current = ""

    last_position = 0

    for match in CONNECTOR_PATTERN.finditer(text):

        left = text[
            last_position:match.start()
        ].strip()

        connector = match.group()

        current = (
            current + " " + left
        ).strip()

        remaining = text[
            match.end():
        ].strip()

        last_position = match.end()

        if not remaining:

            continue

        if not current:

            continue

        # Avoid splitting contextual input
        # into an independent request.

        contextual = (
            is_context_prefix(current)
            and not has_question(current)
        )

        # Only split when the next clause
        # expresses a separate request.

        independent_request = (

            has_request_start(remaining)

            or (

                has_question(current)

                and has_question(remaining)
            )
        )

        punctuation_boundary = (
            connector.strip() in {
                ";", "?", "!"
            }
        )

        if (
            not contextual
            and (
                independent_request
                or punctuation_boundary
            )
        ):

            parts.append(current)

            current = ""

        else:

            current += " " + connector.strip()

    tail = text[last_position:].strip()

    current = (
        current + " " + tail
    ).strip(" ,.;!?")

    if current:

        parts.append(current)

    return [

        part.strip(" ,.;!?")

        for part in parts

        if part.strip(" ,.;!?")
    ]


# ==========================================
# 5. LOAD TRAINED MODELS
# ==========================================

@lru_cache(maxsize=1)
def load_models():

    base = joblib.load(
        BASE_MODEL_PATH
    )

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
# 6. CALIBRATED INTENT PREDICTION
# ==========================================

def predict_intent(text):

    base, calibrated = load_models()

    text = normalize_text(text)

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

        and np.isfinite(
            probabilities
        ).all()
    ):

        raise ValueError(
            "Invalid model output"
        )

    ranked = np.argsort(
        probabilities
    )[::-1]

    top_index = int(ranked[0])

    second_index = int(ranked[1])

    prediction = str(
        calibrated.classes_[top_index]
    )

    base_prediction = str(
        base.classes_[np.argmax(scores)]
    )

    confidence = float(
        probabilities[top_index]
    )

    probability_margin = float(

        probabilities[top_index]

        - probabilities[second_index]
    )

    raw_index = list(
        base.classes_
    ).index(prediction)

    raw_score = float(
        scores[raw_index]
    )

    alternatives = np.delete(
        scores,
        raw_index
    )

    raw_margin = float(

        raw_score - alternatives.max()
    )

    return {

        "intent": prediction,

        "base_intent": base_prediction,

        "model_agreement":
            prediction == base_prediction,

        "confidence": confidence,

        "probability_margin":
            probability_margin,

        "raw_score": raw_score,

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

            for i in ranked[:3]
        ]
    }


# ==========================================
# 7. EXPERIMENTAL THRESHOLDS
# ==========================================

SINGLE_THRESHOLDS = {

    "confidence": 0.55,

    "probability_margin": 0.20,

    "raw_margin": 0.10,

    "raw_score": -0.30
}


CLAUSE_THRESHOLDS = {

    "confidence": 0.50,

    "probability_margin": 0.05,

    "raw_margin": 0.10,

    "raw_score": -0.25
}


DISAGREEMENT_THRESHOLDS = {

    "confidence": 0.85,

    "probability_margin": 0.65,

    "raw_margin": -0.30,

    "raw_score": -0.30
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


def accept_prediction(
    prediction,
    thresholds
):

    if not prediction[
        "model_agreement"
    ]:

        return passes_thresholds(

            prediction,

            DISAGREEMENT_THRESHOLDS
        )

    return passes_thresholds(

        prediction,

        thresholds
    )


# ==========================================
# 8. CONTEXT INHERITANCE
# ==========================================

INTENT_CONTEXT = {

    "calorie_consumed": "calorie",

    "calorie_remaining": "calorie",

    "calorie_target": "calorie",

    "water_consumed": "water",

    "water_remaining": "water",

    "weight_query": "weight",

    "weight_prediction": "weight",

    "sleep_duration": "sleep",

    "sleep_bedtime": "sleep",

    "sleep_waketime": "sleep",

    "sleep_score": "sleep"
}


def analyze_clauses(text):

    clauses = split_clauses(text)

    if len(clauses) < 2:

        return []

    results = []

    previous_context = None

    for clause in clauses:

        prediction = predict_intent(
            clause
        )

        domain_terms = get_domain_terms(
            clause
        )

        ood_terms = get_ood_terms(
            clause
        )

        context = INTENT_CONTEXT.get(
            prediction["intent"]
        )

        inherited_context = bool(

            not domain_terms

            and previous_context

            and context == previous_context
        )

        accepted = accept_prediction(

            prediction,

            CLAUSE_THRESHOLDS
        )

        domain_supported = bool(

            domain_terms

            or inherited_context
        )

        results.append({

            "text": clause,

            "domain_terms":
                domain_terms,

            "ood_terms":
                ood_terms,

            "inherited_context":
                inherited_context,

            "domain_supported":
                domain_supported,

            "accepted": (

                accepted

                and domain_supported

                and not ood_terms
            ),

            **prediction
        })

        if (
            accepted
            and domain_supported
            and not ood_terms
        ):

            previous_context = context

        else:

            previous_context = None

    return results


# ==========================================
# 9. STANDARD RESPONSE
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

        "router_version":
            ROUTER_VERSION,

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
# 10. HYBRID INTENT ROUTER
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

    # Explicit OOD detection.

    if ood_terms and not domain_terms:

        return build_response(

            "reject_ood",

            "out_of_domain_terms"
        )

    if ood_terms and domain_terms:

        return build_response(

            "clarify",

            "mixed_domain_request"
        )

    if not domain_terms:

        return build_response(

            "clarify",

            "insufficient_domain_context"
        )

    prediction = predict_intent(text)

    parts = split_clauses(text)

    if len(parts) > 5:

        return build_response(

            "clarify",

            "too_many_clauses",

            prediction=prediction
        )

    clauses = analyze_clauses(text)

    # Multi-intent routing.

    if clauses:

        accepted = [

            clause

            for clause in clauses

            if clause["accepted"]
        ]

        unique_intents = {

            clause["intent"]

            for clause in accepted
        }

        if (

            len(unique_intents) >= 2

            and len(accepted) == len(clauses)
        ):

            intents = [

                {

                    "intent": clause["intent"],

                    "text": clause["text"],

                    "confidence":
                        clause["confidence"],

                    "inherited_context":
                        clause["inherited_context"]
                }

                for clause in accepted
            ]

            return build_response(

                "multi_route",

                "context_aware_multi_intent",

                intents=intents,

                prediction=prediction,

                clauses=clauses
            )

        # Never silently discard
        # an unresolved second request.

        return build_response(

            "clarify",

            "uncertain_clause_segmentation",

            prediction=prediction,

            clauses=clauses
        )

    # Single-intent routing.

    if accept_prediction(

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