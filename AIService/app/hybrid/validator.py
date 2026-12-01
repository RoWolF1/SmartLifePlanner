import math
from app.hybrid.calculator import ACTIVITY_FACTORS


PROFILE_RULES = {
    "age": (18, 120),
    "height": (50, 250),
    "weight": (10, 350),
}

DAILY_RULES = {
    "target_calories": (1, 20000),
    "consumed_calories": (0, 30000),
    "target_water_ml": (1, 15000),
    "consumed_water_ml": (0, 30000),
    "steps": (0, 200000),
    "sleep_minutes": (0, 1440),
}


def validate_fields(data, rules):
    valid_data = {}
    missing_fields = []
    invalid_fields = {}

    for field, (minimum, maximum) in rules.items():
        value = data.get(field)

        if value is None:
            missing_fields.append(field)
            continue

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            invalid_fields[field] = "Sai kiểu dữ liệu"
            continue

        if not minimum <= value <= maximum:
            invalid_fields[field] = (
                f"Ngoài giới hạn {minimum} - {maximum}"
            )
            continue

        valid_data[field] = value

    return {
        "valid_data": valid_data,
        "missing_fields": missing_fields,
        "invalid_fields": invalid_fields,
    }


def validate_profile(profile):
    result = validate_fields(profile, PROFILE_RULES)

    categorical_rules = {
        "gender": ("Nam", "Nữ"),
        "activity_level": tuple(ACTIVITY_FACTORS),
    }

    for field, allowed in categorical_rules.items():
        value = profile.get(field)

        if value is None:
            result["missing_fields"].append(field)
        elif value not in allowed:
            result["invalid_fields"][field] = (
                "Giá trị không được hỗ trợ"
            )
        else:
            result["valid_data"][field] = value

    return result


def validate_daily_data(data):
    return validate_fields(data, DAILY_RULES)


def check_required_fields(validation_result, required):
    valid_data = validation_result["valid_data"]

    unavailable = [
        field for field in required
        if field not in valid_data
    ]

    return {
        "ready": len(unavailable) == 0,
        "unavailable_fields": unavailable,
        "data": {
            field: valid_data[field]
            for field in required
            if field in valid_data
        },
    }