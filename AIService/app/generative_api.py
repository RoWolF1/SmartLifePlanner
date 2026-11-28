import torch
from threading import Lock
from fastapi import FastAPI
from pydantic import BaseModel, Field
from peft import PeftModel

from training.llm_loader import load_base_model
from training.llm_config import ROOT_DIR, SYSTEM_PROMPT


app = FastAPI(title="SmartLifePlanner Generative AI")

ADAPTER_PATH = (
    ROOT_DIR
    / "models/generative/adapter/v0.2"
    / "train_20261126_061545_275501"
)

model, tokenizer = load_base_model()

model = PeftModel.from_pretrained(
    model,
    str(ADAPTER_PATH),
    is_trainable=False
)

model.config.use_cache = True
model.eval()

generation_lock = Lock()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    context: str = Field(default="", max_length=8000)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model": "slp-generative-v0.2",
        "gpu": torch.cuda.get_device_name(0),
        "ready": True
    }


@app.post("/ai/generate")
def generate(request: ChatRequest):

    messages = [
        {
            "role": "system",
            "content": (
    SYSTEM_PROMPT
    + "\nHãy trả lời hoàn toàn bằng tiếng Việt."
    + "\nƯu tiên số liệu thực tế được cung cấp."
    + "\nKhông tự bịa hoặc thay đổi số liệu."
    + "\nDữ liệu từ SQL Server:\n"
    + request.context)
        },
        {
            "role": "user",
            "content": request.message
        }
    ]

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    with generation_lock:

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
        ).strip()

    return {
        "reply": answer,
        "model_version": "slp-generative-v0.2"
    }