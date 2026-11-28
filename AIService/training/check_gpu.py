import torch


def check_gpu():
    print("=" * 60)
    print("SMARTLIFEPLANNER GPU CHECK")
    print("=" * 60)

    print("PyTorch version:", torch.__version__)
    print("CUDA available:", torch.cuda.is_available())
    print("CUDA runtime:", torch.version.cuda)

    if not torch.cuda.is_available():
        print("ERROR: CUDA GPU NOT AVAILABLE")
        return

    device = torch.device("cuda:0")

    properties = torch.cuda.get_device_properties(0)

    print("GPU name:", properties.name)

    print(
        "Total VRAM:",
        round(properties.total_memory / 1024**3, 2),
        "GB"
    )

    print(
        "Compute capability:",
        torch.cuda.get_device_capability(0)
    )

    print(
        "BF16 supported:",
        torch.cuda.is_bf16_supported()
    )

    print("Testing GPU computation...")

    a = torch.randn(1024, 1024, device=device)
    b = torch.randn(1024, 1024, device=device)

    result = torch.matmul(a, b)

    torch.cuda.synchronize()

    print("Result shape:", result.shape)
    print("Result device:", result.device)

    print("=" * 60)
    print("GPU COMPUTATION PASSED")
    print("=" * 60)


if __name__ == "__main__":
    check_gpu()