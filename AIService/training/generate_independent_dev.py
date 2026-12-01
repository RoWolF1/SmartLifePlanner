import csv
import json
import hashlib
from pathlib import Path
from collections import Counter

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents
)

ROOT = Path(__file__).resolve().parents[1]

BASE = ROOT / "data/benchmark/intent_independent"

DEV_PATH = BASE / "development/development.csv"
FINAL_PATH = BASE / "final/final.csv"

REPORT_DIR = ROOT / "reports/intent_independent"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# 1. SINGLE INTENT DATASET
# ==================================================
# Each intent:
# 3 natural
# 2 accent-free
# 1 typo
# 1 abbreviation
# 1 complex
# ==================================================

SINGLE = {

    "activity_tracking": [
        "Từ lúc ra khỏi nhà đến giờ mình đi được mấy bước rồi?",
        "Kiểm tra giúp mức vận động đã ghi nhận trong ngày",
        "Buổi tập hôm nay đã tiêu hao bao nhiêu năng lượng?",
        "tu sang den gio minh di bo duoc may buoc",
        "kiem tra luong nang luong dot khi tap hom nay",
        "Hôm nay mình vận độg được bao nhiêu phút?",
        "Check số bước hn giúp mình",
        "Nếu chỉ xét các hoạt động đã lưu trong nhật ký hôm nay thì tổng thời gian vận động của tôi là bao nhiêu?"
    ],

    "bmi_query": [
        "Với chiều cao cân nặng hiện tại thì BMI của mình là mấy?",
        "Chỉ số khối cơ thể trong hồ sơ của tôi đang ở mức nào?",
        "Xem hộ mình chỉ số BMI mới nhất",
        "chi so khoi co the hien gio cua minh la bao nhieu",
        "dua vao chieu cao va can nang tinh bmi ho toi",
        "Kiểm tra chỉ số khối cơ thễ giúp mình",
        "BMI hiện tại bn vậy?",
        "Sau khi cập nhật cân nặng mới trong hồ sơ thì chỉ số khối cơ thể của tôi được tính ra sao?"
    ],

    "bmr_query": [
        "Cơ thể mình cần bao nhiêu năng lượng để duy trì sự sống khi nghỉ ngơi?",
        "Cho mình xem mức chuyển hóa cơ bản hiện tại",
        "Nếu nằm nghỉ cả ngày thì cơ thể cần bao nhiêu calo cho chức năng sống cơ bản?",
        "muc chuyen hoa co ban cua toi hien tai la may",
        "co the can bao nhieu calo khi nghi ngoi hoan toan",
        "Chỉ số chuyễn hóa cơ bản của mình là bao nhiêu?",
        "BMR của mk bn kcal?",
        "Không tính hoạt động thể chất và các sinh hoạt trong ngày thì nhu cầu năng lượng cơ bản của cơ thể tôi là bao nhiêu?"
    ],

    "calorie_consumed": [
        "Cộng năng lượng từ những món mình đã ăn hôm nay giúp mình",
        "Nhật ký ăn uống đang ghi nhận tổng cộng bao nhiêu calo?",
        "Từ bữa sáng đến giờ mình nạp vào cơ thể bao nhiêu năng lượng?",
        "tong calo tu cac bua da an hom nay la may",
        "nhat ky an uong ghi nhan bao nhieu kcal roi",
        "Tôi đã tiêu thụ bao nhiêu caloo từ đồ ăn hôm nay?",
        "Tổng kcal đã ăn hn bn?",
        "Chỉ cộng những bữa được đánh dấu đã ăn và bỏ qua các món dự kiến thì tổng năng lượng nạp hôm nay là bao nhiêu?"
    ],

    "calorie_remaining": [
        "Sau bữa trưa mình còn dư bao nhiêu calo để ăn tối?",
        "Mình còn bao nhiêu năng lượng được phép nạp trong ngày?",
        "Xem phần calo chưa sử dụng trong mục tiêu hôm nay",
        "an them bao nhieu kcal thi cham muc tieu hom nay",
        "sau cac bua da an minh con du bao nhieu calo",
        "Mình còn được nạpp thêm bao nhiêu calo?",
        "Còn bn kcal để ăn tối?",
        "Lấy giới hạn năng lượng hôm nay trừ đi toàn bộ lượng đã nạp thì tôi còn được ăn thêm bao nhiêu?"
    ],

    "calorie_target": [
        "Mức năng lượng mình cần hướng tới mỗi ngày là bao nhiêu?",
        "Ứng dụng đang đặt giới hạn calo nào cho mình?",
        "Theo mục tiêu cân nặng hiện tại thì mỗi ngày mình nên nạp bao nhiêu calo?",
        "muc tieu nang luong moi ngay cua minh la may kcal",
        "he thong dat gioi han calo hang ngay bao nhieu",
        "Mục tiêuu calo mỗi ngày của tôi là bao nhiêu?",
        "Target kcal/ngày của mk?",
        "Dựa trên mục tiêu thay đổi cân nặng đã chọn trong hồ sơ thì tổng năng lượng cần nạp mỗi ngày được thiết lập ở mức nào?"
    ],

    "daily_planning": [
        "Sắp xếp cho mình lịch sinh hoạt ngày mai có cả giờ nghỉ",
        "Mình học cả buổi chiều nên cần một thời gian biểu hợp lý",
        "Lên lịch ăn uống tập luyện và nghỉ ngơi cho ngày chủ nhật",
        "sap xep lich sinh hoat ngay mai giup minh",
        "lap thoi gian bieu cho ngay co lich hoc buoi sang",
        "Giúp mình lập kế hoạh sinh hoạt ngày mai",
        "Lên TKB ăn ngủ tập cho mai",
        "Ngày mai tôi có lớp từ tám giờ đến mười hai giờ và muốn dành buổi chiều để vận động, hãy sắp xếp thời gian biểu phù hợp"
    ],

    "food_logging": [
        "Ghi vào nhật ký bữa sáng hai quả trứng và một lát bánh mì",
        "Thêm 120g ức gà vào bữa trưa đã ăn của mình",
        "Mình vừa uống một cốc sữa đậu nành 200ml, lưu lại nhé",
        "ghi lai bua toi gom 80g tom va mot bat com",
        "them vao nhat ky mon khoai lang 150g vua an",
        "Lưu giúp bữa trưa mình vừa ănn 100g cá thu",
        "Log bữa sáng 2 trứng 1 ly sữa",
        "Trong bữa phụ lúc ba giờ chiều tôi đã ăn một quả táo và 30g hạt điều, hãy ghi nhận cả hai món vào nhật ký"
    ],

    "general_question": [
        "Tại sao chất xơ lại quan trọng với hệ tiêu hóa?",
        "Ăn rau trước khi ăn cơm có lợi ích gì?",
        "Vì sao cơ thể cần bổ sung đủ protein?",
        "tai sao nen an da dang cac loai rau",
        "chat beo khong bao hoa co vai tro gi",
        "Chất xơ hòa tann có tác dụng gì?",
        "Carb phức là gì vậy?",
        "Tôi muốn hiểu sự khác biệt giữa đường tự nhiên trong trái cây và đường được thêm vào thực phẩm chế biến"
    ],

    "meal_recommendation": [
        "Gợi ý món trưa dễ chuẩn bị mà không quá nhiều dầu mỡ",
        "Tối nay nên chọn món gì để phù hợp mục tiêu giảm cân?",
        "Có món ăn sáng nào giàu đạm mà chế biến nhanh không?",
        "goi y mon an toi phu hop ngan sach calo con lai",
        "chon giup minh mot mon trua it dau mo",
        "Gợi ý món ăn tốii nhẹ bụng cho mình",
        "Suggest món tối ít kcal",
        "Với phần năng lượng còn lại trong ngày và sở thích ăn cá, hãy chọn cho tôi một bữa tối phù hợp từ thực đơn hiện có"
    ],

    "progress_analysis": [
        "So sánh mức vận động của mình giữa hai tuần gần đây",
        "Thói quen ăn uống trong tháng này thay đổi như thế nào?",
        "Nhìn lại nhật ký để xem mình duy trì mục tiêu có đều không",
        "so sanh thoi quen sinh hoat giua hai tuan gan day",
        "phan tich nhung thay doi trong nhat ky suc khoe thang nay",
        "Đánh giá tiến độ duy trì thói quenn của mình tuần qua",
        "Review tiến độ 7 ngày qua",
        "Dựa vào lịch sử đã ghi nhận, hãy phân tích xem những ngày tôi vận động ít có thường đi kèm thời lượng ngủ thấp hơn không"
    ],

    "sleep_bedtime": [
        "Đêm qua mình bắt đầu ngủ lúc mấy giờ?",
        "Nhật ký ghi giờ lên giường gần nhất của mình là lúc nào?",
        "Xem lại thời điểm bắt đầu giấc ngủ tối qua",
        "nhat ky luu thoi diem minh chim vao giac ngu toi qua la luc nao",
        "gio di ngu gan nhat trong nhat ky la luc nao",
        "Tối qua mình đi ngũ lúc mấy giờ?",
        "Check giờ ngủ đêm qua",
        "Trong bản ghi giấc ngủ gần nhất, thời điểm bắt đầu ngủ của tôi được lưu vào giờ nào?"
    ],

    "sleep_duration": [
        "Giấc ngủ gần nhất của mình kéo dài bao lâu?",
        "Đêm vừa rồi mình ngủ tổng cộng mấy tiếng?",
        "Kiểm tra tổng số phút ngủ được ghi nhận",
        "minh da ngu duoc tong cong bao nhieu phut trong dem vua roi",
        "tong so phut ngu dem vua roi la may",
        "Đêm qua mình ngũ được bao nhiêu tiếng?",
        "Hqua ngủ đc mấy h?",
        "Dựa vào bản ghi thời điểm bắt đầu và kết thúc giấc ngủ gần nhất, tổng thời gian ngủ của tôi là bao nhiêu?"
    ],

    "sleep_score": [
        "Giấc ngủ đêm qua được hệ thống chấm bao nhiêu điểm?",
        "Điểm chất lượng giấc ngủ gần đây của mình thế nào?",
        "Xem mức đánh giá giấc ngủ mới nhất",
        "diem chat luong giac ngu dem qua la bao nhieu",
        "he thong cham giac ngu gan nhat bao nhieu diem",
        "Điểm chât lượng giấc ngủ của tôi là bao nhiêu?",
        "Sleep score hn bn?",
        "Theo bản ghi giấc ngủ mới nhất trong hệ thống, tôi nhận được bao nhiêu điểm đánh giá chất lượng ngủ?"
    ],

    "sleep_waketime": [
        "Sáng nay nhật ký ghi mình thức dậy lúc nào?",
        "Giờ kết thúc giấc ngủ gần nhất là mấy giờ?",
        "Kiểm tra thời điểm mình tỉnh dậy sáng nay",
        "sang nay minh thuc day luc may gio vay",
        "gio ket thuc giac ngu gan nhat la luc nao",
        "Sáng nay mình thức dậyy lúc mấy giờ?",
        "Check giờ dậy hn",
        "Trong lần ghi nhận giấc ngủ gần nhất, thời điểm tôi kết thúc giấc ngủ và thức dậy là khi nào?"
    ],

    "tdee_query": [
        "Tổng nhu cầu năng lượng tính cả vận động của mình là bao nhiêu?",
        "Cho mình xem mức tiêu hao năng lượng toàn ngày theo hồ sơ",
        "Với mức hoạt động hiện tại thì cơ thể mình tiêu hao bao nhiêu calo mỗi ngày?",
        "tong nang luong tieu hao moi ngay tinh ca van dong la may",
        "kiem tra tdee theo muc hoat dong hien tai",
        "Tổng năng lượng tiêu haoo mỗi ngày là bao nhiêu?",
        "TDEE mk bn kcal/ngày?",
        "Nếu tính cả chuyển hóa cơ bản và mức độ hoạt động thể chất đã khai báo thì tổng nhu cầu năng lượng hằng ngày của tôi là bao nhiêu?"
    ],

    "water_consumed": [
        "Từ sáng tới giờ mình đã uống tổng cộng bao nhiêu nước?",
        "Nhật ký nước hôm nay đang ghi nhận mấy lít rồi?",
        "Cộng tất cả lần uống nước đã lưu trong ngày giúp mình",
        "tong luong nuoc da uong tu sang den gio la may ml",
        "nhat ky nuoc hom nay ghi nhan duoc may lit",
        "Hôm nay mình đã uốg được bao nhiêu nước?",
        "Tổng ml nước đã uống hn?",
        "Nếu cộng toàn bộ các lần uống nước được ghi nhận từ đầu ngày đến hiện tại thì tôi đã uống được bao nhiêu mililit?"
    ],

    "water_remaining": [
        "Mình cần uống thêm bao nhiêu nước để đủ mục tiêu?",
        "Chỉ tiêu uống nước hôm nay còn thiếu mấy cốc?",
        "Từ giờ đến cuối ngày mình cần bổ sung thêm mấy ml nước?",
        "con thieu bao nhieu ml nuoc de du chi tieu",
        "can uong them may lit nuoc nua trong ngay",
        "Mình còn thiếuu bao nhiêu nước so với mục tiêu?",
        "Còn bn ml nước phải uống?",
        "Sau khi trừ lượng nước đã ghi nhận trong ngày khỏi mục tiêu uống nước, tôi còn cần bổ sung bao nhiêu mililit?"
    ],

    "weight_prediction": [
        "Theo dữ liệu hiện có thì cân nặng của mình tuần tới sẽ thế nào?",
        "Ước tính số cân của mình sau bảy ngày nữa",
        "Cân nặng có khả năng tăng hay giảm trong tuần tiếp theo?",
        "du doan can nang cua minh sau bay ngay nua",
        "tuan toi can nang cua minh co xu huong the nao",
        "Dự đoáan cân nặng của mình trong bảy ngày tới",
        "Predict cân nặng sau 7d",
        "Nếu sử dụng lịch sử cân nặng và sinh hoạt hiện có làm đầu vào thì mô hình dự báo cân nặng của tôi sau bảy ngày là bao nhiêu?"
    ],

    "weight_query": [
        "Lần cân gần nhất mình được bao nhiêu kilogram?",
        "Hồ sơ hiện đang lưu cân nặng của mình là mấy cân?",
        "Cho mình xem số cân mới nhất đã ghi nhận",
        "lan can gan nhat minh nang bao nhieu kg",
        "ho so dang luu can nang cua minh la may",
        "Cân nặg hiện tại trong hồ sơ là bao nhiêu?",
        "Check cân nặng hiện tại bn kg",
        "Không cần dự báo trong tương lai, tôi chỉ muốn biết giá trị cân nặng mới nhất đã được lưu trong hệ thống"
    ]
}


