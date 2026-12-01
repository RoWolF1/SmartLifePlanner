from app.hybrid.validator import (
    validate_profile,
    validate_daily_data,
    check_required_fields,
)


def main():
    print("=" * 50)
    print("HYBRID AI - DATA VALIDATION TEST")
    print("=" * 50)

    profile = {
        "age": 21,
        "height": 173,
        "weight": 60,
        "gender": "Nam",
        "activity_level": "Vận động vừa",
    }

    result = validate_profile(profile)

    assert not result["missing_fields"]
    assert not result["invalid_fields"]
    print("[PASS] Valid profile")

    result = validate_profile({
        **profile, "height": None
    })
    assert "height" in result["missing_fields"]
    print("[PASS] Missing height detected")

    result = validate_profile({
        **profile, "weight": -60
    })
    assert "weight" in result["invalid_fields"]
    print("[PASS] Negative weight rejected")

    result = validate_profile({
        **profile, "height": 0
    })
    assert "height" in result["invalid_fields"]
    print("[PASS] Zero height rejected")

    result = validate_profile({
        **profile, "age": "21"
    })
    assert "age" in result["invalid_fields"]
    print("[PASS] Invalid data type rejected")

    result = validate_daily_data({
        "consumed_calories": 0
    })
    assert result["valid_data"]["consumed_calories"] == 0
    print("[PASS] Recorded zero preserved")

    result = validate_daily_data({
        "consumed_calories": None
    })
    assert "consumed_calories" in result["missing_fields"]
    print("[PASS] Missing data preserved")

    result = validate_daily_data({
        "steps": -108
    })
    assert "steps" in result["invalid_fields"]
    print("[PASS] Negative steps rejected")

    result = validate_daily_data({
        "sleep_minutes": 2000
    })
    assert "sleep_minutes" in result["invalid_fields"]
    print("[PASS] Invalid sleep duration rejected")

    result = validate_profile({
        **profile, "height": None
    })

    readiness = check_required_fields(
        result, ["weight", "height"]
    )

    assert readiness["ready"] is False
    assert "height" in readiness["unavailable_fields"]
    print("[PASS] BMI blocked when data is missing")

    print("=" * 50)
    print("ALL 10 DATA VALIDATION TESTS PASSED")


if __name__ == "__main__":
    main()