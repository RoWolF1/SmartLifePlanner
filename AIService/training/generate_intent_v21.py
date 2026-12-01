import csv
import json
import random
import unicodedata
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "data/raw/intent_v21/intents.csv"
REPORT = ROOT / "reports/intent_v21"

SEED = 42

TEMPLATES = {
    "calorie_remaining": [
        "Tôi còn được ăn bao nhiêu calo",
        "Ngân sách kcal còn lại hôm nay",
        "Tôi có thể nạp thêm bao nhiêu năng lượng",
        "Hôm nay còn dư bao nhiêu kcal",
        "Còn bao nhiêu calo trước khi vượt mục tiêu",
        "Tính lượng calo tôi còn được phép ăn",
        "Tôi chưa dùng hết bao nhiêu calo",
        "Hạn mức ăn uống còn lại là bao nhiêu",
        "Tôi còn bao nhiêu kcal cho bữa tiếp theo",
        "Số calo chưa sử dụng trong ngày",
        "Lượng năng lượng còn được nạp hôm nay",
        "Tôi còn thiếu bao nhiêu kcal để đạt mục tiêu",
        "Kiểm tra phần calo còn lại",
        "Tôi có thể ăn thêm bao nhiêu calo",
        "Lượng kcal còn dư trong kế hoạch ăn uống",
        "Còn bao nhiêu năng lượng để ăn tối",
        "Tôi còn được tiêu thụ bao nhiêu kcal",
        "Phần ngân sách dinh dưỡng chưa dùng",
        "Tính chênh lệch giữa mục tiêu và calo đã ăn",
        "Tôi còn bao nhiêu calo có thể sử dụng",
    ],

    "calorie_consumed": [
        "Hôm nay tôi đã ăn bao nhiêu calo",
        "Tổng kcal đã nạp trong ngày",
        "Tôi đã tiêu thụ bao nhiêu năng lượng",
        "Xem lượng calo đã ghi nhận",
        "Cộng calo từ các bữa đã ăn",
        "Tôi đã nạp bao nhiêu kcal",
        "Thống kê năng lượng đã tiêu thụ",
        "Tổng calo từ nhật ký ăn uống",
        "Kiểm tra số kcal đã ăn",
        "Hôm nay lượng calo đầu vào là bao nhiêu",
        "Tôi đã ăn tổng cộng bao nhiêu kcal",
        "Số calo tích lũy từ đầu ngày",
        "Tổng năng lượng từ thức ăn hôm nay",
        "Đọc dữ liệu calo đã nạp",
        "Lượng kcal tôi đã sử dụng cho ăn uống",
        "Các bữa đã ăn cung cấp bao nhiêu calo",
        "Tổng mức năng lượng tôi đã ăn",
        "Xem số calo tiêu thụ qua thực phẩm",
        "Calo đã ăn tính đến hiện tại",
        "Nhật ký hôm nay ghi nhận bao nhiêu kcal",
    ],

    "calorie_target": [
        "Mục tiêu calo của tôi là bao nhiêu",
        "Tôi cần nạp bao nhiêu kcal mỗi ngày",
        "Hạn mức năng lượng cả ngày của tôi",
        "Mức calo mục tiêu hiện tại",
        "Kiểm tra chỉ tiêu năng lượng",
        "Tôi nên ăn bao nhiêu calo một ngày",
        "Chỉ tiêu kcal hằng ngày",
        "Mục tiêu dinh dưỡng tính theo calo",
        "Ngân sách calo cho cả ngày",
        "Mức năng lượng mục tiêu đã thiết lập",
        "Kế hoạch ăn uống đặt bao nhiêu kcal",
        "Giới hạn calo được thiết lập trong hồ sơ",
        "Mỗi ngày tôi cần ăn tổng bao nhiêu kcal",
        "Xem lượng calo mục tiêu trong ứng dụng",
        "Mục tiêu nạp năng lượng mỗi ngày",
        "Chỉ số target calories của tôi",
        "Kế hoạch giảm cân yêu cầu ăn bao nhiêu calo",
        "Tổng calo được phân bổ cho một ngày",
        "Mức kcal cần đạt theo mục tiêu cân nặng",
        "Định mức calo ăn uống mỗi ngày",
    ],

    "food_logging": [
        "Sáng nay tôi ăn 100g thịt bò",
        "Tôi vừa ăn hai quả trứng",
        "Bữa trưa tôi ăn một bát cơm",
        "Tối nay tôi ăn 150g cá hồi",
        "Ghi nhận tôi đã ăn một quả táo",
        "Tôi vừa uống một ly sữa",
        "Thêm 200g thịt gà vào nhật ký",
        "Bữa phụ tôi ăn một hộp sữa chua",
        "Tôi đã ăn 50g bánh mì",
        "Ghi lại bữa ăn gồm cơm và thịt luộc",
        "Lưu món phở bò tôi vừa ăn",
        "Tôi mới ăn một quả chuối",
        "Cập nhật bữa sáng gồm bánh mì và trứng",
        "Ghi vào nhật ký 120g cá hấp",
        "Thêm một suất cơm gà đã ăn",
        "Tôi ăn một đĩa rau luộc",
        "Lưu lại hai lát bánh mì",
        "Bữa tối của tôi gồm đậu hũ và cơm",
        "Ghi nhận khẩu phần thịt lợn 80g",
        "Tôi vừa ăn một bát bún",
    ],

    "meal_recommendation": [
        "Gợi ý món ăn cho bữa tối",
        "Tôi nên ăn món gì hôm nay",
        "Đề xuất thực đơn ít calo",
        "Chọn món phù hợp mục tiêu giảm cân",
        "Tư vấn món ăn cho bữa sáng",
        "Có món nào giàu đạm không",
        "Gợi ý bữa trưa phù hợp",
        "Tìm món trong ngân sách calo",
        "Hãy chọn giúp tôi một món ăn",
        "Đề xuất món từ thực đơn hiện có",
        "Bữa tiếp theo nên ăn gì",
        "Chọn một món không vượt hạn mức kcal",
        "Tìm món ăn phù hợp với hồ sơ của tôi",
        "Tôi muốn một bữa ăn nhẹ ít năng lượng",
        "Đề xuất bữa tối cân bằng dinh dưỡng",
        "Có món gì phù hợp để duy trì cân nặng",
        "Lựa chọn món ăn cho người tập luyện",
        "Tìm giúp tôi món ăn giàu protein",
        "Bữa sáng nên chọn món nào",
        "Gợi ý món phù hợp với lượng calo còn lại",
    ],

    "bmi_query": [
        "Chỉ số BMI của tôi là bao nhiêu",
        "Tính BMI cho tôi",
        "Kiểm tra chỉ số khối cơ thể",
        "BMI hiện tại của tôi",
        "Cho biết kết quả BMI",
        "Tính chỉ số khối cơ thể từ hồ sơ",
        "Xem giá trị BMI cá nhân",
        "BMI của tôi đang ở mức nào",
        "Chỉ số khối cơ thể hiện tại",
        "Đánh giá BMI dựa trên cân nặng và chiều cao",
        "Tính tỷ lệ cân nặng trên bình phương chiều cao",
        "Tôi có chỉ số BMI bao nhiêu",
        "Dùng chiều cao và cân nặng để tính BMI",
        "Kết quả body mass index của tôi",
        "Kiểm tra BMI theo thông tin thể trạng",
        "Xác định giá trị khối cơ thể",
        "Đọc chỉ số BMI trong hồ sơ sức khỏe",
        "BMI tính theo kg trên mét vuông là bao nhiêu",
        "Cho tôi xem chỉ số khối lượng cơ thể",
        "Tính toán chỉ số BMI hiện tại",
    ],

    "bmr_query": [
        "Chỉ số BMR của tôi là bao nhiêu",
        "Tính BMR cho tôi",
        "Năng lượng trao đổi chất cơ bản",
        "Kiểm tra chỉ số chuyển hóa cơ bản",
        "Cơ thể cần bao nhiêu năng lượng khi nghỉ ngơi",
        "Xem chỉ số BMR hiện tại",
        "Cho biết mức trao đổi chất cơ bản",
        "Tính năng lượng chuyển hóa cơ bản",
        "BMR mỗi ngày của tôi",
        "Lượng calo cần khi nghỉ ngơi hoàn toàn",
        "Năng lượng duy trì chức năng sống cơ bản",
        "Tỷ lệ chuyển hóa cơ bản của tôi",
        "Cơ thể đốt bao nhiêu calo nếu không vận động",
        "Tính basal metabolic rate",
        "Mức tiêu hao năng lượng lúc nghỉ",
        "Chỉ số trao đổi chất lúc cơ thể nghỉ ngơi",
        "Đọc BMR từ hồ sơ thể trạng",
        "Nhu cầu năng lượng cơ bản của cơ thể",
        "Tính BMR theo tuổi và thể trạng",
        "Calo cần thiết cho hoạt động sống cơ bản",
    ],

    "tdee_query": [
        "Chỉ số TDEE của tôi là bao nhiêu",
        "Tính TDEE cho tôi",
        "Tổng năng lượng tiêu hao mỗi ngày",
        "Kiểm tra mức tiêu hao năng lượng hằng ngày",
        "Xem chỉ số TDEE hiện tại",
        "Tôi tiêu hao bao nhiêu kcal mỗi ngày",
        "Năng lượng tiêu hao theo mức vận động",
        "Tính tổng năng lượng tiêu hao",
        "Cho biết TDEE dựa trên hồ sơ",
        "Tổng mức tiêu hao calo bao gồm vận động",
        "Cơ thể đốt bao nhiêu calo trong cả ngày",
        "Tính total daily energy expenditure",
        "Năng lượng tiêu hao gồm BMR và vận động",
        "TDEE theo hệ số hoạt động của tôi",
        "Tổng lượng kcal cơ thể sử dụng mỗi ngày",
        "Mức tiêu hao năng lượng toàn phần",
        "Đọc TDEE từ thông tin cá nhân",
        "Calo tiêu hao trong ngày kể cả sinh hoạt",
        "Tổng nhu cầu năng lượng để duy trì cân nặng",
        "Tính mức đốt năng lượng hằng ngày theo hoạt động",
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
        "Lần cân gần nhất ghi nhận bao nhiêu",
        "Tôi nặng bao nhiêu kilogram",
        "Xem kết quả cân đo mới nhất",
        "Trọng lượng hiện tại đã ghi nhận",
        "Hồ sơ đang lưu cân nặng bao nhiêu",
        "Kiểm tra số cân của tôi",
        "Giá trị cân nặng mới nhất",
        "Ứng dụng ghi nhận tôi nặng bao nhiêu",
        "Lấy thông tin cân nặng hiện thời",
        "Tôi đã khai báo cân nặng bao nhiêu",
        "Hiện giờ cân nặng của tôi là mấy kg",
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
        "Dự đoán trọng lượng dựa trên lịch sử",
        "Sau bảy ngày cân nặng sẽ thay đổi thế nào",
        "Tính mức cân nặng dự kiến tuần sau",
        "Dùng dữ liệu cũ để dự báo số kg tương lai",
        "Nếu giữ thói quen này tuần sau tôi nặng bao nhiêu",
        "Mô hình dự báo tôi sẽ tăng hay giảm cân",
        "Cho biết cân nặng dự kiến sau một tuần",
        "Ước lượng mức thay đổi trọng lượng sắp tới",
        "Dự đoán số kg trong tương lai gần",
        "Tôi sẽ giảm được bao nhiêu cân sau bảy ngày",
        "Xem kết quả dự báo cân nặng bằng học máy",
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
        "Từ sáng đến giờ tôi uống được bao nhiêu",
        "Lượng nước đã tiêu thụ trong ngày",
        "Hôm nay đã ghi nhận bao nhiêu ml nước",
        "Cộng tổng các lần uống nước hôm nay",
        "Tôi đã uống tổng cộng mấy lít nước",
        "Xem số ml nước đã nạp vào cơ thể",
        "Nhật ký ghi nhận bao nhiêu nước",
        "Lượng nước tích lũy từ đầu ngày",
        "Kiểm tra tổng nước đã bổ sung",
        "Tôi đã hoàn thành bao nhiêu ml nước",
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
        "Từ giờ đến tối cần uống thêm bao nhiêu",
        "Mục tiêu nước còn thiếu mấy lít",
        "Tính phần nước chưa uống",
        "Tôi còn phải bổ sung bao nhiêu nước",
        "Số ml nước còn lại trong kế hoạch",
        "Cần uống thêm bao nhiêu để đủ chỉ tiêu",
        "Chênh lệch giữa mục tiêu và lượng nước đã uống",
        "Tôi còn thiếu mấy ml nước hôm nay",
        "Xem lượng nước chưa hoàn thành",
        "Bao nhiêu ml nữa thì đủ nước theo mục tiêu",
    ],

    "sleep_duration": [
        "Lần gần nhất tôi ngủ bao nhiêu tiếng",
        "Tối qua tôi ngủ được bao lâu",
        "Tổng thời lượng giấc ngủ",
        "Giấc ngủ đêm qua dài bao nhiêu",
        "Tôi đã ngủ bao nhiêu giờ",
        "Kiểm tra số phút ngủ gần nhất",
        "Thời gian ngủ kéo dài bao lâu",
        "Tổng số giờ ngủ tối qua",
        "Xem thời lượng ngủ đã ghi nhận",
        "Tính khoảng thời gian từ lúc ngủ đến lúc thức",
        "Đêm qua tôi ngủ được mấy tiếng",
        "Giấc ngủ gần đây kéo dài mấy giờ",
        "Tôi đã nghỉ ngơi trong bao nhiêu phút",
        "Nhật ký ghi nhận thời lượng ngủ bao nhiêu",
        "Tổng số phút của giấc ngủ đêm qua",
        "Cho biết tôi ngủ được bao lâu",
        "Thời lượng ngủ tính bằng giờ và phút",
        "Tôi đã ngủ đủ bao nhiêu tiếng",
        "Đọc tổng thời gian ngủ gần nhất",
        "Khoảng thời gian ngủ đêm qua là bao lâu",
    ],

    "sleep_bedtime": [
        "Tối qua tôi đi ngủ lúc mấy giờ",
        "Tôi bắt đầu ngủ lúc nào",
        "Giờ đi ngủ gần nhất của tôi",
        "Tôi lên giường lúc nào",
        "Xem thời điểm bắt đầu giấc ngủ",
        "Đêm qua tôi ngủ từ mấy giờ",
        "Nhật ký ghi nhận giờ đi ngủ nào",
        "Tôi bắt đầu nghỉ ngơi lúc mấy giờ",
        "Kiểm tra giờ lên giường tối qua",
        "Thời điểm tôi bắt đầu ngủ",
        "Giấc ngủ gần nhất bắt đầu lúc nào",
        "Tôi vào giấc lúc mấy giờ",
        "Đọc giờ bắt đầu ngủ đã lưu",
        "Bedtime gần nhất của tôi",
        "Tối hôm qua tôi lên giường vào giờ nào",
        "Cho biết mốc thời gian đi ngủ",
        "Tôi đã đi ngủ vào thời điểm nào",
        "Giờ bắt đầu ngủ trong nhật ký",
        "Xác định thời điểm tôi vào giấc ngủ",
        "Lần gần nhất tôi đi ngủ vào mấy giờ",
    ],

    "sleep_waketime": [
        "Sáng nay tôi thức dậy lúc mấy giờ",
        "Tôi tỉnh giấc lúc nào",
        "Giờ thức dậy gần nhất",
        "Tôi ngủ đến mấy giờ",
        "Xem thời điểm kết thúc giấc ngủ",
        "Tôi dậy vào giờ nào sáng nay",
        "Nhật ký ghi nhận giờ thức dậy nào",
        "Kiểm tra giờ tỉnh ngủ",
        "Thời điểm tôi thức giấc",
        "Giấc ngủ gần nhất kết thúc lúc nào",
        "Tôi rời giường lúc mấy giờ",
        "Đọc giờ thức dậy đã lưu",
        "Wake time gần nhất của tôi",
        "Sáng hôm nay tôi tỉnh dậy vào giờ nào",
        "Cho biết mốc thời gian thức giấc",
        "Tôi đã thức dậy vào thời điểm nào",
        "Giờ kết thúc ngủ trong nhật ký",
        "Tôi mở mắt thức giấc lúc mấy giờ",
        "Lần gần nhất tôi dậy vào mấy giờ",
        "Thời gian kết thúc giấc ngủ đêm qua",
    ],

    "sleep_score": [
        "Điểm giấc ngủ của tôi là bao nhiêu",
        "Xem điểm ngủ gần nhất",
        "Chất lượng giấc ngủ được chấm mấy điểm",
        "Kiểm tra sleep score",
        "Tôi được bao nhiêu điểm ngủ tối qua",
        "Điểm đánh giá giấc ngủ gần nhất",
        "Giấc ngủ đêm qua đạt mấy điểm",
        "Đọc điểm số giấc ngủ đã lưu",
        "Ứng dụng chấm giấc ngủ bao nhiêu điểm",
        "Xem kết quả đánh giá chất lượng ngủ",
        "Điểm ngủ trên thang một trăm là bao nhiêu",
        "Nhật ký ghi nhận điểm ngủ nào",
        "Chỉ số sleep score hiện tại",
        "Điểm chất lượng ngủ của đêm qua",
        "Tôi đạt bao nhiêu điểm chất lượng giấc ngủ",
        "Kết quả chấm điểm lần ngủ mới nhất",
        "Cho biết điểm số giấc ngủ",
        "Kiểm tra mức điểm ngủ đã ghi nhận",
        "Giấc ngủ gần đây được đánh giá mấy điểm",
        "Điểm số lần nghỉ ngơi gần nhất",
    ],

    "activity_tracking": [
        "Hôm nay tôi đã đi bao nhiêu bước",
        "Kiểm tra số bước chân",
        "Tôi đã vận động bao nhiêu phút",
        "Tổng hoạt động thể chất hôm nay",
        "Tôi đã đốt bao nhiêu calo khi tập luyện",
        "Xem dữ liệu vận động trong ngày",
        "Thống kê bước chân của tôi",
        "Hôm nay tôi tập thể dục bao lâu",
        "Tổng thời gian tập luyện hôm nay",
        "Số bước đi đã ghi nhận",
        "Tôi đã đi được tổng cộng mấy bước",
        "Xem lượng calo đốt từ bài tập",
        "Nhật ký vận động hôm nay",
        "Tổng số phút hoạt động thể chất",
        "Kiểm tra số bước từ đầu ngày",
        "Hôm nay tôi đã hoạt động bao nhiêu",
        "Đọc dữ liệu bước chân hiện tại",
        "Cộng số bước từ các hoạt động hôm nay",
        "Tôi tiêu hao bao nhiêu kcal khi vận động",
        "Thời lượng vận động đã ghi nhận hôm nay",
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
        "So sánh tuần này với tuần trước",
        "Phân tích mức cải thiện thói quen",
        "Đánh giá tiến triển dựa trên lịch sử",
        "Tìm xu hướng trong nhật ký sức khỏe",
        "Tổng kết sự thay đổi hoạt động theo tuần",
        "Phân tích các nhóm thói quen sinh hoạt",
        "Dùng dữ liệu lịch sử đánh giá tiến độ",
        "So sánh mức vận động giữa các tuần",
        "Kiểm tra xu hướng thực hiện mục tiêu",
        "Phân cụm hành vi sinh hoạt của tôi",
    ],

    "daily_planning": [
        "Lập kế hoạch sinh hoạt cho ngày mai",
        "Sắp xếp lịch trình hôm nay",
        "Tạo thời gian biểu cá nhân",
        "Tổ chức các hoạt động trong ngày",
        "Lên kế hoạch cân bằng học tập và nghỉ ngơi",
        "Thiết kế lịch sinh hoạt hằng ngày",
        "Lập lịch học và tập thể dục",
        "Sắp xếp thời gian ăn uống và ngủ nghỉ",
        "Tạo kế hoạch hoạt động ngày mai",
        "Phân bổ thời gian trong ngày",
        "Xây dựng lịch trình sống lành mạnh",
        "Lên thời gian biểu cho sinh viên",
        "Tạo lịch sinh hoạt phù hợp mục tiêu",
        "Sắp xếp công việc theo khung giờ",
        "Lập kế hoạch tập luyện và nghỉ ngơi",
        "Thiết kế lịch trình cho ngày bận rộn",
        "Tạo kế hoạch quản lý thời gian",
        "Xây dựng lịch cá nhân cho hôm nay",
        "Sắp xếp các nhiệm vụ trong ngày mai",
        "Lập thời gian biểu ăn ngủ và vận động",
    ],

    "general_question": [
        "Làm thế nào để sống lành mạnh hơn",
        "Tại sao tôi thường cảm thấy mệt",
        "Tôi nên cải thiện thói quen sinh hoạt thế nào",
        "Ăn uống cân bằng có lợi ích gì",
        "Tại sao giấc ngủ lại quan trọng",
        "Làm thế nào để giảm căng thẳng",
        "Tôi nên làm gì khi thường xuyên thức khuya",
        "Protein có vai trò gì với cơ thể",
        "Tại sao cần uống đủ nước",
        "Làm sao để duy trì động lực tập luyện",
        "Thói quen nào tốt cho sức khỏe",
        "Chất xơ có tác dụng gì",
        "Vì sao không nên bỏ bữa sáng",
        "Làm sao để ngủ ngon hơn",
        "Tại sao vận động thường xuyên lại có lợi",
        "Tôi nên ăn uống khoa học như thế nào",
        "Carbohydrate có chức năng gì",
        "Làm sao để hạn chế thức khuya",
        "Tại sao cần cân bằng học tập và nghỉ ngơi",
        "Làm thế nào để xây dựng thói quen tốt",
    ],
}


