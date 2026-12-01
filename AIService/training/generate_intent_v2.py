import csv
import random
import unicodedata
from pathlib import Path
from collections import Counter


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/raw/intent_v2/intents.csv"

SEED = 42
random.seed(SEED)


# 10 nhóm mẫu câu cho mỗi intent
TEMPLATES = {
    "calorie_remaining": [
        "Tôi còn được ăn bao nhiêu calo",
        "Còn bao nhiêu kcal trong ngày",
        "Ngân sách năng lượng còn lại là bao nhiêu",
        "Tôi còn được nạp thêm bao nhiêu năng lượng",
        "Hôm nay còn dư bao nhiêu calo",
        "Kiểm tra lượng calo còn lại",
        "Tôi có thể ăn thêm bao nhiêu kcal",
        "Còn bao nhiêu calo trước khi vượt mục tiêu",
        "Cho biết mức năng lượng còn được nạp",
        "Hạn mức calo còn lại của tôi",
    ],

    "calorie_consumed": [
        "Tôi đã ăn bao nhiêu calo",
        "Tổng kcal đã nạp hôm nay",
        "Hôm nay tôi tiêu thụ bao nhiêu năng lượng",
        "Kiểm tra lượng calo đã ghi nhận",
        "Tổng năng lượng từ các bữa ăn",
        "Tôi đã nạp bao nhiêu kcal",
        "Lượng calo đã ăn trong ngày",
        "Thống kê calo tôi đã tiêu thụ",
        "Tổng calo từ nhật ký ăn uống",
        "Cho biết số kcal đã ăn",
    ],

    "calorie_target": [
        "Mục tiêu calo của tôi là bao nhiêu",
        "Tôi cần nạp bao nhiêu kcal mỗi ngày",
        "Hạn mức năng lượng mỗi ngày của tôi",
        "Mức calo mục tiêu hiện tại",
        "Kiểm tra mục tiêu năng lượng",
        "Tôi nên ăn bao nhiêu calo một ngày",
        "Chỉ tiêu kcal hằng ngày",
        "Mục tiêu dinh dưỡng tính theo calo",
        "Ngân sách calo cả ngày của tôi",
        "Mức năng lượng mục tiêu được thiết lập",
    ],

    "food_logging": [
        "Sáng nay tôi ăn 100g thịt bò",
        "Tôi vừa ăn hai quả trứng",
        "Bữa trưa tôi ăn một bát cơm",
        "Tối nay tôi ăn 150g cá hồi",
        "Ghi nhận tôi đã ăn một quả táo",
        "Tôi vừa uống một ly sữa",
        "Thêm 200g thịt gà vào nhật ký ăn uống",
        "Bữa phụ tôi ăn một hộp sữa chua",
        "Tôi đã ăn 50g bánh mì",
        "Ghi lại bữa ăn gồm cơm và thịt luộc",
    ],

    "meal_recommendation": [
        "Gợi ý món ăn cho bữa tối",
        "Tôi nên ăn món gì hôm nay",
        "Đề xuất thực đơn ít calo",
        "Chọn món ăn phù hợp với mục tiêu giảm cân",
        "Tư vấn món ăn cho bữa sáng",
        "Có món nào giàu đạm không",
        "Gợi ý bữa trưa phù hợp",
        "Tìm món ăn trong ngân sách calo",
        "Hãy chọn giúp tôi một món ăn",
        "Đề xuất món ăn từ thực đơn hiện có",
    ],

    "bmi_query": [
        "Chỉ số BMI của tôi là bao nhiêu",
        "Tính BMI cho tôi",
        "Kiểm tra chỉ số khối cơ thể",
        "BMI hiện tại của tôi",
        "Cho biết chỉ số BMI",
        "Tính chỉ số khối cơ thể từ hồ sơ",
        "Xem kết quả BMI của tôi",
        "BMI của tôi đang ở mức nào",
        "Chỉ số khối cơ thể hiện tại",
        "Đánh giá BMI dựa trên cân nặng và chiều cao",
    ],

    "bmr_query": [
        "Chỉ số BMR của tôi là bao nhiêu",
        "Tính BMR cho tôi",
        "Năng lượng trao đổi chất cơ bản của tôi",
        "Kiểm tra chỉ số chuyển hóa cơ bản",
        "Cơ thể tôi cần bao nhiêu năng lượng khi nghỉ ngơi",
        "Xem chỉ số BMR hiện tại",
        "Cho biết mức trao đổi chất cơ bản",
        "Tính năng lượng chuyển hóa cơ bản",
        "BMR mỗi ngày của tôi",
        "Lượng calo cơ thể cần khi nghỉ ngơi hoàn toàn",
    ],

    "tdee_query": [
        "Chỉ số TDEE của tôi là bao nhiêu",
        "Tính TDEE cho tôi",
        "Tổng năng lượng tiêu hao mỗi ngày",
        "Kiểm tra mức tiêu hao năng lượng hằng ngày",
        "Xem chỉ số TDEE hiện tại",
        "Tôi tiêu hao bao nhiêu kcal mỗi ngày",
        "Năng lượng tiêu hao theo mức vận động",
        "Tính tổng năng lượng tiêu hao của tôi",
        "Cho biết TDEE dựa trên hồ sơ",
        "Tổng mức tiêu hao calo bao gồm vận động",
    ],

    "weight_query": [
        "Cân nặng hiện tại của tôi là bao nhiêu",
        "Tôi đang nặng bao nhiêu kg",
        "Kiểm tra cân nặng đã lưu",
        "Xem cân nặng trong hồ sơ",
        "Cho biết trọng lượng cơ thể hiện tại",
        "Cân nặng gần nhất của tôi",
        "Tôi hiện tại nặng bao nhiêu",
        "Đọc thông tin cân nặng cá nhân",
        "Số kg hiện tại trong hồ sơ",
        "Lần gần nhất tôi ghi nhận cân nặng bao nhiêu",
    ],

    "weight_prediction": [
        "Dự đoán cân nặng sau một tuần",
        "Tuần tới tôi sẽ nặng bao nhiêu",
        "Dự báo cân nặng trong tương lai",
        "Ước tính trọng lượng cơ thể sau bảy ngày",
        "Cân nặng của tôi sắp tăng hay giảm",
        "Chạy mô hình dự đoán cân nặng",
        "Dự báo xu hướng cân nặng tuần tới",
        "Tôi có thể thay đổi bao nhiêu kg trong tuần tới",
        "Ước tính cân nặng trong những ngày tiếp theo",
        "Dự đoán trọng lượng cơ thể dựa trên lịch sử",
    ],

    "water_consumed": [
        "Hôm nay tôi đã uống bao nhiêu nước",
        "Tổng lượng nước đã uống",
        "Tôi đã uống bao nhiêu ml nước",
        "Kiểm tra lượng nước đã ghi nhận",
        "Số lít nước tôi đã uống hôm nay",
        "Xem nhật ký nước uống trong ngày",
        "Tổng lượng nước tôi đã nạp",
        "Thống kê nước đã uống hôm nay",
        "Tôi đã bổ sung bao nhiêu nước",
        "Cho biết lượng nước đã uống",
    ],

    "water_remaining": [
        "Tôi còn cần uống bao nhiêu nước",
        "Hôm nay tôi còn thiếu bao nhiêu nước",
        "Cần bổ sung thêm bao nhiêu ml nước",
        "Bao nhiêu nước nữa thì đạt mục tiêu",
        "Lượng nước còn thiếu trong ngày",
        "Tính số ml nước cần uống thêm",
        "Tôi phải uống thêm bao nhiêu lít",
        "Kiểm tra lượng nước còn cần bổ sung",
        "Còn bao nhiêu nước để hoàn thành mục tiêu",
        "Tôi chưa đạt mục tiêu nước bao nhiêu ml",
    ],

    "sleep_duration": [
        "Lần gần nhất tôi ngủ bao nhiêu tiếng",
        "Tối qua tôi ngủ được bao lâu",
        "Tổng thời lượng ngủ gần nhất",
        "Tôi đã ngủ bao nhiêu phút",
        "Kiểm tra số giờ ngủ của tôi",
        "Thời gian ngủ kéo dài bao lâu",
        "Xem thời lượng giấc ngủ gần nhất",
        "Tổng số tiếng tôi đã ngủ",
        "Giấc ngủ đêm qua dài bao nhiêu",
        "Cho biết thời lượng ngủ đã ghi nhận",
    ],

    "sleep_bedtime": [
        "Tối qua tôi đi ngủ lúc mấy giờ",
        "Giờ đi ngủ gần nhất của tôi",
        "Tôi lên giường lúc nào",
        "Kiểm tra thời điểm bắt đầu ngủ",
        "Hôm qua tôi ngủ từ mấy giờ",
        "Xem giờ bắt đầu giấc ngủ",
        "Tôi bắt đầu ngủ lúc nào",
        "Cho biết giờ đi ngủ đã lưu",
        "Giấc ngủ gần nhất bắt đầu khi nào",
        "Thời điểm tôi đi ngủ đêm qua",
    ],

    "sleep_waketime": [
        "Sáng nay tôi thức dậy lúc mấy giờ",
        "Giờ thức dậy gần nhất của tôi",
        "Tôi tỉnh giấc lúc nào",
        "Kiểm tra thời điểm kết thúc giấc ngủ",
        "Sáng nay tôi dậy lúc nào",
        "Xem giờ thức giấc đã ghi nhận",
        "Tôi ngủ đến mấy giờ",
        "Cho biết thời gian thức dậy",
        "Giấc ngủ gần nhất kết thúc khi nào",
        "Thời điểm tôi tỉnh dậy sáng nay",
    ],

    "sleep_score": [
        "Điểm giấc ngủ của tôi là bao nhiêu",
        "Kiểm tra điểm ngủ gần nhất",
        "Giấc ngủ của tôi được bao nhiêu điểm",
        "Xem sleep score của tôi",
        "Điểm chất lượng giấc ngủ gần nhất",
        "Cho biết số điểm ngủ đã ghi nhận",
        "Giấc ngủ đêm qua được chấm mấy điểm",
        "Điểm đánh giá giấc ngủ hiện tại",
        "Kết quả chấm điểm giấc ngủ",
        "Tôi đạt bao nhiêu điểm về giấc ngủ",
    ],

    "activity_tracking": [
        "Hôm nay tôi đã đi bao nhiêu bước",
        "Kiểm tra số bước chân",
        "Tôi đã vận động bao nhiêu phút",
        "Tổng hoạt động thể chất hôm nay",
        "Tôi đã đốt bao nhiêu calo khi tập luyện",
        "Xem dữ liệu vận động trong ngày",
        "Thống kê bước chân của tôi",
        "Tổng thời gian tập thể dục hôm nay",
        "Cho biết số bước đã ghi nhận",
        "Kiểm tra năng lượng đốt cháy khi vận động",
    ],

    "progress_analysis": [
        "Phân tích tiến độ sức khỏe của tôi",
        "Đánh giá thói quen trong tuần qua",
        "So sánh dữ liệu sinh hoạt các ngày",
        "Phân tích xu hướng vận động gần đây",
        "Tổng hợp tiến độ thực hiện mục tiêu",
        "Đánh giá sự thay đổi lối sống",
        "Phân tích dữ liệu sinh hoạt bảy ngày",
        "Tôi đã tiến bộ như thế nào",
        "Khai phá thói quen từ dữ liệu cá nhân",
        "Nhận xét xu hướng sinh hoạt gần đây",
    ],

    "daily_planning": [
        "Lập kế hoạch sinh hoạt cho ngày mai",
        "Sắp xếp lịch trình hôm nay",
        "Tạo thời gian biểu lành mạnh",
        "Lên kế hoạch ăn uống và tập luyện",
        "Thiết kế lịch sinh hoạt cho sinh viên",
        "Giúp tôi phân bổ thời gian trong ngày",
        "Xây dựng lịch ngủ và vận động",
        "Lập lịch trình chăm sóc sức khỏe",
        "Tổ chức các hoạt động trong ngày",
        "Lên kế hoạch cân bằng học tập và nghỉ ngơi",
    ],

    "general_question": [
        "Làm thế nào để sống lành mạnh hơn",
        "Tại sao tôi thường cảm thấy mệt mỏi",
        "Tôi nên cải thiện thói quen sinh hoạt thế nào",
        "Ăn uống cân bằng có lợi ích gì",
        "Tại sao giấc ngủ lại quan trọng",
        "Làm thế nào để giảm căng thẳng",
        "Tôi nên làm gì khi thường xuyên thức khuya",
        "Giải thích vai trò của chất xơ",
        "Tập thể dục mang lại lợi ích gì",
        "Làm sao duy trì lối sống lành mạnh",
    ],
}