# ==================================================
# 2. OUT-OF-DOMAIN
# ==================================================

OOD = [
    "Viết thuật toán sắp xếp nhanh bằng Java",
    "Hướng dẫn cài driver cho card đồ họa",
    "Giải phương trình bậc hai này giúp mình",
    "Dịch một đoạn văn tiếng Anh sang tiếng Việt",
    "Tạo hiệu ứng chuyển cảnh trong Unity",
    "Tư vấn chọn bàn phím cơ để lập trình",
    "Viết email xin nghỉ học ngày mai",
    "Giải thích cách hoạt động của giao thức TCP",
    "Làm sao để đổi mật khẩu wifi?",
    "Tạo truy vấn SQL tìm sinh viên điểm cao",
    "Hướng dẫn sửa lỗi màn hình máy tính",
    "Tóm tắt nội dung một bộ phim khoa học viễn tưởng",
    "Giúp tôi thiết kế logo cho cửa hàng",
    "Cách tạo branch mới trong Git",
    "viet chuong trinh tinh giai thua bang python",
    "tim cach cai dat may in tren windows",
    "Soạn bài thuyết trình về lịch sử máy tính",
    "Giải thích nguyên lý hoạt động của động cơ điện",
    "Hướng dẫn làm hiệu ứng chữ trong PowerPoint",
    "Tính lãi suất tiết kiệm ngân hàng"
]


