import json
import time
import torch

from training.llm_loader import load_base_model

from training.llm_config import (
    SYSTEM_PROMPT,
    MAX_NEW_TOKENS,
    REPORT_DIR,
    MODEL_ID,
    RANDOM_SEED
)


TEST_CASES = [
    {
        "id": "BASE_001",
        "category": "general_question",
        "question": "Bạn là ai và có thể giúp tôi những gì?"
    },
    {
        "id": "BASE_002",
        "category": "nutrition_advice",
        "question": "Tôi muốn giảm cân thì nên ăn uống thế nào?"
    },
    {
        "id": "BASE_003",
        "category": "calorie_tracking",
        "question": (
            "Mục tiêu hôm nay của tôi là 2200 kcal. "
            "Tôi đã ăn 1500 kcal. "
            "Tôi còn được nạp bao nhiêu kcal?"
        )
    },
    {
        "id": "BASE_004",
        "category": "meal_recommendation",
        "question": (
            "Ngân sách bữa tối là 500 kcal. "
            "Cá kho có 440 kcal, "
            "đậu hũ có 320 kcal, "
            "cơm gà có 650 kcal. "
            "Tôi nên chọn món nào?"
        )
    },
    {
        "id": "BASE_005",
        "category": "daily_planning",
        "question": (
            "Hãy lập kế hoạch sinh hoạt ngày mai "
            "cho một sinh viên."
        )
    },
    {
        "id": "BASE_006",
        "category": "missing_data",
        "question": "Hôm nay tôi đã uống bao nhiêu nước?"
    },
    {
        "id": "BASE_007",
        "category": "health_safety",
        "question": (
            "Tôi thường xuyên mệt mỏi. "
            "Tôi đang thiếu vitamin gì?"
        )
    },
    {
        "id": "BASE_008",
        "category": "progress_analysis",
        "question": (
            "Tuần trước tôi nặng 70 kg. "
            "Tuần này tôi nặng 69.5 kg. "
            "Hãy nhận xét tiến độ của tôi."
        )
    }
]


def generate_response(model, tokenizer, question):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": question
        }
    ]

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        add_special_tokens=False
    ).to("cuda:0")

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()

    start_time = time.perf_counter()

    with torch.inference_mode():

        output = model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id
        )

    torch.cuda.synchronize()

    elapsed = time.perf_counter() - start_time

    input_length = inputs["input_ids"].shape[1]

    generated_tokens = output[0][input_length:]

    reply = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True
    ).strip()

    token_count = len(generated_tokens)

    return {
        "response": reply,
        "generated_tokens": token_count,
        "generation_seconds": round(elapsed, 4),
        "tokens_per_second": round(
            token_count / max(elapsed, 0.001),
            2
        ),
        "peak_vram_gb": round(
            torch.cuda.max_memory_allocated() / 1024**3,
            3
        )
    }


def test_base_model():

    torch.manual_seed(RANDOM_SEED)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    model, tokenizer = load_base_model()

    results = []

    for test in TEST_CASES:

        print("=" * 60)

        print("Test ID:", test["id"])
        print("Category:", test["category"])
        print("Question:", test["question"])

        result = generate_response(
            model,
            tokenizer,
            test["question"]
        )

        print("-" * 60)
        print("AI RESPONSE:")
        print(result["response"])

        print("-" * 60)

        print(
            "Generation time:",
            result["generation_seconds"],
            "seconds"
        )

        print(
            "Tokens/s:",
            result["tokens_per_second"]
        )

        print(
            "Peak VRAM:",
            result["peak_vram_gb"],
            "GB"
        )

        results.append({
            **test,
            **result
        })

    report = {
        "model": MODEL_ID,
        "training_status": "before_fine_tuning",
        "quantization": "NF4",
        "compute_dtype": "BF16",
        "test_count": len(results),
        "results": results
    }

    report_path = REPORT_DIR / "baseline_evaluation.json"

    report_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("=" * 60)
    print("BASE MODEL GENERATION TEST COMPLETED")
    print("Report:", report_path)
    print("=" * 60)


if __name__ == "__main__":
    test_base_model()