import math
from datetime import datetime


ACTIVITY_FACTORS = {
    "Ít vận động": 1.2,
    "Vận động nhẹ": 1.375,
    "Vận động vừa": 1.55,
    "Vận động nhiều": 1.725,
    "Rất nhiều": 1.9,
}


def validate_number(name, value, minimum=0, strict=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}: Dữ liệu không hợp lệ.")

    if not math.isfinite(value):
        raise ValueError(f"{name}: Giá trị không hữu hạn.")

    if value < minimum or (strict and value == minimum):
        raise ValueError(f"{name}: Giá trị ngoài giới hạn.")

    return value


def calculate_bmi(weight_kg, height_cm):
    validate_number("Cân nặng", weight_kg, strict=True)
    validate_number("Chiều cao", height_cm, strict=True)

    height_m = height_cm / 100
    return round(weight_kg / height_m ** 2, 2)


def calculate_bmr(weight_kg, height_cm, age, gender):
    validate_number("Cân nặng", weight_kg, strict=True)
    validate_number("Chiều cao", height_cm, strict=True)
    validate_number("Tuổi", age, minimum=18)

    if gender not in ("Nam", "Nữ"):
        raise ValueError("Thiếu thông tin giới tính phù hợp.")

    gender_factor = 5 if gender == "Nam" else -161

    bmr = (
        10 * weight_kg
        + 6.25 * height_cm
        - 5 * age
        + gender_factor
    )

    validate_number("BMR", bmr, strict=True)

    return round(bmr, 2)


def calculate_tdee(bmr, activity_level):
    validate_number("BMR", bmr, strict=True)

    if activity_level not in ACTIVITY_FACTORS:
        raise ValueError("Mức vận động không hợp lệ.")

    return round(bmr * ACTIVITY_FACTORS[activity_level], 2)


def calculate_remaining_calories(target, consumed):
    validate_number("Mục tiêu calo", target, strict=True)
    validate_number("Calo đã tiêu thụ", consumed)

    return {
        "target_calories": target,
        "consumed_calories": consumed,
        "remaining_calories": max(0, target - consumed),
        "excess_calories": max(0, consumed - target),
    }


def calculate_remaining_water(target_ml, consumed_ml):
    validate_number("Mục tiêu nước", target_ml, strict=True)
    validate_number("Nước đã uống", consumed_ml)

    return {
        "target_ml": target_ml,
        "consumed_ml": consumed_ml,
        "remaining_ml": max(0, target_ml - consumed_ml),
    }


def calculate_sleep_duration(bed_time, wake_time):
    bed = datetime.fromisoformat(bed_time)
    wake = datetime.fromisoformat(wake_time)

    if wake <= bed:
        raise ValueError("Giờ thức phải sau giờ ngủ.")

    minutes = int((wake - bed).total_seconds() / 60)

    return {
        "duration_minutes": minutes,
        "hours": minutes // 60,
        "minutes": minutes % 60,
        "duration_text": (
            f"{minutes // 60} giờ {minutes % 60} phút"
        ),
    }