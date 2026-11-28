
from pathlib import Path
import json
import re
import random

import spacy
from spacy.tokens import DocBin
from spacy.util import compile_infix_regex


BASE_DIR = Path(__file__).resolve().parent.parent

RAW_PATH = BASE_DIR / "data/raw/entities.json"

OUTPUT_DIR = BASE_DIR / "data/processed"




def create_nlp():

    nlp = spacy.blank("xx")

    infixes = list(nlp.Defaults.infixes)

    infixes.append(
        r"(?<=[0-9])(?=[A-Za-z])"
    )

    nlp.tokenizer.infix_finditer = (
        compile_infix_regex(infixes).finditer
    )

    return nlp



def convert_sample(nlp, sample):

    text = sample["text"]

    doc = nlp.make_doc(text)

    spans = []

    cursor = 0

    for entity_text, label in sample["entities"]:

        start = text.find(entity_text, cursor)

        if start == -1:
            raise ValueError(
                f"Không tìm thấy '{entity_text}' trong '{text}'"
            )

        end = start + len(entity_text)

        span = doc.char_span(
            start,
            end,
            label=label,
            alignment_mode="strict"
        )

        if span is None:
            raise ValueError(
                f"Lỗi căn chỉnh token: {entity_text} | {text}"
            )

        spans.append(span)

        cursor = end

    doc.ents = spans

    return doc


def save_dataset(nlp, samples, output_path):

    doc_bin = DocBin()

    for sample in samples:

        doc = convert_sample(nlp, sample)

        doc_bin.add(doc)

    doc_bin.to_disk(output_path)


def prepare_data():

    with open(
        RAW_PATH,
        "r",
        encoding="utf-8"
    ) as f:

        samples = json.load(f)

    nlp = create_nlp()

    # Kiểm tra toàn bộ dữ liệu trước khi chia
    for sample in samples:
        convert_sample(nlp, sample)

    random.Random(42).shuffle(samples)

    split_index = int(len(samples) * 0.8)

    train_samples = samples[:split_index]

    test_samples = samples[split_index:]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    save_dataset(
        nlp,
        train_samples,
        OUTPUT_DIR / "ner_train.spacy"
    )

    save_dataset(
        nlp,
        test_samples,
        OUTPUT_DIR / "ner_test.spacy"
    )

    print("=" * 50)
    print("NER DATA PREPARATION COMPLETED")
    print(f"Total samples: {len(samples)}")
    print(f"Training samples: {len(train_samples)}")
    print(f"Testing samples: {len(test_samples)}")
    print("=" * 50)


if __name__ == "__main__":
    prepare_data()
