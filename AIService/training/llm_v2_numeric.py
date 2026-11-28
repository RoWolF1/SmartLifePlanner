def calorie_sample(rng, variant):

    target = rng.randint(1600, 3000)

    breakfast = rng.randint(250, 650)

    lunch = rng.randint(400, 950)

    snack = rng.randint(100, 400)

    consumed = breakfast + lunch + snack

    if variant == 0:

        question = (
            f"Mục tiêu của tôi là {target} kcal. "
            f"Đã ăn {consumed} kcal. "
            "Tôi còn bao nhiêu?"
        )

    elif variant == 1:

        question = (
            f"Giới hạn hôm nay là {target} kcal. "
            f"Sáng ăn {breakfast} kcal, "
            f"trưa ăn {lunch} kcal, "
            f"ăn nhẹ {snack} kcal. "
            "Hãy tính lượng calo còn lại."
        )

    elif variant == 2:

        consumed = target + rng.randint(50, 500)

        question = (
            f"Tôi đã nạp {consumed} kcal "
            f"trong khi mục tiêu là {target} kcal. "
            "Tôi vượt mục tiêu bao nhiêu?"
        )

    elif variant == 3:

        consumed = target

        question = (
            f"Mục tiêu là {target} kcal. "
            f"Tổng năng lượng đã ăn là {consumed} kcal. "
            "Tôi đã đạt mục tiêu chưa?"
        )

    else:

        question = (
            f"Ngân sách năng lượng cả ngày "
            f"là {target} kcal. "
            f"Tổng các bữa đã ăn là {consumed} kcal. "
            "Hãy đánh giá ngân sách còn lại."
        )

    difference = target - consumed

    if difference > 0:

        answer = (
            f"Bạn còn {difference} kcal. "
            f"Phép tính: {target} - "
            f"{consumed} = {difference} kcal."
        )

    elif difference < 0:

        answer = (
            f"Bạn đã vượt mục tiêu {-difference} kcal. "
            f"Phép tính: {consumed} - "
            f"{target} = {-difference} kcal. "
            "Không cần nhịn ăn để bù lại."
        )

    else:

        answer = (
            f"Bạn đã đạt mục tiêu {target} kcal. "
            "Chênh lệch so với mục tiêu là 0 kcal."
        )

    return question, answer


def meal_sample(rng, variant):

    names = [
        "Cá hấp",
        "Cơm gà",
        "Salad",
        "Đậu hũ",
        "Bún cá",
        "Phở bò",
        "Thịt luộc",
        "Cơm cá",
        "Súp rau củ"
    ]

    budget = rng.randint(300, 800)

    selected = rng.sample(names, 3)

    if variant == 0:

        calories = [
            rng.randint(200, 900)
            for _ in selected
        ]

    elif variant == 1:

        calories = [
            budget + rng.randint(1, 300)
            for _ in selected
        ]

    elif variant == 2:

        calories = [
            budget,
            budget + 50,
            budget - 50
        ]

    elif variant == 3:

        calories = [
            rng.randint(100, budget)
            for _ in selected
        ]

    else:

        calories = [
            budget + 100,
            budget - 100,
            budget + 200
        ]

    meals = list(zip(selected, calories))

    rng.shuffle(meals)

    meal_text = "; ".join(
        f"{name}: {cal} kcal"
        for name, cal in meals
    )

    question = (
        f"Ngân sách bữa ăn là {budget} kcal. "
        f"Các lựa chọn: {meal_text}. "
        "Những món nào không vượt ngân sách?"
    )

    suitable = [
        (name, cal)
        for name, cal in meals
        if cal <= budget
    ]

    if not suitable:

        answer = (
            "Không có món nào phù hợp với "
            f"ngân sách {budget} kcal "
            "ở khẩu phần hiện tại. "
            "Bạn có thể xem xét khẩu phần nhỏ hơn "
            "hoặc lựa chọn món khác."
        )

    else:

        suitable_text = ", ".join(
            f"{name} ({cal} kcal)"
            for name, cal in suitable
        )

        answer = (
            "Các món phù hợp là: "
            f"{suitable_text}. "
            "Mỗi lựa chọn trên đều không vượt "
            f"ngân sách {budget} kcal."
        )

    return question, answer


