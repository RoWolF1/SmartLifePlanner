from pathlib import Path
from functools import lru_cache

import joblib
import numpy as np

from sklearn.metrics.pairwise import cosine_similarity
from app.schemas import RecommendationRequest


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = (
    BASE_DIR / "models/recommendation/model.joblib"
)


MEAL_RATIOS = {
    "breakfast": 0.25,
    "lunch": 0.40,
    "dinner": 0.35
}


GOAL_TEXT = {
    "giảm cân": "giảm cân giảm mỡ ít calo",
    "giảm mỡ": "giảm mỡ ít chất béo",
    "tăng cân": "tăng cân nhiều năng lượng",
    "tăng cơ": "tăng cơ giàu protein",
    "duy trì": "cân bằng dinh dưỡng"
}


@lru_cache(maxsize=1)
def load_recommendation_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Recommendation model chua duoc huan luyen"
        )

    return joblib.load(MODEL_PATH)


def recommend_meals(request: RecommendationRequest):

    model = load_recommendation_model()
    vectorizer = model["vectorizer"]

    meal_type = request.meal_type.lower().strip()

    if meal_type not in MEAL_RATIOS:
        raise ValueError("Meal type khong hop le")

    goal = request.profile.goal.lower().strip()
    target = request.profile.target_calories

    if target <= 0 or request.profile.age < 18:
        raise ValueError("Ho so khong phu hop")

    remaining = max(
        0,
        target - request.consumed_calories
    )

    meal_budget = min(
        target * MEAL_RATIOS[meal_type],
        remaining
    )

    response = {
        "goal": request.profile.goal,
        "meal_type": request.meal_type,
        "target_date": request.target_date,
        "target_calories": target,
        "consumed_calories": request.consumed_calories,
        "remaining_calories": remaining,
        "meal_budget": round(meal_budget, 2),
        "recommendations": [],
        "model_version": model["model_version"]
    }

    if not request.meals or meal_budget <= 0:
        return response

    documents = [
        f"{meal.meal_name} {meal.tag or ''}"
        for meal in request.meals
    ]

    meal_vectors = vectorizer.transform(documents)

    meal_indices = {
        meal.meal_id: index
        for index, meal in enumerate(request.meals)
    }

    query_text = (
        request.message + " " +
        GOAL_TEXT.get(goal, goal)
    )

    query_vector = vectorizer.transform([query_text])

    relevance_scores = cosine_similarity(
        meal_vectors,
        query_vector
    ).ravel()

    preference_scores = np.zeros(len(request.meals))

    total_weight = 0

    for history in request.eaten_meals:

        index = meal_indices.get(history.meal_id)

        if index is None:
            continue

        similarity = cosine_similarity(
            meal_vectors,
            meal_vectors[index]
        ).ravel()

        weight = np.log1p(history.times_eaten)

        preference_scores += similarity * weight

        total_weight += weight

    if total_weight > 0:
        preference_scores /= total_weight

    results = []

    for index, meal in enumerate(request.meals):

        if meal.meal_type.lower().strip() != meal_type:
            continue

        if meal.calories <= 0:
            continue

        if meal.calories > meal_budget:
            continue

        calorie_score = max(
            0.0,
            1.0 - abs(
                meal.calories - meal_budget
            ) / max(meal_budget, 1)
        )

        preference_score = float(
            preference_scores[index]
        )

        relevance_score = float(
            relevance_scores[index]
        )

        if total_weight > 0:

            final_score = (
                0.45 * calorie_score +
                0.35 * preference_score +
                0.20 * relevance_score
            )

        else:

            final_score = (
                0.65 * calorie_score +
                0.35 * relevance_score
            )

        results.append({
            **meal.model_dump(),
            "score": round(final_score, 4),
            "calorie_score": round(calorie_score, 4),
            "preference_score": round(preference_score, 4),
            "relevance_score": round(relevance_score, 4)
        })

    results.sort(
        key=lambda item: (
            -item["score"],
            item["meal_id"]
        )
    )

    response["recommendations"] = results[:request.top_k]

    return response