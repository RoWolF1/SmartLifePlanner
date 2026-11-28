import torch
import numpy
import transformers
import datasets
import accelerate
import peft
import bitsandbytes
import safetensors
import huggingface_hub
import tensorboard


def check_libraries():
    print("=" * 60)
    print("SMARTLIFEPLANNER LLM ENVIRONMENT")
    print("=" * 60)

    libraries = {
        "PyTorch": torch,
        "NumPy": numpy,
        "Transformers": transformers,
        "Datasets": datasets,
        "Accelerate": accelerate,
        "PEFT": peft,
        "BitsAndBytes": bitsandbytes,
        "Safetensors": safetensors,
        "HuggingFace Hub": huggingface_hub,
        "TensorBoard": tensorboard,
    }

    for name, library in libraries.items():
        version = getattr(
            library,
            "__version__",
            "Installed"
        )

        print(f"{name}: {version}")

    print("-" * 60)

    print("CUDA available:", torch.cuda.is_available())

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")

    print("GPU:", torch.cuda.get_device_name(0))
    print("BF16:", torch.cuda.is_bf16_supported())

    print("=" * 60)
    print("LLM LIBRARIES CHECK PASSED")
    print("=" * 60)


if __name__ == "__main__":
    check_libraries()