# ==================================================
# 3. MULTI-INTENT
# ==================================================
# text, primary intent, secondary intent
# ==================================================

MULTI = [

    (
        "Xem lượng calo đã ăn rồi tính phần còn được nạp",
        "calorie_consumed",
        "calorie_remaining"
    ),
    (
        "Kiểm tra BMI và BMR hiện tại của mình",
        "bmi_query",
        "bmr_query"
    ),
    (
        "Tính tổng nước đã uống và lượng nước còn thiếu",
        "water_consumed",
        "water_remaining"
    ),
    (
        "Cho mình biết giờ đi ngủ và giờ thức dậy gần nhất",
        "sleep_bedtime",
        "sleep_waketime"
    ),
    (
        "Xem thời lượng ngủ và điểm chất lượng giấc ngủ",
        "sleep_duration",
        "sleep_score"
    ),
    (
        "Gợi ý món tối rồi lập lịch sinh hoạt ngày mai",
        "meal_recommendation",
        "daily_planning"
    ),
    (
        "Kiểm tra cân nặng hiện tại và dự báo sau một tuần",
        "weight_query",
        "weight_prediction"
    ),
    (
        "Xem số bước hôm nay và tổng lượng nước đã uống",
        "activity_tracking",
        "water_consumed"
    ),
    (
        "Cho mình biết TDEE và mục tiêu calo mỗi ngày",
        "tdee_query",
        "calorie_target"
    ),
    (
        "Ghi lại 100g thịt bò vừa ăn và xem BMI hiện tại",
        "food_logging",
        "bmi_query"
    ),
    (
        "Phân tích tiến độ tháng này và lên lịch cho ngày mai",
        "progress_analysis",
        "daily_planning"
    ),
    (
        "Kiểm tra giờ thức dậy rồi xem hôm nay còn được ăn bao nhiêu",
        "sleep_waketime",
        "calorie_remaining"
    ),
    (
        "Giải thích vai trò protein và xem chỉ số BMR của mình",
        "general_question",
        "bmr_query"
    ),
    (
        "Xem số cân gần nhất và tổng số bước trong ngày",
        "weight_query",
        "activity_tracking"
    ),
    (
        "kiem tra bmi va luong nuoc con thieu",
        "bmi_query",
        "water_remaining"
    ),
    (
        "tinh tdee va xem tong calo da an hom nay",
        "tdee_query",
        "calorie_consumed"
    ),
    (
        "Ghi bữa sáng một quả chuối và gợi ý món trưa",
        "food_logging",
        "meal_recommendation"
    ),
    (
        "Xem giờ đi ngủ tối qua và dự đoán cân nặng tuần tới",
        "sleep_bedtime",
        "weight_prediction"
    ),
    (
        "Kiểm tra mục tiêu calo và điểm ngủ gần nhất",
        "calorie_target",
        "sleep_score"
    ),
    (
        "Phân tích tiến độ vận động tuần này và xem thời lượng ngủ đêm qua",
        "progress_analysis",
        "sleep_duration"
    )
]


