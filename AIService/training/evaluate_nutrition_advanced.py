import json
import time
import statistics
from copy import deepcopy
from pathlib import Path
from datetime import date

from app.schemas import RecommendationRequest
from app.recommender import recommend_meals
from pydantic import ValidationError

BASE = Path(__file__).resolve().parent.parent

with open(BASE / "data/raw/meals.json", encoding="utf-8-sig") as f:
    meals = json.load(f)

payload = {
    "message": "Goi y mon an giam can",
    "profile": {
        "user_id": 1,
        "age": 20,
        "gender": "Nam",
        "height": 173,
        "weight": 70,
        "activity_level": "Moderate",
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

results = []

def execute(data):
    return recommend_meals(RecommendationRequest(**data))

def check(condition):
    if not condition:
        raise AssertionError("Unexpected result")

def test(name, func):
    try:
        func()
        results.append((name, "PASS"))
        print(f"[PASS] {name}")
    except Exception as e:
        results.append((name, "FAIL"))
        print(f"[FAIL] {name}: {type(e).__name__}: {e}")

def empty_result(**changes):
    data = deepcopy(payload)
    data.update(changes)
    check(execute(data)["recommendations"] == [])

def invalid_meal(value=None, missing=False):
    data = deepcopy(payload)
    meal = deepcopy(meals[0])
    meal["meal_type"] = "Dinner"

    if missing:
        meal.pop("calories", None)
    else:
        meal["calories"] = value

    data["meals"] = [meal]

    try:
        result = execute(data)
    except ValidationError:
        return

    check(result["recommendations"] == [])

def invalid_type():
    data = deepcopy(payload)
    data["meal_type"] = "Invalid"
    try:
        execute(data)
    except (ValidationError, ValueError):
        return
    raise AssertionError("Invalid meal type accepted")

def valid_result():
    result = execute(payload)
    items = result["recommendations"]
    check(0 < len(items) <= 3)
    check(all(0 < m["calories"] <= 600 for m in items))
    check(all(m["meal_type"].lower() == "dinner" for m in items))

def ranking():
    items = execute(payload)["recommendations"]
    check(len(items) > 0)
    scores = [m["score"] for m in items]
    check(scores == sorted(scores, reverse=True))

def over_budget():
    data = deepcopy(payload)
    meal = deepcopy(meals[0])
    meal["meal_type"] = "Dinner"
    meal["calories"] = 9999
    data["meals"] = [meal]
    check(execute(data)["recommendations"] == [])

def wrong_meal_type():
    data = deepcopy(payload)
    data["meals"] = [
        m for m in meals
        if m["meal_type"].lower() == "breakfast"
    ]
    check(execute(data)["recommendations"] == [])

print("=" * 65)
print("NUTRITION ADVANCED TEST")
print("Original dataset:", len(meals), "meals")
print("=" * 65)

test("TC01 - Valid recommendation", valid_result)
test("TC02 - Empty dataset", lambda: empty_result(meals=[]))
test("TC03 - Missing calories", lambda: invalid_meal(missing=True))
test("TC04 - Negative calories", lambda: invalid_meal(-100))
test("TC05 - Zero calories", lambda: invalid_meal(0))
test("TC06 - Invalid calorie data type", lambda: invalid_meal("invalid"))
test("TC07 - No affordable calorie match", over_budget)
test("TC08 - Zero remaining calories", lambda: empty_result(consumed_calories=2100))
test("TC09 - Excess consumed calories", lambda: empty_result(consumed_calories=2500))
test("TC10 - Invalid meal type", invalid_type)
test("TC11 - Wrong meal category", wrong_meal_type)
test("TC12 - Ranking order", ranking)

print()
print("=" * 65)
print("PERFORMANCE BENCHMARK")
print("10 measured runs per dataset after warm-up")
print("Includes request validation and recommendation")
print("=" * 65)

for size in [len(meals), 100, 1000, 10000]:
    data = deepcopy(payload)
    expanded = []

    for i in range(size):
        meal = deepcopy(meals[i % len(meals)])
        meal["meal_id"] = i + 1
        expanded.append(meal)

    data["meals"] = expanded

    try:
        execute(data)
        times = []

        for _ in range(10):
            start = time.perf_counter()
            result = execute(data)
            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)

        print(f"Dataset: {size} meals")
        print(f"Average: {statistics.mean(times):.3f} ms")
        print(f"Median : {statistics.median(times):.3f} ms")
        print(f"Min    : {min(times):.3f} ms")
        print(f"Max    : {max(times):.3f} ms")
        print(f"Results: {len(result['recommendations'])}")
        print("-" * 65)

    except Exception as e:
        print(f"BENCHMARK ERROR ({size}): {e}")

passed = sum(status == "PASS" for _, status in results)
failed = len(results) - passed

print("=" * 65)
print("FINAL TEST SUMMARY")
print(f"TOTAL: {len(results)}")
print(f"PASS : {passed}")
print(f"FAIL : {failed}")
print(f"PASS RATE: {passed / len(results) * 100:.2f}%")
print("=" * 65)

raise SystemExit(1 if failed else 0)