WRAPPERS = [
    "{}",
    "{}?",
    "Bạn ơi, {}",
    "AI ơi, {}",
    "Cho mình hỏi: {}",
    "Mình muốn biết: {}",
    "Giúp mình nhé, {}",
    "Nhờ bạn hỗ trợ: {}",
    "{} nhé",
    "{} với",
    "{} được không",
    "Trợ lý ơi, {}",
    "Vui lòng cho biết: {}",
    "Mình cần biết: {}",
    "Hỗ trợ mình: {}",
]


def normalize(text):
    text = unicodedata.normalize("NFC", text)
    return " ".join(text.lower().strip().split())


def main():
    rng = random.Random(SEED)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)

    rows = []
    seen = set()

    assert len(TEMPLATES) == 20

    for intent, templates in TEMPLATES.items():

        assert len(templates) == 20, intent

        for index, template in enumerate(templates):

            family_id = f"{intent}_{index:02d}"

            for wrapper in WRAPPERS:

                text = wrapper.format(template)
                key = normalize(text)

                if key in seen:
                    raise ValueError(
                        f"Duplicate sample: {text}"
                    )

                seen.add(key)

                rows.append({
                    "text": text,
                    "intent": intent,
                    "family_id": family_id,
                    "source": "synthetic_template_v21",
                })

    rng.shuffle(rows)

    distribution = Counter(
        row["intent"] for row in rows
    )

    families = {
        row["family_id"] for row in rows
    }

    assert len(rows) == 6000
    assert len(seen) == 6000
    assert len(families) == 400
    assert len(distribution) == 20

    assert all(
        count == 300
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
                "text",
                "intent",
                "family_id",
                "source",
            ],
        )

        writer.writeheader()
        writer.writerows(rows)

    report = {
        "dataset_version": "intent-v2.1",
        "random_seed": SEED,
        "total_samples": len(rows),
        "total_intents": len(distribution),
        "total_families": len(families),
        "families_per_intent": 20,
        "variants_per_family": len(WRAPPERS),
        "unique_samples": len(seen),
        "duplicate_samples": 0,
        "source": "synthetic_template",
        "semantic_review": "pending",
        "class_distribution": dict(distribution),
    }

    with (
        REPORT / "dataset_info.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    print("=" * 60)
    print("INTENT V2.1 - DATASET GENERATION")
    print("=" * 60)

    for intent, count in sorted(
        distribution.items()
    ):
        print(f"{intent}: {count}")

    print("=" * 60)
    print(f"Total samples: {len(rows)}")
    print(f"Total intents: {len(distribution)}")
    print(f"Unique samples: {len(seen)}")
    print(f"Template families: {len(families)}")
    print("Duplicate samples: 0")
    print(f"Output: {OUTPUT}")
    print("DATASET GENERATION COMPLETED")


if __name__ == "__main__":
    main()