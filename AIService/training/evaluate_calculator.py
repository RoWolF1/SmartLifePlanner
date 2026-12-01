from app.hybrid.calculator import (
    calculate_bmi,
    calculate_bmr,
    calculate_tdee,
    calculate_remaining_calories,
    calculate_remaining_water,
    calculate_sleep_duration,
)


def main():
    print("=" * 50)
    print("HYBRID AI - CALCULATION ENGINE TEST")
    print("=" * 50)

    bmi = calculate_bmi(60, 173)
    assert bmi == 20.05
    print(f"[PASS] BMI: {bmi}")

    bmr = calculate_bmr(60, 173, 21, "Nam")
    assert bmr == 1581.25
    print(f"[PASS] BMR: {bmr}")

    tdee = calculate_tdee(bmr, "Vận động vừa")
    assert tdee == 2450.94
    print(f"[PASS] TDEE: {tdee}")

    calories = calculate_remaining_calories(
        2150, 380 + 725 + 195
    )
    assert calories["remaining_calories"] == 850
    print(f"[PASS] Calories: {calories}")

    zero = calculate_remaining_calories(2451, 0)
    assert zero["remaining_calories"] == 2451
    print(f"[PASS] Zero calories: {zero}")

    excess = calculate_remaining_calories(2000, 2300)
    assert excess["remaining_calories"] == 0
    assert excess["excess_calories"] == 300
    print(f"[PASS] Excess calories: {excess}")

    water = calculate_remaining_water(2100, 250)
    assert water["remaining_ml"] == 1850
    print(f"[PASS] Water: {water}")

    sleep = calculate_sleep_duration(
        "2026-11-28T23:00:00",
        "2026-11-29T06:30:00",
    )
    assert sleep["duration_minutes"] == 450
    print(f"[PASS] Sleep: {sleep}")

    try:
        calculate_bmi(60, None)
    except ValueError:
        print("[PASS] Missing height rejected")
    else:
        raise AssertionError("Missing height not rejected")

    try:
        calculate_remaining_calories(2150, -100)
    except ValueError:
        print("[PASS] Negative calories rejected")
    else:
        raise AssertionError("Negative calories not rejected")

    print("=" * 50)
    print("ALL 10 CALCULATION TESTS PASSED")


if __name__ == "__main__":
    main()