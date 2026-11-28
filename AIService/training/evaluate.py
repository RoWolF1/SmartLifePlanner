
from app.inference import predict_intent


TEST_CASES = [
    ("Chiều nay ăn món nào cho đỡ béo",
     "meal_recommendation"),

    ("Mình còn được nạp bao nhiêu kcal nữa",
     "calorie_tracking"),

    ("Chỉ số BMI hiện giờ của mình",
     "body_metrics"),

    ("Tháng vừa rồi mình giảm cân thế nào",
     "progress_analysis"),

    ("Sắp xếp lịch ngày mai giúp mình",
     "daily_planning"),

    ("Cơ thể cần bổ sung những vitamin nào",
     "nutrition_advice"),

    ("Nay mình đã đi được mấy bước",
     "activity_tracking"),

    ("Chào trợ lý của tôi",
     "general_question"),

    ("Hướng dẫn thay lốp xe ô tô",
     "unknown")
]


def evaluate():

    correct = 0

    for message, expected in TEST_CASES:

        result = predict_intent(message)

        predicted = result["intent"]

        confidence = result["confidence"]

        is_correct = predicted == expected

        if is_correct:
            correct += 1

        print("-" * 50)

        print(f"Question: {message}")
        print(f"Expected: {expected}")
        print(f"Predicted: {predicted}")
        print(f"Confidence: {confidence:.2%}")
        print(f"Result: {'PASS' if is_correct else 'FAIL'}")

    accuracy = correct / len(TEST_CASES)

    print("=" * 50)
    print(f"Correct: {correct}/{len(TEST_CASES)}")
    print(f"Test accuracy: {accuracy:.2%}")
    print("=" * 50)


if __name__ == "__main__":
    evaluate()
