from app.hybrid.safety_guardrails import validate_meal_request
from app.hybrid.output_validator import validate_recommendation_output
from app.recommender import recommend_meals

def recommend_meals_hybrid(request):
    validate_meal_request(request)
    return validate_recommendation_output(request, recommend_meals(request))