# ==================================================
# 4. AMBIGUOUS
# ==================================================

AMBIGUOUS = [
    "Hôm nay mình còn bao nhiêu vậy?",
    "Chỉ số của mình có ổn không?",
    "Kiểm tra giúp cái hôm qua",
    "Mình cần bổ sung thêm bao nhiêu?",
    "Tính lại cho mình với",
    "Mức hiện tại là bao nhiêu?",
    "Cái này có phù hợp với mình không?",
    "Mình đã đủ chưa nhỉ?",
    "Hôm nay có tốt hơn không?",
    "Xem giúp phần còn thiếu",
    "Mình nên thay đổi thế nào?",
    "Kết quả vừa rồi là mấy?",
    "Còn phải làm thêm gì không?",
    "Mục tiêu của mình thế nào rồi?",
    "hom nay minh duoc bao nhieu",
    "con thieu may nua vay",
    "Check giúp mình cái chỉ số đó",
    "Mình muốn xem lại thông tin",
    "Như vậy có nhiều quá không?",
    "Giúp mình tính phần đó nhé"
]


# ==================================================
# 5. UTILITIES
# ==================================================

STYLES = [
    "natural",
    "natural",
    "natural",
    "accent_free",
    "accent_free",
    "typo",
    "abbreviation",
    "complex"
]


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        return list(reader), reader.fieldnames


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def canonical(text):

    text = normalize_text(text)

    text = remove_vietnamese_accents(text)

    # Remove punctuation for stricter duplicate checks
    text = "".join(
        char if char.isalnum() else " "
        for char in text
    )

    return " ".join(text.split())


