import json
import random
import hashlib
from pathlib import Path
from collections import Counter

import pandas as pd

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents,
)


ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "data/raw/intent_v22/intents.csv"

OUTPUT = ROOT / "data/raw/intent_v23"

REPORTS = ROOT / "reports/intent_v23"

SEED = 42


# ============================================================
# NEW SEMANTIC FAMILIES
# ============================================================

NEW_FAMILIES = {

    # 30 families

    "progress_analysis": [

        "Trong tháng vừa rồi tôi duy trì mục tiêu sức khỏe được bao nhiêu ngày",

        "Những ngày thiếu ngủ có đi kèm mức vận động thấp hơn không",

        "Hãy tìm mối liên hệ giữa thời gian ngủ và số bước chân đã ghi nhận",

        "Thói quen ăn uống của tôi ổn định hơn hay kém đi trong tháng này",

        "Ngày nào trong lịch sử tôi thường không đạt mục tiêu nước",

        "Tôi đã duy trì việc tập thể dục đều đặn trong hai tuần qua chưa",

        "Nhận xét sự chênh lệch lượng calo giữa ngày thường và cuối tuần",

        "Tìm các giai đoạn tôi ít vận động nhất trong tháng",

        "Tỷ lệ hoàn thành mục tiêu dinh dưỡng tháng này thay đổi ra sao",

        "Nhật ký cho thấy tôi thường ngủ muộn vào những ngày nào",

        "Mức độ ổn định của giờ thức dậy trong tháng qua thế nào",

        "Tôi có đang hình thành thói quen uống nước đều đặn hơn không",

        "Phân tích những ngày lượng calo vượt mức cho phép",

        "Trong lịch sử những ngày nào tôi có nhiều hoạt động nhất",

        "Hãy nhận xét mức độ nhất quán của chế độ sinh hoạt đã ghi nhận",

        "Số ngày hoàn thành mục tiêu vận động có tăng dần không",

        "Thời lượng ngủ trung bình của tôi thay đổi thế nào qua các tháng",

        "Cân nặng thực tế đã biến động ra sao kể từ đầu tháng",

        "Đánh giá mức độ tuân thủ chế độ ăn trong 30 ngày đã qua",

        "Phát hiện những ngày có hành vi sinh hoạt khác thường",

        "Những chỉ số nào đã cải thiện kể từ khi tôi bắt đầu theo dõi",

        "Tôi thường bỏ lỡ mục tiêu nào nhất trong các ngày đã ghi nhận",

        "Mức tiêu thụ năng lượng có ổn định trong thời gian qua không",

        "So sánh số ngày đạt đủ nước giữa hai tháng gần nhất",

        "Tìm những giai đoạn điểm ngủ của tôi giảm liên tục",

        "Hãy phân tích mức độ dao động số bước chân theo ngày",

        "Đánh giá kết quả thực hiện chế độ giảm cân trong tháng đã qua",

        "Dựa vào nhật ký hãy nhận xét sự đều đặn của các bữa ăn",

        "Thống kê tỷ lệ ngày đạt đồng thời mục tiêu ngủ và vận động",

        "Tôi đã thay đổi thói quen sức khỏe ra sao kể từ lần đầu ghi nhật ký",

    ],

    # 15 families

    "daily_planning": [

        "Hãy chia ngày mai thành các khung giờ học ăn và nghỉ",

        "Tạo lịch buổi sáng trước khi tôi đến trường",

        "Sắp xếp các nhiệm vụ cho một ngày có nhiều tiết học",

        "Tôi cần một lịch trình cuối tuần cân bằng giữa học và tập luyện",

        "Bố trí thời gian chuẩn bị bữa ăn trong ngày mai",

        "Hãy tạo lịch nhắc nghỉ giải lao giữa các buổi học",

        "Xây dựng thời gian biểu cho ngày thi sắp tới",

        "Tôi muốn phân bổ công việc vào các khoảng thời gian rảnh",

        "Thiết lập lịch tập thể dục sau giờ tan học",

        "Lên lịch buổi tối để tôi hoàn thành bài tập và đi ngủ đúng giờ",

        "Tạo danh sách hoạt động theo thứ tự thời gian cho ngày mới",

        "Giúp tôi bố trí các khoảng nghỉ trong lịch làm việc ngày mai",

        "Tôi muốn xây dựng một thời gian biểu cho tuần học mới",

        "Hãy dành các khung giờ cố định để ăn uống trong lịch của tôi",

        "Sắp lịch cho ngày mai để tôi có đủ thời gian phục hồi",

    ],

    # 15 families

    "weight_prediction": [

        "Nếu duy trì mức năng lượng hiện tại thì cuối tháng tôi có thể nặng bao nhiêu",

        "Ước tính số cân của tôi vào ngày thứ bảy tới",

        "Theo mô hình dự báo thì trọng lượng cơ thể sắp tới là bao nhiêu",

        "Nếu tiếp tục chế độ ăn này cân nặng tương lai sẽ biến động ra sao",

        "Tôi muốn biết giá trị cân nặng dự kiến trong bảy ngày tiếp theo",

        "Với dữ liệu hiện có hãy ước lượng số kg của tôi sau hai tuần",

        "Liệu trọng lượng cơ thể sẽ tăng lên vào tuần sau không",

        "Tính thử cân nặng tương lai dựa vào mức vận động hiện tại",

        "Mô hình học máy ước tính tôi sẽ nặng bao nhiêu vào cuối tuần",

        "Nếu không thay đổi thói quen ăn uống số kg tuần tới sẽ thế nào",

        "Hãy đưa ra giá trị dự kiến của lần cân vào tuần sau",

        "Cân nặng của tôi có khả năng giảm trong những ngày sắp tới không",

        "Tôi muốn xem xu hướng trọng lượng được mô hình dự báo cho tương lai",

        "Ước lượng cân nặng sau một thời gian duy trì mức calo hiện tại",

        "Dựa vào các bản ghi cân nặng hãy dự báo giá trị của tuần kế tiếp",

    ],

    # 10 families

    "calorie_target": [

        "Ứng dụng đặt định mức năng lượng cho tôi ở mức nào",

        "Tổng chỉ tiêu ăn uống trong một ngày là bao nhiêu kcal",

        "Mức calo được cấu hình cho mục tiêu hiện tại của tôi là gì",

        "Tôi được giao chỉ tiêu nạp năng lượng bao nhiêu mỗi ngày",

        "Xem giá trị mục tiêu năng lượng trong thông tin cá nhân",

        "Cho tôi biết định mức ăn uống trước khi tính các bữa đã ăn",

        "Mức năng lượng hằng ngày được ứng dụng khuyến nghị là bao nhiêu",

        "Chỉ tiêu calo nguyên ngày của chế độ duy trì cân nặng là gì",

        "Kiểm tra tổng ngân sách năng lượng được đặt cho hôm nay",

        "Giá trị giới hạn kcal trong kế hoạch dinh dưỡng hiện tại là bao nhiêu",

    ],

    # 10 families

    "water_consumed": [

        "Cộng lượng nước từ tất cả bản ghi uống nước hôm nay",

        "Nhật ký hôm nay cho thấy tôi đã nạp tổng cộng mấy ml",

        "Tổng dung tích nước được ghi nhận từ đầu ngày là bao nhiêu",

        "Kiểm tra số lít nước thực tế tôi đã uống",

        "Cho xem lượng nước tích lũy qua các lần uống hôm nay",

        "Từ các lần ghi nước hãy tính tổng lượng đã tiêu thụ",

        "Hiện nhật ký nước của tôi đang ghi nhận tổng bao nhiêu ml",

        "Tôi đã bổ sung được bao nhiêu lít chất lỏng trong ngày",

        "Tính tổng nước từ những lần uống đã được lưu",

        "Số ml nước thực tế đã nạp từ lúc bắt đầu ngày là bao nhiêu",

    ],

    # 10 families

    "general_question": [

        "Tại sao việc duy trì thói quen lành mạnh lại quan trọng",

        "Giải thích vai trò của chất xơ đối với hệ tiêu hóa",

        "Tại sao cơ thể cần thời gian nghỉ ngơi sau vận động",

        "Thực phẩm chế biến sẵn có đặc điểm dinh dưỡng gì",

        "Làm thế nào để hình thành thói quen tốt lâu dài",

        "Giấc ngủ có vai trò gì đối với khả năng tập trung",

        "Protein và carbohydrate khác nhau như thế nào",

        "Tại sao không nên ngồi liên tục trong thời gian dài",

        "Giải thích lợi ích của việc ăn uống đa dạng",

        "Những yếu tố nào thường ảnh hưởng đến chất lượng sinh hoạt",

    ],

    # 5 families

    "calorie_remaining": [

        "Sau khi trừ các bữa đã ghi nhận tôi còn ngân sách ăn uống bao nhiêu",

        "Phần năng lượng chưa sử dụng của hôm nay là bao nhiêu kcal",

        "Từ giờ đến cuối ngày tôi có thể nạp thêm bao nhiêu năng lượng",

        "Hạn mức kcal chưa dùng hết trong ngày hiện còn bao nhiêu",

        "Tôi còn bao nhiêu năng lượng để dành cho các bữa tiếp theo",

    ],

    # 5 families

    "water_remaining": [

        "Cần bổ sung thêm bao nhiêu ml để chạm chỉ tiêu nước hôm nay",

        "Khoảng cách giữa lượng nước đã uống và mục tiêu là bao nhiêu",

        "Từ bây giờ tôi phải uống thêm mấy lít mới đủ",

        "Phần nước chưa hoàn thành theo chỉ tiêu hôm nay là bao nhiêu",

        "Tính lượng nước cần nạp thêm sau khi trừ các lần đã uống",

    ],

}


