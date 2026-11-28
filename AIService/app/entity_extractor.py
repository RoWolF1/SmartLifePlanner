
from pathlib import Path
from functools import lru_cache
import re

import spacy


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_DIR = BASE_DIR / "models/ner"


@lru_cache(maxsize=1)
def load_ner_model():

    if not (MODEL_DIR / "config.cfg").exists():

        raise FileNotFoundError(
            "NER model chưa được huấn luyện"
        )

    return spacy.load(MODEL_DIR)


def normalize_quantity(value):

    value = value.replace(",", ".")

    try:
        return float(value)

    except ValueError:
        return None


def normalize_unit(unit):

    mapping = {
        "gram": "g",
        "gam": "g",
        "kilogram": "kg",
        "lít": "l",
        "lit": "l",
        "mililit": "ml"
    }

    unit = unit.lower().strip()

    return mapping.get(unit, unit)


def extract_entities(message: str):

    if not message.strip():
        raise ValueError("Message không được để trống")

    nlp = load_ner_model()

    doc = nlp(message)

    entities = []

    foods = []

    times = []

    goals = []

    pending_quantity = None

    pending_unit = None

    pending_end = None

    for ent in doc.ents:

        entities.append({
            "text": ent.text,
            "label": ent.label_,
            "start": ent.start_char,
            "end": ent.end_char
        })

        if pending_end is not None:

            gap = message[
                pending_end:ent.start_char
            ]

            if gap.strip():

                pending_quantity = None
                pending_unit = None
                pending_end = None

        if ent.label_ == "QUANTITY":

            pending_quantity = normalize_quantity(
                ent.text
            )

            pending_unit = None

            pending_end = ent.end_char

        elif ent.label_ == "UNIT":

            if pending_quantity is not None:

                pending_unit = normalize_unit(
                    ent.text
                )

                pending_end = ent.end_char

        elif ent.label_ == "FOOD":

            foods.append({
                "food_name": ent.text,
                "quantity": pending_quantity,
                "unit": pending_unit
            })

            pending_quantity = None

            pending_unit = None

            pending_end = None

        elif ent.label_ == "TIME":

            times.append(ent.text)

            pending_quantity = None
            pending_unit = None
            pending_end = None

        elif ent.label_ == "GOAL":

            goals.append(ent.text)

            pending_quantity = None
            pending_unit = None
            pending_end = None

    return {
        "message": message,
        "entities": entities,
        "foods": foods,
        "times": times,
        "goals": goals,
        "model_version": "ner-v1.0"
    }