def detect_style(text):

    normalized = normalize_text(text)

    if normalized == remove_vietnamese_accents(normalized):
        return "accent_free"

    return "natural"


# ==================================================
# 6. BUILD QUESTIONS
# ==================================================

def build_questions():

    questions = {}

    assert len(SINGLE) == 20
    assert len(OOD) == 20
    assert len(MULTI) == 20
    assert len(AMBIGUOUS) == 20

    for intent, texts in SINGLE.items():

        assert len(texts) == 8

        for index, text in enumerate(texts, 1):

            style = STYLES[index - 1]

            if style == "accent_free":

                assert text == remove_vietnamese_accents(text)

            sample_id = (
                f"DEV_{intent}_{index:03d}"
            )

            questions[sample_id] = {
                "text": text,
                "sample_type": "single",
                "intent": intent,
                "secondary_intent": "",
                "language_style": style,
                "expected_action": "route"
            }

    for index, text in enumerate(OOD, 1):

        questions[f"DEV_OOD_{index:03d}"] = {
            "text": text,
            "sample_type": "ood",
            "intent": "unknown",
            "secondary_intent": "",
            "language_style": detect_style(text),
            "expected_action": "reject_ood"
        }

    for index, item in enumerate(MULTI, 1):

        text, intent, secondary = item

        assert intent in SINGLE
        assert secondary in SINGLE
        assert intent != secondary

        questions[f"DEV_MULTI_{index:03d}"] = {
            "text": text,
            "sample_type": "multi",
            "intent": intent,
            "secondary_intent": secondary,
            "language_style": detect_style(text),
            "expected_action": "clarify"
        }

    for index, text in enumerate(AMBIGUOUS, 1):

        questions[f"DEV_AMB_{index:03d}"] = {
            "text": text,
            "sample_type": "ambiguous",
            "intent": "unknown",
            "secondary_intent": "",
            "language_style": detect_style(text),
            "expected_action": "clarify"
        }

    assert len(questions) == 220

    return questions


