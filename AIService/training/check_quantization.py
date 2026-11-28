import torch
import bitsandbytes as bnb


def check_quantization():
    print("=" * 60)
    print("SMARTLIFEPLANNER QUANTIZATION CHECK")
    print("=" * 60)

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")

    device = torch.device("cuda:0")

    print("GPU:", torch.cuda.get_device_name(0))
    print("BitsAndBytes:", bnb.__version__)

    layer = bnb.nn.Linear4bit(
        input_features=128,
        output_features=64,
        bias=False,
        compute_dtype=torch.bfloat16,
        compress_statistics=True,
        quant_type="nf4"
    ).to(device)

    x = torch.randn(
        4,
        128,
        device=device,
        dtype=torch.bfloat16,
        requires_grad=True
    )

    output = layer(x)

    loss = output.float().square().mean()

    loss.backward()

    torch.cuda.synchronize()

    assert torch.isfinite(output).all().item()
    assert x.grad is not None
    assert torch.isfinite(x.grad).all().item()

    print("Quantization: NF4")
    print("Compute dtype: BF16")
    print("Output shape:", output.shape)
    print("Output device:", output.device)
    print("Loss:", loss.item())
    print("Forward pass: PASSED")
    print("Backward pass: PASSED")

    print("=" * 60)
    print("4-BIT QUANTIZATION PASSED")
    print("=" * 60)


if __name__ == "__main__":
    check_quantization()