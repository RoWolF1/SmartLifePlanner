import csv
import json
import random
import hashlib
import unicodedata
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "data/benchmark/intent/benchmark.csv"
REPORT = ROOT / "reports/intent_benchmark"

SEED = 42

QUESTIONS = {
    "calorie_remaining": [
        "Giờ ăn thêm 300 kcal thì có vượt mức không, tôi còn bao nhiêu?",
        "Hạn mức ăn uống hôm nay còn lại mấy cal?",
        "Còn dư năng lượng để ăn vặt không?",
        "Từ giờ tới cuối ngày mình được nạp thêm mấy kcal?",
        "con bao nhieu calo de an nua",
        "Phần kcal chưa dùng hết là bao nhiêu?",
        "Check giúp số cal còn dư",
        "Ăn thêm được tối đa bao nhiêu kcal nhỉ?",
        "Sau bữa trưa ngân sách năng lượng còn mấy calo?",
        "Lấy mức cho phép trừ lượng đã nạp giúp mình",
    ],

    "calorie_consumed": [
        "Từ lúc thức dậy đến giờ mình nạp tổng mấy cal?",
        "Cộng năng lượng của tất cả món đã ăn đi",
        "Hôm nay bụng mình đã nhận bao nhiêu kcal rồi?",
        "tong calo da an hom nay",
        "Check tổng kcal đầu vào",
        "Tổng năng lượng của những bữa đã đánh dấu hoàn thành?",
        "Nhật ký thực phẩm hôm nay có tổng bao nhiêu cal?",
        "Tính tới lúc này mình nạp được mấy kcal rồi?",
        "Cộng giúp năng lượng từ sáng tới giờ",
        "Số kcal đã ghi vào nhật ký hôm nay là mấy?",
    ],

    "calorie_target": [
        "App đặt định mức ăn uống của mình là mấy cal một ngày?",
        "Mỗi ngày cần đạt chỉ tiêu năng lượng nào?",
        "Cho mình xem mức kcal được giao theo mục tiêu",
        "muc tieu calo moi ngay",
        "Chỉ tiêu ăn uống cả ngày của mình?",
        "Theo kế hoạch tăng cân thì phải nạp mấy kcal mỗi ngày?",
        "Target kcal đang cài là mấy?",
        "Một ngày được phân bổ tổng cộng bao nhiêu năng lượng?",
        "Để theo đúng kế hoạch thì lượng calo cả ngày cần đạt là mấy?",
        "Xem hạn mức kcal ban đầu trước khi ăn",
    ],

    "food_logging": [
        "Lưu giúp bữa sáng nay gồm 2 trứng và 80g bánh mì",
        "Thêm vào nhật ký 250g khoai lang vừa ăn",
        "Mình mới ăn xong 120g ức gà, ghi lại nha",
        "ghi lai bua trua 1 bat pho ga",
        "Đánh dấu đã ăn một phần cơm cá",
        "Cập nhật thực phẩm đã dùng: 200ml sữa",
        "Vừa ăn 3 miếng đậu phụ, lưu hộ",
        "Cho 90g thịt nạc vào danh sách món đã ăn",
        "Nhập bữa phụ gồm 1 quả lê",
        "Bổ sung 150g mì vào nhật ký thực phẩm",
    ],

    "meal_recommendation": [
        "Bụng đói rồi, chọn giúp món tối phù hợp",
        "Còn 350 kcal thì nên chọn món nào?",
        "Trưa nay có gì ngon mà hợp chế độ ăn không?",
        "goi y mon an sang mai",
        "Chọn giúp một suất ăn nhẹ",
        "Trong danh sách thực đơn có món nào hợp người tập gym?",
        "Mình muốn ăn cá, đề xuất một món đi",
        "Tìm món ít năng lượng cho bữa phụ",
        "Hôm nay đổi sang món gì cho đỡ ngán?",
        "Lựa hộ bữa tối trong giới hạn 450 kcal",
    ],

    "bmi_query": [
        "Chỉ số kg/m2 của mình hiện tại là mấy?",
        "Lấy cân nặng chia bình phương chiều cao giúp mình",
        "BMI cá nhân tính ra được bao nhiêu nhỉ?",
        "tinh bmi cua minh",
        "Check body mass index",
        "Mình đang có chỉ số BMI ở ngưỡng nào?",
        "Từ thông tin chiều cao cân nặng hãy tính BMI",
        "Chỉ số thể trọng BMI trong app là mấy?",
        "Xem kết quả tính BMI theo hồ sơ mới nhất",
        "BMI của mình hiện có giá trị bao nhiêu?",
    ],

    "bmr_query": [
        "Nếu nằm nghỉ cả ngày thì mức chuyển hóa cơ bản là bao nhiêu?",
        "Cơ thể cần mấy calo để duy trì chức năng sống lúc nghỉ?",
        "Cho mình con số basal metabolic rate",
        "bmr cua toi la may",
        "Check năng lượng nền của cơ thể",
        "Chưa tính tập luyện thì chuyển hóa cơ bản là mấy kcal?",
        "Tính mức tiêu hao khi cơ thể nghỉ hoàn toàn",
        "Nhu cầu năng lượng để duy trì hô hấp và tuần hoàn lúc nghỉ?",
        "Mức calo trao đổi chất nền theo hồ sơ là mấy?",
        "Xem giá trị BMR đang được tính",
    ],

    "tdee_query": [
        "Tính cả đi lại và tập luyện thì một ngày đốt mấy cal?",
        "Mức tiêu hao toàn ngày theo cường độ hoạt động?",
        "Cho mình tổng năng lượng tiêu hao sau khi nhân hệ số vận động",
        "tdee hien tai la bao nhieu",
        "Check tổng energy expenditure",
        "Cơ thể dùng hết mấy kcal mỗi ngày tính cả sinh hoạt?",
        "Mức tiêu hao gồm cả chuyển hóa nền và hoạt động là mấy?",
        "Tính lượng năng lượng duy trì theo mức vận động hiện tại",
        "Một ngày mình tiêu tốn tổng cộng mấy kcal?",
        "Xem giá trị TDEE mới nhất trong hồ sơ",
    ],

    "weight_query": [
        "Lần cuối đứng lên cân mình được ghi mấy ký?",
        "Số cân đang lưu trong app là gì?",
        "Hiện mình có trọng lượng bao nhiêu?",
        "minh dang nang may kg",
        "Check weight hiện tại",
        "Hồ sơ thể trạng ghi mình mấy ký?",
        "Bản ghi cân đo mới nhất có giá trị nào?",
        "Cho xem số cân đã nhập lần trước",
        "Thông tin trọng lượng mới nhất là mấy kilogram?",
        "Cân nặng đang được hệ thống sử dụng là bao nhiêu?",
    ],

    "weight_prediction": [
        "Giữ chế độ hiện tại thì 7 ngày nữa cân sẽ chỉ mấy ký?",
        "Số cân dự kiến vào tuần kế tiếp là gì?",
        "Ước lượng cân nặng tương lai từ nhật ký của mình",
        "du bao can nang 7 ngay toi",
        "Mô hình ML dự kiến mình nặng mấy kg tuần sau?",
        "Theo đà hiện tại số cân sẽ biến động thế nào trong tuần tới?",
        "Bảy ngày nữa có khả năng tăng thêm mấy ký?",
        "Cho mình kết quả ước lượng trọng lượng tương lai",
        "Từ các lần cân trước hãy dự báo lần cân tuần sau",
        "Nếu sinh hoạt không đổi thì tuần tới số cân khoảng bao nhiêu?",
    ],

    "water_consumed": [
        "Từ sáng mình đã nạp tổng mấy ml chất lỏng được ghi nhận?",
        "Cộng những lần uống nước trong nhật ký hôm nay",
        "Đến giờ uống được mấy lít rồi nhỉ?",
        "hom nay uong duoc may ml nuoc",
        "Check tổng hydration đã ghi",
        "Bình nước hôm nay đã được ghi nhận tổng bao nhiêu ml?",
        "Lượng nước tích lũy hiện giờ là mấy?",
        "Mình đã hoàn thành bao nhiêu lít nước trong ngày?",
        "Cho xem tổng dung tích nước đã uống",
        "Tổng các bản ghi bổ sung nước hôm nay?",
    ],

    "water_remaining": [
        "Cần thêm mấy cốc nước mới chạm chỉ tiêu?",
        "Từ giờ phải nạp thêm mấy ml để đủ mục tiêu nước?",
        "Phần nước chưa đạt còn bao nhiêu?",
        "con thieu may ml nuoc",
        "Check số ml cần bổ sung tiếp",
        "Mình phải uống thêm mấy lít nữa?",
        "Lấy chỉ tiêu nước trừ lượng đã ghi giúp mình",
        "Bao nhiêu nước nữa thì hoàn thành kế hoạch hôm nay?",
        "Đến tối cần bổ sung thêm lượng nước bao nhiêu?",
        "Cho biết phần dung tích nước còn thiếu",
    ],

    "sleep_duration": [
        "Đêm vừa rồi mình chợp mắt được tổng cộng mấy tiếng?",
        "Từ lúc vào giấc tới khi tỉnh là bao nhiêu phút?",
        "Giấc ngủ gần nhất kéo dài bao lâu vậy?",
        "dem qua ngu duoc may tieng",
        "Check tổng sleep time",
        "Mình có ngủ đủ 8 tiếng không, thực tế được mấy tiếng?",
        "Khoảng cách giữa giờ ngủ và giờ dậy là bao lâu?",
        "Lần ngủ mới nhất có tổng cộng mấy phút?",
        "Cho xem số giờ thực tế đã ngủ",
        "Đêm trước mình nghỉ được mấy tiếng tất cả?",
    ],

    "sleep_bedtime": [
        "Đêm vừa rồi mình bắt đầu chợp mắt khi nào?",
        "Mốc giờ vào giấc gần đây nhất là gì?",
        "Hôm qua mình lên giường lúc mấy giờ nhỉ?",
        "toi qua di ngu luc may gio",
        "Check giờ bắt đầu sleep log",
        "App lưu thời điểm mình bắt đầu ngủ là khi nào?",
        "Cho xem mốc khởi đầu giấc ngủ đêm trước",
        "Đêm qua mình bắt đầu nghỉ lúc mấy giờ?",
        "Giờ vào giấc đã ghi nhận gần nhất?",
        "Lần ngủ mới đây bắt đầu vào thời điểm nào?",
    ],

    "sleep_waketime": [
        "Hôm nay mình mở mắt vào giờ nào?",
        "Mốc kết thúc lần ngủ mới nhất là khi nào?",
        "Sáng vừa rồi mình ra khỏi giường lúc mấy giờ?",
        "sang nay day luc may gio",
        "Check giờ wake up trong app",
        "Lần ngủ đêm trước kết thúc vào thời điểm nào?",
        "App ghi giờ mình tỉnh giấc là mấy giờ?",
        "Mình đã dậy vào lúc nào sáng nay nhỉ?",
        "Cho xem mốc thức giấc đã lưu",
        "Thời điểm tỉnh ngủ gần đây nhất?",
    ],

    "sleep_score": [
        "Đêm qua app chấm chất lượng ngủ được mấy trên 100?",
        "Kết quả chấm điểm nghỉ ngơi mới nhất là gì?",
        "Lần ngủ vừa rồi có score bao nhiêu?",
        "diem ngu dem qua la may",
        "Check điểm sleep quality",
        "Mình được đánh giá mấy điểm cho giấc ngủ?",
        "Cho xem điểm chất lượng đêm vừa rồi",
        "Hệ thống xếp điểm ngủ gần nhất là mấy?",
        "Điểm số đánh giá lần ngủ trước?",
        "Mức điểm giấc ngủ hiện ghi nhận bao nhiêu?",
    ],

    "activity_tracking": [
        "Từ sáng mình đã đi bộ được mấy bước tất cả?",
        "Các bài tập hôm nay cộng lại đốt mấy kcal?",
        "Tổng thời gian đã dành cho vận động trong ngày?",
        "hom nay di duoc may buoc",
        "Check step count hiện giờ",
        "Những buổi tập đã ghi hôm nay dài tổng cộng mấy phút?",
        "Cho xem năng lượng tiêu hao riêng từ tập thể dục",
        "Nhật ký hôm nay có bao nhiêu phút vận động?",
        "Cộng số bước từ các lần đi bộ đã lưu",
        "Hôm nay đã hoàn thành mấy phút tập luyện?",
    ],

    "progress_analysis": [
        "Dựa trên nhật ký hai tuần hãy nhận xét mình tiến triển ra sao",
        "Mức vận động tuần này tốt hơn tuần trước không?",
        "Tìm những kiểu sinh hoạt lặp lại trong lịch sử của mình",
        "phan tich tien do 7 ngay gan day",
        "Đối chiếu các chỉ số sức khỏe theo từng tuần",
        "Nhìn lại nhật ký xem thói quen nào đang đi xuống",
        "Từ dữ liệu đã lưu hãy tìm sự thay đổi về sinh hoạt",
        "Cho biết xu hướng cải thiện qua các bản ghi gần đây",
        "Mục tiêu tuần trước và tuần này đạt khác nhau thế nào?",
        "Tổng hợp biến động ăn ngủ và vận động từ lịch sử",
    ],

    "daily_planning": [
        "Mai có lớp buổi sáng, bố trí lịch sinh hoạt hộ mình",
        "Chia các khung giờ cho học bài ăn uống và tập luyện",
        "Tạo timeline cho một ngày làm việc ở nhà",
        "lap lich sinh hoat ngay mai",
        "Sắp xếp giúp lịch từ 6h sáng đến 10h tối",
        "Lên lịch ngày mai có cả thời gian nghỉ giữa giờ",
        "Mình bận học cả chiều, thiết kế thời gian biểu đi",
        "Phân chia công việc và nghỉ ngơi theo từng giờ",
        "Tạo lịch cho ngày cuối tuần lành mạnh",
        "Bố trí giờ ăn ngủ và học bài cho ngày tới",
    ],

    "general_question": [
        "Chất béo không bão hòa có ích gì?",
        "Vì sao ăn nhiều chất xơ lại tốt cho tiêu hóa?",
        "Tinh bột cung cấp gì cho cơ thể?",
        "tai sao can ngu du giac",
        "Uống nước đều đặn có lợi như thế nào?",
        "Nên làm gì để bớt căng thẳng khi học?",
        "Tác dụng của vitamin C là gì?",
        "Vì sao ngồi lâu không tốt cho sức khỏe?",
        "Làm sao hình thành thói quen ăn uống điều độ?",
        "Cơ thể sử dụng chất đạm để làm gì?",
    ],
}