EXPECTED_FAMILIES = {

    "progress_analysis": 30,

    "daily_planning": 15,

    "weight_prediction": 15,

    "calorie_target": 10,

    "water_consumed": 10,

    "general_question": 10,

    "calorie_remaining": 5,

    "water_remaining": 5,

}


# ============================================================
# AUGMENTATION
# ============================================================

def create_variants(text):

    text = normalize_text(text)

    variants = [

        text,

        f"cho mình hỏi: {text}",

        f"{text} nhé",

        remove_vietnamese_accents(text),

        remove_vietnamese_accents(
            f"giúp mình: {text}"
        ),

    ]

    return [
        normalize_text(item)
        for item in variants
    ]


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


# ============================================================
# MAIN
# ============================================================

def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 60)
    print("INTENT V2.3 - SEMANTIC DATA AUGMENTATION")
    print("=" * 60)

    # 1. Load v2.2 dataset

    assert SOURCE.exists(), (
        f"Missing source dataset: {SOURCE}"
    )

    original = pd.read_csv(
        SOURCE,
        encoding="utf-8-sig",
    )

    required = {
        "text",
        "intent",
        "family_id",
        "source",
    }

    assert required.issubset(
        original.columns
    )

    assert not original[
        list(required)
    ].isna().any().any()

    assert len(original) == 6000

    assert original[
        "intent"
    ].nunique() == 20

    assert original[
        "family_id"
    ].nunique() == 400

    original["text"] = original[
        "text"
    ].map(normalize_text)

    assert original["text"].is_unique

    print("[PASS] Loaded 6000 original samples")
    print("[PASS] Loaded 400 original families")

    # 2. Validate new family counts

    for intent, expected in (
        EXPECTED_FAMILIES.items()
    ):

        assert len(
            NEW_FAMILIES[intent]
        ) == expected, (
            f"Invalid family count: {intent}"
        )

    assert set(NEW_FAMILIES).issubset(
        set(original["intent"])
    )

    total_new_families = sum(
        len(items)
        for items in NEW_FAMILIES.values()
    )

    assert total_new_families == 100

    print("[PASS] 100 new semantic families")

    # 3. Load existing benchmark

    benchmark_path = (
        ROOT
        / "data/benchmark/intent/benchmark.csv"
    )

    assert benchmark_path.exists()

    benchmark = pd.read_csv(
        benchmark_path,
        encoding="utf-8-sig",
    )

    benchmark_texts = set(
        benchmark["text"].map(normalize_text)
    )

    benchmark_accent_free = set(
        benchmark["text"].map(
            remove_vietnamese_accents
        )
    )

    # 4. Load old validation and test

    protected_texts = set()

    protected_families = set()

    for split in [
        "validation",
        "test",
    ]:

        split_path = (
            ROOT
            / "data/processed/intent_v22"
            / f"{split}.csv"
        )

        split_df = pd.read_csv(
            split_path,
            encoding="utf-8-sig",
        )

        protected_texts.update(
            split_df["text"].map(
                remove_vietnamese_accents
            )
        )

        protected_families.update(
            split_df["family_id"]
        )

    # 5. Generate new samples

    seen = set(original["text"])

    original_families = set(
        original["family_id"]
    )

    new_rows = []

    family_rows = []

    for intent, base_sentences in (
        NEW_FAMILIES.items()
    ):

        for index, base in enumerate(
            base_sentences,
            start=1,
        ):

            family_id = (
                f"v23_{intent}_{index:03d}"
            )

            assert family_id not in (
                original_families
                | protected_families
            )

            variants = create_variants(base)

            assert len(variants) == 5

            assert len(set(variants)) == 5

            family_rows.append({

                "family_id": family_id,

                "intent": intent,

                "base_text": base,

                "variants": len(variants),

                "assigned_split": "train",

                "semantic_review": "pending",

            })

            for text in variants:

                assert text not in seen, (
                    f"Duplicate text: {text}"
                )

                assert text not in (
                    benchmark_texts
                ), (
                    f"Benchmark overlap: {text}"
                )

                accent_free = (
                    remove_vietnamese_accents(text)
                )

                assert accent_free not in (
                    benchmark_accent_free
                ), (
                    f"Accent-free benchmark overlap: "
                    f"{text}"
                )

                assert accent_free not in (
                    protected_texts
                ), (
                    f"Validation/test overlap: {text}"
                )

                seen.add(text)

                new_rows.append({

                    "text": text,

                    "intent": intent,

                    "family_id": family_id,

                    "source": (
                        "synthetic_semantic_v23"
                    ),

                })

    new_df = pd.DataFrame(new_rows)

    assert len(new_df) == 500

    assert new_df[
        "family_id"
    ].nunique() == 100

    assert new_df.groupby(
        "family_id"
    ).size().eq(5).all()

    print("[PASS] Generated 500 new samples")
    print("[PASS] No exact duplicate samples")
    print("[PASS] No normalized benchmark overlap")
    print("[PASS] No normalized validation/test overlap")

    # 6. Combine datasets

    combined = pd.concat(

        [
            original,
            new_df,
        ],

        ignore_index=True,

    )

    assert len(combined) == 6500

    assert combined[
        "intent"
    ].nunique() == 20

    assert combined[
        "family_id"
    ].nunique() == 500

    assert combined[
        "text"
    ].is_unique

    assert combined.groupby(
        "family_id"
    )["intent"].nunique().eq(1).all()

    # Shuffle reproducibly

    combined = combined.sample(

        frac=1,

        random_state=SEED,

    ).reset_index(drop=True)

    # 7. Export datasets

    dataset_path = OUTPUT / "intents.csv"

    combined.to_csv(

        dataset_path,

        index=False,

        encoding="utf-8-sig",

    )

    new_df.to_csv(

        OUTPUT / "new_samples.csv",

        index=False,

        encoding="utf-8-sig",

    )

    pd.DataFrame(family_rows).to_csv(

        REPORTS / "new_family_review.csv",

        index=False,

        encoding="utf-8-sig",

    )

    # 8. Dataset statistics

    class_distribution = {

        str(intent): int(count)

        for intent, count in (
            combined["intent"]
            .value_counts()
            .sort_index()
            .items()
        )

    }

    added_distribution = dict(

        Counter(new_df["intent"])

    )

    report = {

        "dataset_version": "intent-v2.3",

        "random_seed": SEED,

        "base_dataset": "intent-v2.2",

        "original_samples": len(original),

        "new_samples": len(new_df),

        "total_samples": len(combined),

        "total_intents": 20,

        "original_families": 400,

        "new_families": 100,

        "total_families": 500,

        "variants_per_new_family": 5,

        "new_accent_free_variants": 200,

        "duplicate_samples": 0,

        "new_samples_train_only": True,

        "preserve_original_validation": True,

        "preserve_original_test": True,

        "benchmark_errors_informed_design": True,

        "independent_final_test": False,

        "semantic_review": "pending",

        "class_distribution": (
            class_distribution
        ),

        "added_distribution": (
            added_distribution
        ),

        "source_sha256": (
            sha256_file(SOURCE)
        ),

        "dataset_sha256": (
            sha256_file(dataset_path)
        ),

    }

    with (

        REPORTS / "dataset_info.json"

    ).open(

        "w",

        encoding="utf-8",

    ) as file:

        json.dump(

            report,

            file,

            ensure_ascii=False,

            indent=4,

        )

    # 9. Final results

    print("\n" + "=" * 60)
    print("CLASS DISTRIBUTION")
    print("=" * 60)

    for intent, count in (
        class_distribution.items()
    ):

        added = added_distribution.get(
            intent,
            0,
        )

        print(
            f"{intent:25s} "
            f"{count:4d} samples "
            f"(+{added})"
        )

    print("\n" + "=" * 60)

    print(
        f"Original samples: {len(original)}"
    )

    print(
        f"New samples: {len(new_df)}"
    )

    print(
        f"Total samples: {len(combined)}"
    )

    print(
        f"Total families: "
        f"{combined['family_id'].nunique()}"
    )

    print("Total intents: 20")

    print("Duplicate samples: 0")

    print("Semantic review: PENDING")

    print(f"Dataset: {dataset_path}")

    print(f"Reports: {REPORTS}")

    print("=" * 60)

    print("INTENT V2.3 DATASET GENERATION COMPLETED")


if __name__ == "__main__":

    main()