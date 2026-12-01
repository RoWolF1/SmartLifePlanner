import math
from app.schemas import RecommendationResponse
from app.hybrid.calculator import calculate_remaining_calories
from app.recommender import MEAL_RATIOS

def validate_recommendation_output(request, output):
    result = RecommendationResponse.model_validate(output)
    target = request.profile.target_calories
    remaining = calculate_remaining_calories(target, request.consumed_calories)['remaining_calories']
    budget = min(target * MEAL_RATIOS[request.meal_type.strip().lower()], remaining)
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    require(result.goal == request.profile.goal and result.meal_type == request.meal_type and result.target_date == request.target_date, 'Context mismatch')
    for actual, expected in [(result.target_calories,target),(result.consumed_calories,request.consumed_calories),(result.remaining_calories,remaining),(result.meal_budget,round(budget,2))]:
        require(math.isfinite(actual) and math.isclose(actual,expected,rel_tol=0,abs_tol=1e-8), 'Calorie mismatch')
    require(bool(result.model_version.strip()), 'Missing model version')
    require(len(result.recommendations) <= request.top_k, 'Too many meals')
    catalog = {m.meal_id:m for m in request.meals}
    seen = set()
    order = []
    for meal in result.recommendations:
        require(meal.meal_id in catalog and meal.meal_id not in seen, 'Unknown or duplicate meal')
        seen.add(meal.meal_id)
        original = catalog[meal.meal_id]
        require(all(getattr(meal,k)==v for k,v in original.model_dump().items()), 'Catalog data mismatch')
        require(meal.meal_type.strip().lower()==request.meal_type.strip().lower() and 0 < meal.calories <= budget, 'Meal outside constraints')
        require(all(math.isfinite(v) and 0 <= v <= 1 for v in [meal.score,meal.calorie_score,meal.preference_score,meal.relevance_score]), 'Invalid score')
        order.append((-meal.score,meal.meal_id))
    require(order == sorted(order), 'Invalid ranking')
    return result.model_dump()
