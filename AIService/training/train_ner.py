
from pathlib import Path
import random
import json

from spacy.tokens import DocBin
from spacy.training import Example
from spacy.util import minibatch, fix_random_seed

from training.prepare_ner_data import create_nlp


BASE_DIR = Path(__file__).resolve().parent.parent

TRAIN_PATH = BASE_DIR / "data/processed/ner_train.spacy"

TEST_PATH = BASE_DIR / "data/processed/ner_test.spacy"

MODEL_DIR = BASE_DIR / "models/ner"

EPOCHS = 50

LABELS = [
    "FOOD",
    "QUANTITY",
    "UNIT",
    "TIME",
    "GOAL"
]


def load_examples(nlp, path):

    doc_bin = DocBin().from_disk(path)

    docs = list(doc_bin.get_docs(nlp.vocab))

    return [
        Example(nlp.make_doc(doc.text), doc)
        for doc in docs
    ]


def train_ner():

    fix_random_seed(42)

    nlp = create_nlp()

    ner = nlp.add_pipe("ner")

    for label in LABELS:

        ner.add_label(label)

    train_examples = load_examples(
        nlp,
        TRAIN_PATH
    )

    test_examples = load_examples(
        nlp,
        TEST_PATH
    )

    optimizer = nlp.initialize(
        get_examples=lambda: train_examples
    )

    print("Training NER model...")

    for epoch in range(EPOCHS):

        random.shuffle(train_examples)

        losses = {}

        batches = minibatch(
            train_examples,
            size=4
        )

        for batch in batches:

            nlp.update(
                batch,
                sgd=optimizer,
                drop=0.2,
                losses=losses
            )

        print(
            f"Epoch {epoch + 1}/{EPOCHS} "
            f"| Loss: {losses.get('ner', 0):.4f}"
        )

    scores = nlp.evaluate(test_examples)

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    nlp.to_disk(MODEL_DIR)

    metrics = {
        "model_version": "ner-v1.0",
        "epochs": EPOCHS,
        "training_samples": len(train_examples),
        "testing_samples": len(test_examples),
        "precision": scores["ents_p"],
        "recall": scores["ents_r"],
        "f1_score": scores["ents_f"],
        "per_entity": scores["ents_per_type"]
    }

    with open(
        MODEL_DIR / "metrics.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            metrics,
            f,
            ensure_ascii=False,
            indent=4
        )

    print("=" * 50)
    print("NER TRAINING COMPLETED")

    print(f"Precision: {scores['ents_p']:.2%}")
    print(f"Recall: {scores['ents_r']:.2%}")
    print(f"F1 Score: {scores['ents_f']:.2%}")

    print(f"Model saved to: {MODEL_DIR}")
    print("=" * 50)


if __name__ == "__main__":
    train_ner()
