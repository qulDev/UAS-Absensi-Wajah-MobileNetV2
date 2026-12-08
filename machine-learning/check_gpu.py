import torch
from torchvision.models import mobilenet_v2

if not torch.cuda.is_available():
    raise SystemExit("CUDA tidak terdeteksi oleh PyTorch.")

model = mobilenet_v2(weights=None).eval().cuda()
with torch.inference_mode():
    output = model(torch.zeros(1, 3, 224, 224, device="cuda"))
    assert output.shape == (1, 1000) and output.isfinite().all()
print("Uji MobileNetV2 berhasil:", torch.cuda.get_device_name(0))
