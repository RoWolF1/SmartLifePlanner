LORA_RANK = 16

LORA_ALPHA = 32

LORA_DROPOUT = 0.05

LORA_TARGET_MODULES = [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj"
]

NUM_EPOCHS = 3

LEARNING_RATE = 2e-4

TRAIN_BATCH_SIZE = 2

EVAL_BATCH_SIZE = 2

GRADIENT_ACCUMULATION_STEPS = 8

WARMUP_RATIO = 0.1

WEIGHT_DECAY = 0.01

MAX_GRAD_NORM = 1.0

LOGGING_STEPS = 1

OPTIMIZER = "paged_adamw_8bit"

LR_SCHEDULER = "cosine"

MODEL_VERSION = "slp-generative-v0.1"