# Biến thể ngôn ngữ, không thay đổi ý định
WRAPPERS = [
    "{}",
    "{}?",
    "Bạn ơi, {}",
    "Cho mình hỏi: {}",
    "Giúp mình nhé, {}",
    "AI ơi, {}",
    "Mình muốn biết: {}",
    "{} nhé",
    "{} với",
    "Nhờ bạn hỗ trợ: {}",
]


def normalize(text):
    text = unicodedata.normalize("NFC", text)
    return " ".join(text.strip().lower().split())


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    seen = set()

    for intent, templates in TEMPLATES.items():
        assert len(templates) == 10

        for index, template in enumerate(templates):
            family_id = f"{intent}_{index:02d}"

            for wrapper in WRAPPERS:
                text = wrapper.format(template)
                text = unicodedata.normalize("NFC", text)

                key = normalize(text)

                if key in seen:
                    raise ValueError(f"Duplicate: {text}")

                seen.add(key)

                rows.append({
                    "text": text,
                    "intent": intent,
                    "family_id": family_id,
                    "source": "synthetic_template",
                })

    random.shuffle(rows)

    assert len(rows) == 2000
    assert len(seen) == 2000

    with OUTPUT.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "text",
                "intent",
                "family_id",
                "source",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(row["intent"] for row in rows)

    print("=" * 50)
    print("INTENT V2 DATASET GENERATION")
    print("=" * 50)

    for intent, count in sorted(counts.items()):
        print(f"{intent}: {count}")

    print("=" * 50)
    print(f"Total samples: {len(rows)}")
    print(f"Total intents: {len(counts)}")
    print(f"Unique samples: {len(seen)}")
    print(f"Template families: {len(TEMPLATES) * 10}")
    print("Duplicate samples: 0")
    print(f"Output: {OUTPUT}")
    print("DATASET GENERATION COMPLETED")


if __name__ == "__main__":
    main()