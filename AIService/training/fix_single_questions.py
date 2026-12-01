import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DIR = ROOT / "data/benchmark/intent_independent/final/questions"


def flatten(data):
    if isinstance(data, list):
        result = []

        for item in data:
            result.extend(flatten(item))

        return result

    if isinstance(data, dict):
        if "sample_id" in data and "text" in data:
            return [data]

        if "value" in data:
            return flatten(data["value"])

    raise ValueError("Invalid JSON structure")


def load_file(filename):
    path = DIR / filename

    with open(path, encoding="utf-8-sig") as f:
        return flatten(json.load(f))


old = load_file("single_questions_backup.json")
new = load_file("single_questions_remaining.json")

print("Backup questions:", len(old))
print("New questions:", len(new))

assert len(old) == 20, "Invalid backup count"
assert len(new) == 380, "Invalid new count"

all_questions = old + new

ids = {q["sample_id"] for q in all_questions}
texts = {q["text"].strip() for q in all_questions}

empty = sum(
    not q["text"].strip()
    for q in all_questions
)

assert len(all_questions) == 400
assert len(ids) == 400
assert len(texts) == 400
assert empty == 0

output = DIR / "single_questions.json"

with open(output, "w", encoding="utf-8") as f:
    json.dump(
        all_questions,
        f,
        ensure_ascii=False,
        indent=4
    )

print("\n[PASS] Single questions repaired")
print("Total questions:", len(all_questions))
print("Unique IDs:", len(ids))
print("Unique texts:", len(texts))
print("Empty texts:", empty)
print("Output:", output)