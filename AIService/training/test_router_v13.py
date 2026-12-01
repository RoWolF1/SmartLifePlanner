import json

from app.hybrid.intent_router_v13 import (
    ROUTER_VERSION,
    split_clauses,
    route_intent
)


TEST_CASES = [

    {
        "id": "T01",
        "text": "Kiểm tra BMI và BMR hiện tại của mình",
        "expected": ["bmi_query", "bmr_query"]
    },

    {
        "id": "T02",
        "text": "Tính tổng nước đã uống và lượng nước còn thiếu",
        "expected": ["water_consumed", "water_remaining"]
    },

    {
        "id": "T03",
        "text": "Cho mình biết giờ đi ngủ và giờ thức dậy gần nhất",
        "expected": ["sleep_bedtime", "sleep_waketime"]
    },

    {
        "id": "T04",
        "text": "Xem thời lượng ngủ và điểm chất lượng giấc ngủ",
        "expected": ["sleep_duration", "sleep_score"]
    },

    {
        "id": "T05",
        "text": "Xem số cân gần nhất và tổng số bước trong ngày",
        "expected": ["weight_query", "activity_tracking"]
    },

    {
        "id": "T06",
        "text": "kiem tra bmi va luong nuoc con thieu",
        "expected": ["bmi_query", "water_remaining"]
    },

    {
        "id": "T07",
        "text": "Xem số bước hôm nay và tổng lượng nước đã uống",
        "expected": ["activity_tracking", "water_consumed"]
    },

    {
        "id": "T08",
        "text": "Cho mình biết TDEE và mục tiêu calo mỗi ngày",
        "expected": ["tdee_query", "calorie_target"]
    },

    {
        "id": "T09",
        "text": "Kiểm tra mục tiêu calo và điểm ngủ gần nhất",
        "expected": ["calorie_target", "sleep_score"]
    },

    {
        "id": "T10",
        "text": "Phân tích tiến độ tháng này và lên lịch cho ngày mai",
        "expected": ["progress_analysis", "daily_planning"]
    },

    {
        "id": "T11",
        "text": "Kiểm tra giờ thức dậy rồi xem hôm nay còn được ăn bao nhiêu",
        "expected": ["sleep_waketime", "calorie_remaining"]
    },

    {
        "id": "T12",
        "text": "Giải thích vai trò protein và xem chỉ số BMR của mình",
        "expected": ["general_question", "bmr_query"]
    },

    {
        "id": "T13",
        "text": "Từ bữa sáng đến giờ mình nạp vào cơ thể bao nhiêu năng lượng?",
        "expected": ["calorie_consumed"]
    },

    {
        "id": "T14",
        "text": "Thói quen ăn uống trong tháng này thay đổi như thế nào?",
        "expected": ["progress_analysis"]
    },

    {
        "id": "T15",
        "text": "Check giờ ngủ đêm qua",
        "expected": ["sleep_bedtime"]
    },

    {
        "id": "T16",
        "text": "Ghi lại 100g thịt bò và 150g cơm",
        "expected": ["food_logging"]
    },

    {
        "id": "T17",
        "text": "Kiểm tra cân nặng hiện tại và dự báo sau một tuần",
        "expected": ["weight_query", "weight_prediction"]
    },

    {
        "id": "T18",
        "text": "Gợi ý món tối rồi lập lịch sinh hoạt ngày mai",
        "expected": ["meal_recommendation", "daily_planning"]
    }
]


def main():

    exact = 0
    safe_clarify = 0
    wrong = 0

    print("=" * 70)
    print("HYBRID INTENT ROUTER V1.3")
    print("Version:", ROUTER_VERSION)
    print("=" * 70)

    for case in TEST_CASES:

        text = case["text"]

        parts = split_clauses(text)

        result = route_intent(text)

        actual = sorted({
            item["intent"]
            for item in result["intents"]
        })

        expected = sorted(case["expected"])

        action = result["action"]

        expected_action = (
            "multi_route"
            if len(expected) > 1
            else "route"
        )

        if (
            actual == expected
            and action == expected_action
        ):

            status = "PASS"
            exact += 1

        elif action == "clarify":

            status = "SAFE_CLARIFY"
            safe_clarify += 1

        else:

            status = "FAIL"
            wrong += 1

        assert result["execution_allowed"] is False

        assert result["integration_ready"] is False

        print()
        print("-" * 70)
        print(f"[{status}] {case['id']}")
        print("Text:", text)
        print("Clauses:", parts)
        print("Expected:", expected)
        print("Actual:", actual)
        print("Action:", action)
        print("Reason:", result["reason"])

        if status != "PASS":

            print(
                json.dumps(
                    result,
                    ensure_ascii=False,
                    indent=2
                )
            )

    total = len(TEST_CASES)

    print()
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)

    print("Total:", total)
    print("Exact matches:", exact)
    print("Safe clarification:", safe_clarify)
    print("Wrong routes:", wrong)

    print(
        "Exact match rate:",
        f"{exact / total * 100:.2f}%"
    )

    print(
        "Unsafe route rate:",
        f"{wrong / total * 100:.2f}%"
    )

    print("Independent final test: NOT USED")
    print("Database execution: DISABLED")


if __name__ == "__main__":

    main()