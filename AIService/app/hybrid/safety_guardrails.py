from app.hybrid.validator import validate_profile, validate_daily_data, check_required_fields
from app.recommender import MEAL_RATIOS
import math

def validate_meal_request(request):
    profile = validate_profile(request.profile.model_dump())
    daily = validate_daily_data({'target_calories': request.profile.target_calories, 'consumed_calories': request.consumed_calories})
    for result, fields in [(profile, ['age','height','weight','gender','activity_level']), (daily, ['target_calories','consumed_calories'])]:
        check = check_required_fields(result, fields)
        if not check['ready']:
            raise ValueError('Invalid or missing: ' + ', '.join(check['unavailable_fields']))
    if request.meal_type.strip().lower() not in MEAL_RATIOS:
        raise ValueError('Invalid meal type')
    if not request.profile.goal.strip() or not request.message.strip():
        raise ValueError('Empty goal or message')
    if not 1 <= request.top_k <= 10:
        raise ValueError('Invalid top_k')
    ids = set()
    for meal in request.meals:
        if meal.meal_id <= 0 or meal.meal_id in ids:
            raise ValueError('Invalid or duplicate meal ID')
        ids.add(meal.meal_id)
        if not meal.meal_name.strip() or meal.calories <= 0 or not math.isfinite(meal.price) or meal.price < 0:
            raise ValueError('Invalid meal data')
        if meal.meal_type.strip().lower() not in MEAL_RATIOS:
            raise ValueError('Invalid catalog meal type')
    for history in request.eaten_meals:
        if history.meal_id <= 0 or history.times_eaten < 1:
            raise ValueError('Invalid meal history')
    return True
