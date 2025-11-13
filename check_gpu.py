import torch

print("=" * 50)
print("GPU DETECTION")
print("=" * 50)

print(f"\nCUDA Available: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"CUDA Version: {torch.version.cuda}")
    print(f"GPU Count: {torch.cuda.device_count()}")
    print(f"Current GPU: {torch.cuda.current_device()}")
    print(f"GPU Name: {torch.cuda.get_device_name(0)}")
    print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
    print("\nGPU is available and will be used!")
else:
    print("\nGPU is NOT available.")
    print("\nPossible reasons:")
    print("1. No NVIDIA GPU installed")
    print("2. PyTorch CPU-only version installed")
    print("3. CUDA drivers not installed")

print("=" * 50)
