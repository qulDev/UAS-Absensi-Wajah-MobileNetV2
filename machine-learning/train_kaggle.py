"""Latih MobileNetV2 pada split Kaggle yang sudah disiapkan."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import mkdtemp

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torchvision
from PIL import Image, ImageOps
from sklearn.metrics import confusion_matrix
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from torchvision.models import mobilenet_v2

from preprocessing import crop_single_face, normalize_crop

ROOT = Path(__file__).resolve().parents[1]
ML = ROOT / "machine-learning"
MANIFEST = ML / "results/kaggle_split.json"
WEIGHTS = ML / "models/imagenet/mobilenet_v2-7ebf99e0.pth"
DEVICE = "cuda"


def load_split(records, split):
    records = [record for record in records if record["split"] == split]
    images = torch.empty((len(records), 3, 224, 224), dtype=torch.float16)
    labels = torch.empty(len(records), dtype=torch.long)
    for index, record in enumerate(records):
        with Image.open(ROOT / record["path"]) as image:
            rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
        _, crop = crop_single_face(rgb)
        if crop is None:
            raise ValueError(f"Crop berbeda dari manifest pada indeks {index} split {split}.")
        images[index] = torch.from_numpy(normalize_crop(crop))
        labels[index] = record["label_id"]
        if (index + 1) % 250 == 0 or index + 1 == len(records):
            print(f"Siapkan {split} {index + 1}/{len(records)}", flush=True)
    return TensorDataset(images, labels)


def make_model(classes, pretrained=False):
    model = mobilenet_v2()
    if pretrained:
        if not hashlib.sha256(WEIGHTS.read_bytes()).hexdigest().startswith("7ebf99e0"):
            raise ValueError("SHA-256 bobot ImageNet tidak sesuai.")
        model.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
    model.classifier[1] = nn.Linear(model.last_channel, classes)
    return model.to(DEVICE, memory_format=torch.channels_last)


def epoch_pass(model, loader, optimizer=None):
    training = optimizer is not None
    model.train(training)
    total_loss, correct, seen = 0.0, 0, 0
    targets, predictions = [], []
    with torch.set_grad_enabled(training):
        for images, labels in loader:
            images = images.to(DEVICE, dtype=torch.float32, memory_format=torch.channels_last)
            labels = labels.to(DEVICE)
            if training:
                flip = torch.rand(len(images), 1, 1, 1, device=DEVICE) < 0.5
                images = torch.where(flip, images.flip(-1), images)
                optimizer.zero_grad(set_to_none=True)
            with torch.autocast(DEVICE, dtype=torch.bfloat16):
                logits = model(images)
                loss = nn.functional.cross_entropy(logits, labels)
            if not torch.isfinite(loss):
                raise RuntimeError("Loss tidak terbatas.")
            if training:
                loss.backward()
                optimizer.step()
            predicted = logits.argmax(1)
            total_loss += loss.item() * len(labels)
            correct += (predicted == labels).sum().item()
            seen += len(labels)
            if not training:
                targets.extend(labels.tolist())
                predictions.extend(predicted.tolist())
    return {"loss": total_loss / seen, "accuracy": correct / seen}, targets, predictions


def save_plots(output, history, matrix):
    figure, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for axis, metric in zip(axes, ("loss", "accuracy")):
        for split in ("latih", "validasi"):
            axis.plot([row["epoch"] for row in history],
                      [row[split][metric] for row in history], "o-", label=split)
        axis.set(xlabel="Epoch", ylabel=metric)
        axis.legend()
    figure.savefig(output / "kurva.png", dpi=160)
    plt.close(figure)
    figure, axis = plt.subplots(figsize=(8, 7), layout="constrained")
    result = axis.imshow(matrix, cmap="Blues")
    axis.set(xlabel="ID kelas hasil prediksi", ylabel="ID kelas aktual",
             title="Confusion matrix validasi Kaggle")
    figure.colorbar(result, ax=axis, label="Jumlah foto")
    figure.savefig(output / "confusion_matrix.png", dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 2:
        parser.error("Gunakan minimal satu epoch dan batch size dua.")

    cv2.setNumThreads(1)
    torch.set_num_threads(2)
    raw_manifest = MANIFEST.read_bytes()
    data = json.loads(raw_manifest)
    classes, records, seed = data["classes"], data["records"], data["seed"]
    torch.manual_seed(seed)
    model = make_model(len(classes), pretrained=True)
    training_records = [row for row in records if row["split"] == "latih"]
    sample = load_split(training_records[:args.batch_size], "latih")
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    metrics, *_ = epoch_pass(model, DataLoader(sample, batch_size=args.batch_size), optimizer)
    print(f"Uji satu batch CUDA lulus. Loss {metrics['loss']:.4f}", flush=True)

    torch.manual_seed(seed)
    model = make_model(len(classes), pretrained=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    train = DataLoader(load_split(records, "latih"), batch_size=args.batch_size, shuffle=True,
                       generator=torch.Generator().manual_seed(seed))
    valid = DataLoader(load_split(records, "validasi"), batch_size=args.batch_size)
    output = Path(mkdtemp(prefix="kaggle-training-", dir=MANIFEST.parent))
    print("Folder hasil:", output.relative_to(ROOT), flush=True)
    checkpoint = output / "best.pth"
    metadata = {"seed": seed, "epochs": args.epochs, "batch_size": args.batch_size,
                "lr": 3e-4, "augmentasi": "horizontal flip p=0.5", "labels": classes,
                "manifest_sha256": hashlib.sha256(raw_manifest).hexdigest(),
                "weights_sha256": hashlib.sha256(WEIGHTS.read_bytes()).hexdigest(),
                "torch": str(torch.__version__), "torchvision": str(torchvision.__version__),
                "opencv": cv2.__version__, "gpu": torch.cuda.get_device_name()}
    (output / "config.json").write_text(json.dumps(metadata, indent=2), encoding="utf8")
    history, best = [], None
    for epoch in range(1, args.epochs + 1):
        train_metrics, *_ = epoch_pass(model, train, optimizer)
        valid_metrics, *_ = epoch_pass(model, valid)
        entry = {"epoch": epoch, "latih": train_metrics, "validasi": valid_metrics}
        history.append(entry)
        print(json.dumps(entry), flush=True)
        score = (valid_metrics["accuracy"], -valid_metrics["loss"])
        if best is None or score > best:
            best = score
            torch.save({"state_dict": model.state_dict(), "epoch": epoch, "labels": classes},
                       checkpoint)

    restored = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model = make_model(len(classes))
    model.load_state_dict(restored["state_dict"])
    metrics, targets, predictions = epoch_pass(model, valid)
    assert metrics["accuracy"] == best[0] and len(targets) == len(valid.dataset)
    matrix = confusion_matrix(targets, predictions, labels=list(range(len(classes))))
    (output / "metrics.json").write_text(
        json.dumps({"history": history, "best_epoch": restored["epoch"],
                    "validation": metrics, "confusion_matrix": matrix.tolist()}, indent=2),
        encoding="utf8")
    save_plots(output, history, matrix)
    print(f"Checkpoint terverifikasi. Epoch {restored['epoch']}, accuracy {metrics['accuracy']:.2%}.",
          flush=True)


if __name__ == "__main__":
    main()
