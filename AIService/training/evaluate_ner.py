
import json

from app.entity_extractor import extract_entities


TEST_CASES = [

    (
        "Sáng nay tôi ăn 100g thịt bò",
        [
            ("Sáng nay", "TIME"),
            ("100", "QUANTITY"),
            ("g", "UNIT"),
            ("thịt bò", "FOOD")
        ]
    ),

    (
        "Tôi muốn ăn 2 quả chuối để tăng cân",
        [
            ("2", "QUANTITY"),
            ("quả", "UNIT"),
            ("chuối", "FOOD"),
            ("tăng cân", "GOAL")
        ]
    ),

    (
        "Tối nay ăn 150g cá hồi và 1 bát cơm",
        [
            ("Tối nay", "TIME"),
            ("150", "QUANTITY"),
            ("g", "UNIT"),
            ("cá hồi", "FOOD"),
            ("1", "QUANTITY"),
            ("bát", "UNIT"),
            ("cơm", "FOOD")
        ]
    ),

    (
        "Ngày mai tôi muốn giảm mỡ",
        [
            ("Ngày mai", "TIME"),
            ("giảm mỡ", "GOAL")
        ]
    ),

    (
        "Xin chào bạn",
        []
    )
]


def evaluate():

    true_positive = 0

    false_positive = 0

    false_negative = 0

    for message, expected in TEST_CASES:

        result = extract_entities(message)

        predicted = {
            (entity["text"], entity["label"])
            for entity in result["entities"]
        }

        expected = set(expected)

        true_positive += len(
            predicted & expected
        )

        false_positive += len(
            predicted - expected
        )

        false_negative += len(
            expected - predicted
        )

        print("=" * 50)

        print(f"Question: {message}")

        print(f"Expected: {expected}")

        print(f"Predicted: {predicted}")

        print(
            json.dumps(
                result["foods"],
                ensure_ascii=False,
                indent=2
            )
        )

    precision = true_positive / max(
        true_positive + false_positive,
        1
    )

    recall = true_positive / max(
        true_positive + false_negative,
        1
    )

    f1 = (
        2 * precision * recall /
        (precision + recall)
        if precision + recall > 0
        else 0
    )

    print("=" * 50)

    print(f"Precision: {precision:.2%}")

    print(f"Recall: {recall:.2%}")

    print(f"F1 Score: {f1:.2%}")


if __name__ == "__main__":
    evaluate()