# ==================================================
# 7. DATA LEAKAGE CHECK
# ==================================================

def check_leakage(questions):

    source_paths = [

        ROOT / "data/raw/intent_v2/intents.csv",

        ROOT / "data/raw/intent_v21/intents.csv",

        ROOT / "data/raw/intent_v22/intents.csv",

        ROOT / "data/raw/intent_v23/intents.csv",

        ROOT / "data/benchmark/intent/benchmark.csv"
    ]

    seen = {}

    conflicts = []

    # Internal duplicates

    for sample_id, question in questions.items():

        key = canonical(question["text"])

        if key in seen:

            conflicts.append({
                "sample_id": sample_id,
                "text": question["text"],
                "matched_source": "development",
                "matched_text": seen[key]
            })

        seen[key] = question["text"]

    # Compare against previous datasets

    for path in source_paths:

        if not path.exists():

            raise FileNotFoundError(path)

        rows, columns = read_csv(path)

        assert "text" in columns

        old_texts = {

            canonical(row["text"]): row["text"]

            for row in rows
        }

        count = 0

        for sample_id, question in questions.items():

            key = canonical(question["text"])

            if key in old_texts:

                count += 1

                conflicts.append({
                    "sample_id": sample_id,
                    "text": question["text"],
                    "matched_source": str(path),
                    "matched_text": old_texts[key]
                })

        print(
            f"{path.parent.name:20} | "
            f"{len(rows):5} samples | "
            f"overlap: {count}"
        )

    conflict_path = (
        REPORT_DIR / "development_conflicts.csv"
    )

    with conflict_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "sample_id",
                "text",
                "matched_source",
                "matched_text"
            ]
        )

        writer.writeheader()
        writer.writerows(conflicts)

    if conflicts:

        print(f"[FAIL] Found {len(conflicts)} conflicts")
        print(f"Details: {conflict_path}")

        raise ValueError(
            "Resolve duplicate questions before saving."
        )

    print("[PASS] No checked text overlap")

    return len(conflicts)