def normalize(text):

    text = unicodedata.normalize(
        "NFC", str(text)
    )

    return " ".join(
        text.lower().strip().split()
    )


def main():

    rng = random.Random(SEED)

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT.mkdir(
        parents=True,
        exist_ok=True
    )

    rows = []
    seen = set()

    assert len(QUESTIONS) == 20

    for intent, questions in QUESTIONS.items():

        assert len(questions) == 10, intent

        for index, question in enumerate(
            questions, start=1
        ):

            key = normalize(question)

            assert key not in seen, question

            seen.add(key)

            rows.append({
                "benchmark_id": (
                    f"{intent}_{index:02d}"
                ),
                "text": question,
                "intent": intent,
                "source": "ai_authored_benchmark",
                "review_status": "pending",
            })

    assert len(rows) == 200

    # Check exact overlap against both versions

    overlaps = {}

    for version in ["intent_v2", "intent_v21"]:

        dataset_path = (
            ROOT / "data/raw"
            / version / "intents.csv"
        )

        assert dataset_path.exists(), (
            f"Missing dataset: {dataset_path}"
        )

        with dataset_path.open(
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            dataset_texts = {
                normalize(row["text"])
                for row in reader
            }

        overlap = seen & dataset_texts

        overlaps[version] = len(overlap)

        assert not overlap, (
            f"Exact overlap: {version}: {overlap}"
        )

    rng.shuffle(rows)

    distribution = Counter(
        row["intent"] for row in rows
    )

    assert len(distribution) == 20

    assert all(
        count == 10
        for count in distribution.values()
    )

    with OUTPUT.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "benchmark_id",
                "text",
                "intent",
                "source",
                "review_status",
            ],
        )

        writer.writeheader()
        writer.writerows(rows)

    report = {
        "benchmark_version": "1.0",
        "total_samples": len(rows),
        "total_intents": 20,
        "samples_per_intent": 10,
        "unique_samples": len(seen),
        "duplicate_samples": 0,
        "random_seed": SEED,
        "source": "ai_authored_benchmark",
        "human_review": "pending",
        "exact_text_overlap": overlaps,
        "used_for_training": False,
        "class_distribution": dict(distribution),
        "sha256": hashlib.sha256(
            OUTPUT.read_bytes()
        ).hexdigest(),
    }

    with (
        REPORT / "benchmark_info.json"
    ).open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("=" * 60)
    print("INTENT BENCHMARK GENERATION")
    print("=" * 60)

    for intent, count in sorted(
        distribution.items()
    ):

        print(f"{intent}: {count}")

    print("=" * 60)
    print("Total samples: 200")
    print("Total intents: 20")
    print("Samples per intent: 10")
    print("Duplicate samples: 0")
    print("[PASS] No exact overlap with v2.0")
    print("[PASS] No exact overlap with v2.1")
    print("Human review: PENDING")
    print(f"Output: {OUTPUT}")
    print("BENCHMARK GENERATION COMPLETED")


if __name__ == "__main__":
    main()
