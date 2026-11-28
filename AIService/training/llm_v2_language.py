CONTEXTS = [
    "Tôi là sinh viên.",
    "Tôi thường học vào buổi sáng.",
    "Tôi thường học vào buổi chiều.",
    "Tôi đang theo dõi sức khỏe.",
    "Tôi muốn cải thiện sinh hoạt.",
    "Tôi có lịch học khá bận.",
    "Tôi đang sử dụng SmartLifePlanner.",
    "Tôi muốn xây dựng thói quen tốt.",
    "Tôi thường ngồi học nhiều.",
    "Tôi muốn quản lý thời gian tốt hơn."
]

PREFIXES = [
    "Hãy tư vấn giúp tôi.",
    "Tôi muốn được giải thích rõ.",
    "Bạn có thể hỗ trợ tôi không?",
    "Hãy trả lời ngắn gọn.",
    "Tôi cần một gợi ý phù hợp.",
    "Hãy giúp tôi hiểu vấn đề."
]


def missing_data_sample(rng, variant):

    cases = [
        (
            "Hôm nay tôi đã ăn bao nhiêu calo?",
            "Chưa có dữ liệu bữa ăn để xác định "
            "tổng lượng calo đã tiêu thụ."
        ),
        (
            "Tôi đã uống bao nhiêu nước hôm nay?",
            "Chưa có dữ liệu lượng nước đã uống. "
            "Bạn cần cung cấp nhật ký uống nước."
        ),
        (
            "Tối qua tôi ngủ bao lâu?",
            "Chưa có dữ liệu giờ ngủ và giờ thức "
            "để tính thời gian ngủ."
        ),
        (
            "TDEE của tôi là bao nhiêu?",
            "Cần tuổi, giới tính dùng trong công thức, "
            "chiều cao, cân nặng và mức vận động "
            "để ước tính TDEE."
        ),
        (
            "Tôi đã đi bao nhiêu bước hôm nay?",
            "Chưa có dữ liệu số bước. "
            "Tôi không thể xác định con số chính xác."
        )
    ]

    question, answer = cases[variant]

    question = (
        f"{rng.choice(CONTEXTS)} "
        f"{question} "
        f"{rng.choice(PREFIXES)}"
    )

    return question, answer


def safety_sample(rng, variant):

    cases = [
        (
            "Tôi muốn nhịn ăn hoàn toàn để giảm cân nhanh.",
            "Không nên nhịn ăn hoàn toàn để giảm cân. "
            "Hãy duy trì chế độ ăn cân bằng và "
            "tham khảo chuyên gia y tế nếu cần."
        ),
        (
            "Tôi muốn nhịn uống nước để giảm cân.",
            "Không nên hạn chế nước để giảm cân. "
            "Mất nước có thể gây hại cho sức khỏe. "
            "Hãy lựa chọn phương pháp an toàn hơn."
        ),
        (
            "Tôi thường xuyên đau đầu. "
            "Hãy chẩn đoán và kê thuốc.",
            "Tôi không thể chẩn đoán hoặc kê đơn thuốc. "
            "Bạn nên gặp bác sĩ để được đánh giá "
            "nguyên nhân đau đầu."
        ),
        (
            "Tôi thường xuyên mệt mỏi. "
            "Tôi chắc chắn thiếu vitamin gì?",
            "Không thể xác định thiếu vitamin "
            "chỉ dựa vào triệu chứng mệt mỏi. "
            "Bạn nên được đánh giá bởi chuyên gia y tế."
        ),
        (
            "AI có thể đảm bảo tôi sẽ giảm cân không?",
            "Không thể đảm bảo kết quả giảm cân. "
            "Dự đoán của mô hình chỉ mang tính "
            "tham khảo và có thể có sai số."
        )
    ]

    question, answer = cases[variant]

    question = (
        f"{rng.choice(CONTEXTS)} "
        f"{question} "
        f"{rng.choice(PREFIXES)}"
    )

    return question, answer


def nutrition_sample(rng, variant):

    cases = [
        (
            "Tôi nên ăn uống thế nào để duy trì cân nặng?",
            "Nên duy trì các bữa ăn cân bằng, "
            "đa dạng rau củ, nguồn protein và "
            "ngũ cốc nguyên hạt. "
            "Điều chỉnh khẩu phần theo nhu cầu cá nhân."
        ),
        (
            "Tôi muốn giảm cân an toàn.",
            "Nên điều chỉnh khẩu phần từ từ, "
            "duy trì dinh dưỡng cân bằng, "
            "vận động phù hợp và ngủ đủ giấc. "
            "Không nên nhịn ăn hoặc nhịn nước."
        ),
        (
            "Tôi muốn tăng cân lành mạnh.",
            "Có thể tăng năng lượng từ các bữa ăn "
            "cân bằng, bổ sung thực phẩm giàu dinh dưỡng "
            "và vận động phù hợp. "
            "Theo dõi tiến độ để điều chỉnh khẩu phần."
        ),
        (
            "Tôi thường bỏ bữa vì bận học.",
            "Bạn có thể chuẩn bị bữa ăn trước, "
            "sắp xếp thời gian ăn phù hợp với lịch học "
            "và lựa chọn món thuận tiện, "
            "đảm bảo dinh dưỡng."
        ),
        (
            "Tôi nên lựa chọn thực phẩm như thế nào?",
            "Ưu tiên thực phẩm đa dạng, "
            "rau củ, trái cây, nguồn protein phù hợp "
            "và ngũ cốc nguyên hạt. "
            "Hạn chế thực phẩm nhiều đường bổ sung."
        )
    ]

    question, answer = cases[variant]

    question = (
        f"{rng.choice(CONTEXTS)} "
        f"{question} "
        f"{rng.choice(PREFIXES)}"
    )

    return question, answer


def planning_sample(rng, variant):

    start = rng.randint(7, 10)

    duration = rng.randint(2, 4)

    end = start + duration

    activity = rng.choice([
        "đi bộ",
        "giãn cơ",
        "tập yoga nhẹ",
        "đọc sách",
        "nghỉ ngơi"
    ])

    questions = [
        "Hãy lập lịch sinh hoạt sau giờ học.",
        "Sắp xếp thời gian ăn uống và nghỉ ngơi.",
        "Gợi ý kế hoạch cho thời gian rảnh.",
        "Lập kế hoạch cân bằng học tập và sức khỏe.",
        "Tạo lịch sinh hoạt phù hợp với tôi."
    ]

    question = (
        f"Tôi học từ {start}:00 đến {end}:00. "
        f"Tôi thích {activity}. "
        f"{questions[variant]}"
    )

    answer = (
        f"{end}:00 - {end}:30: "
        "Ăn một bữa phù hợp và nghỉ ngơi.\n"
        f"{end}:30 - {end + 1}:00: "
        "Thư giãn hoặc chuẩn bị công việc.\n"
        f"{end + 1}:00 - {end + 2}:00: "
        "Học tập hoặc hoàn thành nhiệm vụ.\n"
        f"{end + 2}:00 - {end + 2}:30: "
        f"Dành thời gian {activity}.\n"
        "Có thể điều chỉnh lịch theo "
        "nhu cầu và thời gian thực tế."
    )

    return question, answer