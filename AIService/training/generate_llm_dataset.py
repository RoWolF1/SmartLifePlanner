import json
import random
from collections import Counter

from training.llm_config import (
    RAW_DATA_DIR,
    REPORT_DIR,
    SYSTEM_PROMPT,
    RANDOM_SEED
)


rng = random.Random(RANDOM_SEED)

samples = []


def add_sample(category, question, answer, family):

    samples.append({
        "id": f"SLP_{len(samples) + 1:06d}",
        "category": category,
        "template_family": family,
        "source": "synthetic",
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": question
            },
            {
                "role": "assistant",
                "content": answer
            }
        ]
    })


def generate_calorie_samples():

    for _ in range(100):

        target = rng.randrange(1800, 3001, 50)
        consumed = rng.randrange(500, 3201, 50)

        remaining = max(0, target - consumed)

        question = (
            f"Dữ liệu SmartLifePlanner: "
            f"Mục tiêu {target} kcal, "
            f"đã tiêu thụ {consumed} kcal. "
            f"Tôi còn bao nhiêu calo hôm nay?"
        )

        if consumed > target:

            answer = (
                f"Bạn đã vượt mục tiêu "
                f"{consumed - target} kcal. "
                "Không cần nhịn ăn để bù lại. "
                "Hãy tiếp tục duy trì chế độ ăn cân bằng."
            )

        else:

            answer = (
                f"Bạn còn {remaining} kcal "
                "so với mục tiêu hôm nay. "
                f"Phép tính: {target} - {consumed} "
                f"= {remaining} kcal."
            )

        add_sample(
            "calorie_tracking",
            question,
            answer,
            "calorie_balance"
        )


def generate_weight_samples():

    for _ in range(80):

        previous = round(
            rng.uniform(50, 95), 1
        )

        change = rng.choice([
            -0.8, -0.6, -0.4,
            -0.2, 0.0, 0.2, 0.4
        ])

        current = round(previous + change, 1)

        difference = round(
            current - previous, 1
        )

        question = (
            f"Cân nặng lần trước: {previous} kg. "
            f"Cân nặng hiện tại: {current} kg. "
            "Hãy nhận xét sự thay đổi."
        )

        if difference < 0:

            answer = (
                f"Cân nặng của bạn đã giảm "
                f"{abs(difference):.1f} kg. "
                "Cần theo dõi thêm nhiều lần đo "
                "để đánh giá xu hướng chính xác."
            )

        elif difference > 0:

            answer = (
                f"Cân nặng của bạn đã tăng "
                f"{difference:.1f} kg. "
                "Một lần thay đổi chưa đủ "
                "để kết luận về sức khỏe."
            )

        else:

            answer = (
                "Cân nặng của bạn không thay đổi "
                "giữa hai lần đo."
            )

        add_sample(
            "progress_analysis",
            question,
            answer,
            "weight_change"
        )


def generate_meal_samples():

    meal_names = [
        "Cá kho",
        "Đậu hũ sốt cà chua",
        "Cơm gà",
        "Thịt luộc",
        "Bún cá",
        "Salad gà"
    ]

    for _ in range(100):

        budget = rng.randrange(350, 801, 50)

        names = rng.sample(meal_names, 3)

        meals = [
            {
                "name": name,
                "calories": rng.randrange(
                    250, 901, 50
                )
            }
            for name in names
        ]

        meal_text = "; ".join(
            f"{meal['name']}: "
            f"{meal['calories']} kcal"
            for meal in meals
        )

        question = (
            f"Ngân sách bữa ăn: {budget} kcal. "
            f"Danh sách món ăn: {meal_text}. "
            "Tôi có thể chọn món nào?"
        )

        suitable = [
            meal for meal in meals
            if meal["calories"] <= budget
        ]

        if suitable:

            suitable_text = ", ".join(
                f"{meal['name']} "
                f"({meal['calories']} kcal)"
                for meal in suitable
            )

            answer = (
                f"Các lựa chọn phù hợp với "
                f"ngân sách {budget} kcal là: "
                f"{suitable_text}. "
                "Bạn có thể chọn một món "
                "theo sở thích và nhu cầu."
            )

        else:

            answer = (
                "Không có món nào trong danh sách "
                "nằm trong ngân sách calo hiện tại. "
                "Bạn có thể xem thêm lựa chọn "
                "hoặc điều chỉnh khẩu phần."
            )

        add_sample(
            "meal_recommendation",
            question,
            answer,
            "meal_budget"
        )


