from pathlib import Path
from datetime import date
import json

from app.schemas import RecommendationRequest
from app.recommender import recommend_meals


BASE_DIR = Path(__file__).resolve().parent.parent


def evaluate():

    with open(
        BASE_DIR / "data/raw/meals.json",
        encoding="utf-8-sig"
    ) as f:
        meals = json.load(f)

    payload = {
        "message": "Tối nay nên ăn gì để giảm cân",

        "profile": {
            "user_id": 1,
            "age": 20,
            "gender": "Nam",
            "height": 173,
            "weight": 70,
            "activity_level": "Vận động vừa",
            "goal": "Giảm cân",
            "bmi": 23.39,
            "bmr": 1686.25,
            "tdee": 2613.69,
            "target_calories": 2100
        },

        "meal_type": "Dinner",
        "target_date": date.today(),
        "consumed_calories": 1500,
        "meals": meals,
        "eaten_meals": [],
        "top_k": 3
    }

    request = RecommendationRequest(**payload)

    result = recommend_meals(request)

    print("=" * 50)
    print("MEAL RECOMMENDATION TEST")
    print(f"Goal: {result['goal']}")
    print(f"Remaining: {result['remaining_calories']} kcal")
    print(f"Meal budget: {result['meal_budget']} kcal")

    recommendations = result["recommendations"]

    for index, meal in enumerate(recommendations, start=1):

        print("-" * 50)
        print(f"Rank: {index}")
        print(f"Meal: {meal['meal_name']}")
        print(f"Calories: {meal['calories']}")
        print(f"Score: {meal['score']:.4f}")

        assert meal["calories"] <= result["meal_budget"]
        assert meal["meal_type"].lower().strip() == "dinner"

    assert len(recommendations) <= request.top_k

    scores = [
        meal["score"]
        for meal in recommendations
    ]

    assert scores == sorted(scores, reverse=True)

    if not recommendations:
        print("Khong co mon an phu hop")

    full_request = request.model_copy(
        update={"consumed_calories": 2100}
    )

    full_result = recommend_meals(full_request)

    assert full_result["recommendations"] == []

    print("=" * 50)
    print("CONSTRAINT TESTS PASSED")


if __name__ == "__main__":
    evaluate()