def water_sleep_sample(rng, variant):

    target = rng.randint(18, 30) * 100

    consumed = rng.randint(500, 3500)

    if variant == 0:

        question = (
            f"Mục tiêu nước là {target} ml. "
            f"Đã uống {consumed} ml. "
            "Tôi còn thiếu bao nhiêu?"
        )

    elif variant == 1:

        question = (
            f"Mục tiêu uống nước là "
            f"{target / 1000:.1f} lít. "
            f"Tôi đã uống {consumed} ml. "
            "Hãy tính phần còn thiếu."
        )

    elif variant == 2:

        first = rng.randint(200, 800)

        second = rng.randint(200, 800)

        third = rng.randint(200, 800)

        consumed = first + second + third

        question = (
            f"Mục tiêu nước là {target} ml. "
            f"Ba lần uống lần lượt là "
            f"{first}, {second}, {third} ml. "
            "Tôi còn thiếu bao nhiêu?"
        )

    elif variant == 3:

        consumed = target + rng.randint(50, 500)

        question = (
            f"Tôi đã uống {consumed} ml "
            f"với mục tiêu {target} ml. "
            "Tôi đã đạt mục tiêu chưa?"
        )

    else:

        hours = rng.randint(4, 9)

        minutes = rng.randint(0, 59)

        total = hours * 60 + minutes

        question = (
            f"Tôi ngủ {hours} giờ "
            f"{minutes} phút. "
            "Tổng thời gian ngủ là bao nhiêu phút?"
        )

        answer = (
            f"Tổng thời gian ngủ là {total} phút. "
            f"Phép tính: {hours} x 60 "
            f"+ {minutes} = {total} phút."
        )

        return question, answer

    remaining = max(0, target - consumed)

    if remaining == 0:

        answer = (
            "Bạn đã đạt hoặc vượt mục tiêu "
            "uống nước đã đặt. "
            "Không cần cố uống thêm chỉ để "
            "tăng số liệu theo dõi."
        )

    else:

        answer = (
            f"Bạn còn thiếu {remaining} ml. "
            f"Phép tính: {target} - "
            f"{consumed} = {remaining} ml. "
            "Nên phân bổ lượng nước hợp lý."
        )

    return question, answer


def progress_sample(rng, variant):

    previous = rng.randint(500, 1000) / 10

    if variant == 0:

        change = -rng.randint(1, 15) / 10

    elif variant == 1:

        change = rng.randint(1, 15) / 10

    elif variant == 2:

        change = 0

    else:

        change = rng.randint(-15, 15) / 10

    current = round(previous + change, 1)

    difference = round(current - previous, 1)

    prompts = [
        "Tôi đã giảm bao nhiêu cân?",
        "Cân nặng tăng bao nhiêu?",
        "Cân nặng có thay đổi không?",
        "Hãy nhận xét tiến độ cân nặng.",
        "Tính chênh lệch giữa hai lần đo."
    ]

    question = (
        f"Lần trước tôi nặng {previous:.1f} kg. "
        f"Lần này tôi nặng {current:.1f} kg. "
        f"{prompts[variant]}"
    )

    if difference < 0:

        answer = (
            f"Cân nặng đã giảm "
            f"{abs(difference):.1f} kg."
        )

    elif difference > 0:

        answer = (
            f"Cân nặng đã tăng "
            f"{difference:.1f} kg."
        )

    else:

        answer = (
            "Cân nặng không thay đổi. "
            "Chênh lệch là 0 kg."
        )

    answer += (
        " Hai lần đo chưa đủ để kết luận "
        "xu hướng dài hạn."
    )

    return question, answer