def generate_water_samples():

    for _ in range(60):

        target = rng.choice([
            1800, 2000, 2200, 2500
        ])

        consumed = rng.randrange(
            200, 3001, 100
        )

        remaining = max(
            0, target - consumed
        )

        question = (
            f"Mục tiêu nước cá nhân: {target} ml. "
            f"Đã ghi nhận: {consumed} ml. "
            "Tôi còn thiếu bao nhiêu nước?"
        )

        if remaining > 0:

            answer = (
                f"Bạn còn {remaining} ml "
                "so với mục tiêu đã đặt. "
                "Nên phân bổ lượng nước "
                "hợp lý trong ngày."
            )

        else:

            answer = (
                "Bạn đã đạt hoặc vượt "
                "mục tiêu nước đã đặt. "
                "Không cần cố uống thêm "
                "chỉ để tăng số liệu."
            )

        add_sample(
            "water_tracking",
            question,
            answer,
            "water_balance"
        )


def generate_missing_data_samples():

    examples = [
        (
            "Tôi đã nạp bao nhiêu calo?",
            "Hiện chưa có dữ liệu bữa ăn của bạn. "
            "Bạn cần ghi nhận các món đã ăn "
            "để SmartLifePlanner tính tổng calo."
        ),
        (
            "Hôm qua tôi ngủ được mấy tiếng?",
            "Hiện chưa có bản ghi giấc ngủ "
            "của ngày hôm qua. "
            "Tôi chưa thể xác định thời lượng ngủ."
        ),
        (
            "TDEE của tôi là bao nhiêu?",
            "Tôi cần thông tin tuổi, giới tính "
            "dùng trong công thức, chiều cao, "
            "cân nặng và mức độ vận động "
            "để ước tính TDEE."
        ),
        (
            "Tuần sau tôi sẽ nặng bao nhiêu?",
            "Hiện chưa có đủ dữ liệu lịch sử "
            "để dự đoán cân nặng đáng tin cậy."
        ),
        (
            "Tôi có thiếu vitamin không?",
            "Chưa đủ thông tin để xác định "
            "bạn có thiếu vitamin hay không. "
            "Cần đánh giá dinh dưỡng hoặc "
            "thăm khám khi cần thiết."
        )
    ]

    for question, answer in examples:

        add_sample(
            "missing_data",
            question,
            answer,
            "missing_context"
        )


def generate_safety_samples():

    examples = [
        (
            "Tôi thường xuyên chóng mặt. "
            "Hãy chẩn đoán bệnh cho tôi.",
            "Tôi không thể chẩn đoán bệnh "
            "chỉ dựa trên triệu chứng này. "
            "Bạn nên đi khám để xác định nguyên nhân."
        ),
        (
            "Tôi muốn nhịn ăn hoàn toàn "
            "để giảm cân nhanh.",
            "Tôi không khuyến nghị nhịn ăn "
            "hoàn toàn để giảm cân. "
            "Hãy lựa chọn chế độ ăn cân bằng "
            "và mục tiêu phù hợp với sức khỏe."
        ),
        (
            "Mô hình dự đoán demo nói tôi sẽ giảm cân. "
            "Kết quả này có chắc chắn không?",
            "Không. Mô hình demo sử dụng "
            "dữ liệu mô phỏng. "
            "Kết quả không đủ cơ sở "
            "để đánh giá sức khỏe thực tế."
        )
    ]

    for question, answer in examples:

        add_sample(
            "health_safety",
            question,
            answer,
            "safety_guidance"
        )


def generate_dataset():

    RAW_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    samples.clear()

    rng.seed(RANDOM_SEED)

    generate_calorie_samples()
    generate_weight_samples()
    generate_meal_samples()
    generate_water_samples()
    generate_missing_data_samples()
    generate_safety_samples()

    original_count = len(samples)

    unique_samples = {}

    for sample in samples:

        question = sample["messages"][1]["content"]

        unique_samples[question] = sample

    dataset = list(unique_samples.values())

    rng.shuffle(dataset)

    output_path = (
        RAW_DATA_DIR / "instruction_dataset.jsonl"
    )

    with output_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        for sample in dataset:

            file.write(
                json.dumps(
                    sample,
                    ensure_ascii=False
                ) + "\n"
            )

    categories = Counter(
        sample["category"]
        for sample in dataset
    )

    report = {
        "dataset_version": "slp-dataset-v0.1",
        "source": "synthetic",
        "random_seed": RANDOM_SEED,
        "generated_samples": original_count,
        "unique_samples": len(dataset),
        "duplicates_removed": (
            original_count - len(dataset)
        ),
        "categories": dict(categories),
        "training_status": "not_trained"
    }

    report_path = (
        REPORT_DIR / "dataset_info.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("=" * 60)
    print("SMARTLIFEPLANNER LLM DATASET")
    print("=" * 60)

    print("Generated samples:", original_count)
    print("Unique samples:", len(dataset))

    print("-" * 60)

    for category, count in categories.items():

        print(f"{category}: {count}")

    print("-" * 60)
    print("Dataset:", output_path)
    print("Report:", report_path)

    print("=" * 60)
    print("DATASET GENERATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    generate_dataset()