# ==================================================
# 8. MAIN PIPELINE
# ==================================================

def main():

    print("=" * 70)
    print("SMARTLIFEPLANNER - DEVELOPMENT BENCHMARK")
    print("=" * 70)

    rows, columns = read_csv(DEV_PATH)

    assert len(rows) == 220

    # Protect existing manually entered questions

    if any(row["text"].strip() for row in rows):

        raise RuntimeError(
            "Development already contains questions. "
            "Generation stopped to prevent overwriting."
        )

    final_hash_before = sha256_file(FINAL_PATH)

    questions = build_questions()

    template_ids = {
        row["sample_id"]
        for row in rows
    }

    assert len(template_ids) == 220
    assert template_ids == set(questions)

    print("[PASS] Template IDs verified")

    print("\nDATA LEAKAGE CHECK")

    conflict_count = check_leakage(questions)

    # Fill existing CSV template

    for row in rows:

        question = questions[row["sample_id"]]

        assert row["sample_type"] == question["sample_type"]

        row.update(question)

        row["author"] = "AI_assisted"

        row["reviewer"] = ""

        row["review_status"] = "pending"

    distribution = Counter(
        row["sample_type"] for row in rows
    )

    assert distribution == {
        "single": 160,
        "ood": 20,
        "multi": 20,
        "ambiguous": 20
    }

    intent_distribution = Counter(
        row["intent"]
        for row in rows
        if row["sample_type"] == "single"
    )

    assert len(intent_distribution) == 20

    assert all(
        count == 8
        for count in intent_distribution.values()
    )

    language_distribution = Counter(
        row["language_style"]
        for row in rows
        if row["sample_type"] == "single"
    )

    assert language_distribution == {
        "natural": 60,
        "accent_free": 40,
        "typo": 20,
        "abbreviation": 20,
        "complex": 20
    }

    # Save using temporary file

    temp_path = DEV_PATH.with_suffix(".tmp")

    with temp_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(rows)

    temp_path.replace(DEV_PATH)

    # Verify saved dataset

    saved_rows, _ = read_csv(DEV_PATH)

    assert len(saved_rows) == 220

    assert all(
        row["text"].strip()
        for row in saved_rows
    )

    assert all(
        row["review_status"] == "pending"
        for row in saved_rows
    )

    final_hash_after = sha256_file(FINAL_PATH)

    assert final_hash_before == final_hash_after

    print("\nDATASET DISTRIBUTION")

    for name, count in distribution.items():

        print(f"{name:20}: {count}")

    print("\nLANGUAGE DISTRIBUTION")

    for name, count in language_distribution.items():

        print(f"{name:20}: {count}")

    report = {

        "dataset_version": "development-v1.0",

        "source": "AI_assisted",

        "total_samples": len(saved_rows),

        "intent_classes": 20,

        "distribution": dict(distribution),

        "intent_distribution": dict(
            intent_distribution
        ),

        "language_distribution": dict(
            language_distribution
        ),

        "checked_text_conflicts": conflict_count,

        "semantic_leakage_reviewed": False,

        "human_review": {
            "approved": 0,
            "pending": 220,
            "rejected": 0
        },

        "development_sha256": sha256_file(
            DEV_PATH
        ),

        "final_sha256": final_hash_after,

        "final_unchanged": True,

        "development_ready_for_evaluation": False,

        "independent_final_test": False,

        "integration_ready": False
    }

    report_path = (
        REPORT_DIR / "development_generation_report.json"
    )

    with report_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\n" + "=" * 70)

    print("DEVELOPMENT GENERATION COMPLETED")

    print("=" * 70)

    print("[PASS] 220 questions generated")
    print("[PASS] 20 intent classes")
    print("[PASS] 8 samples per intent")
    print("[PASS] Language distribution verified")
    print("[PASS] Checked text overlap = 0")
    print("[PASS] Final dataset unchanged")
    print("[PENDING] Human semantic review")
    print("[PENDING] Development evaluation")

    print("\nDataset:", DEV_PATH)
    print("Report:", report_path)


if __name__ == "__main__":

    main()