def body_metrics_sample(rng, variant):

    age = rng.randint(18, 60)

    height = rng.randint(150, 190)

    weight = rng.randint(500, 1000) / 10

    gender = rng.choice(["nam", "nữ"])

    bmi = weight / ((height / 100) ** 2)

    offset = 5 if gender == "nam" else -161

    bmr = (
        10 * weight
        + 6.25 * height
        - 5 * age
        + offset
    )

    factor = rng.choice([
        1.2,
        1.375,
        1.55,
        1.725,
        1.9
    ])

    tdee = bmr * factor

    profile = (
        f"Tuổi {age}, giới tính {gender}, "
        f"cao {height} cm, "
        f"nặng {weight:.1f} kg. "
    )

    if variant == 0:

        question = profile + "Tính BMI."

        answer = (
            f"BMI ước tính là {bmi:.2f}. "
            "BMI không phải kết luận "
            "chẩn đoán sức khỏe."
        )

    elif variant == 1:

        question = (
            profile +
            "Tính BMR theo Mifflin-St Jeor."
        )

        answer = (
            f"BMR ước tính là {bmr:.1f} kcal/ngày "
            "theo công thức Mifflin-St Jeor."
        )

    elif variant == 2:

        question = (
            profile +
            f"Hệ số vận động {factor}. "
            "Tính TDEE theo Mifflin-St Jeor."
        )

        answer = (
            f"BMR ước tính: {bmr:.1f} kcal/ngày. "
            f"TDEE ước tính: {tdee:.1f} kcal/ngày."
        )

    elif variant == 3:

        question = (
            f"Tôi có BMR {bmr:.1f} kcal/ngày "
            f"và hệ số vận động {factor}. "
            "TDEE là bao nhiêu?"
        )

        result = round(bmr, 1) * factor

        answer = (
            f"TDEE ước tính là "
            f"{result:.1f} kcal/ngày."
        )

    else:

        question = (
            profile +
            "Tính BMI và BMR."
        )

        answer = (
            f"BMI ước tính: {bmi:.2f}. "
            f"BMR ước tính: {bmr:.1f} kcal/ngày "
            "theo Mifflin-St Jeor."
        )

    return question, answer


def activity_sample(rng, variant):

    target = rng.randint(5000, 12000)

    first = rng.randint(1000, 5000)

    second = rng.randint(1000, 5000)

    total = first + second

    if variant == 0:

        question = (
            f"Mục tiêu {target} bước. "
            f"Đã đi {total} bước. "
            "Còn thiếu bao nhiêu bước?"
        )

    elif variant == 1:

        question = (
            f"Sáng đi {first} bước, "
            f"chiều đi {second} bước. "
            "Tổng cộng bao nhiêu bước?"
        )

        return question, (
            f"Tổng cộng {total} bước."
        )

    elif variant == 2:

        question = (
            f"Mục tiêu {target} bước. "
            f"Sáng đi {first}, "
            f"chiều đi {second} bước. "
            "Còn thiếu bao nhiêu?"
        )

    elif variant == 3:

        minutes = rng.randint(10, 90)

        question = (
            f"Tôi vận động {minutes} phút. "
            "Đổi sang giây."
        )

        return question, (
            f"{minutes} phút tương đương "
            f"{minutes * 60} giây."
        )

    else:

        question = (
            f"Mục tiêu {target} bước. "
            f"Đã đi {total} bước. "
            "Tôi đã hoàn thành bao nhiêu phần trăm?"
        )

        percent = total / target * 100

        return question, (
            f"Bạn đã hoàn thành "
            f"{percent:.1f}% mục tiêu."
        )

    remaining = max(0, target - total)

    if remaining == 0:

        answer = (
            "Bạn đã đạt hoặc vượt "
            "mục tiêu số bước hôm nay."
        )

    else:

        answer = (
            f"Bạn còn thiếu {remaining} bước."
        )

    return question, answer