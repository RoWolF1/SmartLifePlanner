import torch
from peft import PeftModel

from training.llm_loader import load_base_model
from training.llm_config import ROOT_DIR, SYSTEM_PROMPT


ADAPTER_PATH = (
    ROOT_DIR
    / "models/generative/adapter/v0.2"
    / "train_20261126_061545_275501"
)


print("Dang khoi dong SmartLifePlanner AI...")

model, tokenizer = load_base_model()

model = PeftModel.from_pretrained(
    model,
    str(ADAPTER_PATH),
    is_trainable=False
)

model.config.use_cache = True
model.eval()

print("\nSMARTLIFEPLANNER AI V0.2 READY")
print("Nhap exit de thoat.\n")

messages = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT
    }
]

while True:

    question = input("Ban: ").strip()

    if question.lower() == "exit":
        break

    if not question:
        continue

    messages.append({
        "role": "user",
        "content": question
    })

    prompt = tokenizer.apply_chat_template(
        messages[:1] + messages[1:][-7:],
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        add_special_tokens=False
    ).to("cuda")

    with torch.inference_mode():

        outputs = model.generate(
            **inputs,
            max_new_tokens=256,
            do_sample=False,
            use_cache=True,
            pad_token_id=tokenizer.eos_token_id
        )

    answer = tokenizer.decode(
        outputs[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True
    )

    print(f"\nAI: {answer}\n")

    messages.append({
        "role": "assistant",
        "content": answer
    })