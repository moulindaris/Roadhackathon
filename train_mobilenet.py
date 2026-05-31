"""
train_mobilenet.py
------------------
Fine-tunes MobileNetV3-Small on road-damage crops from the YOLO dataset.
Saves weights to models/roadwatch_cnn.pth — drop-in replacement for the
current pretrained-only model.

YOLO class -> RoadWatch class mapping:
  3 RoadDamages   -> 0 pothole  (split 60/40 with crack for variety)
  4 SpeedBump     -> 1 speed_breaker
  5 UnsurfacedRoad-> 2 crack

Classes match model.py CLASSES[:3] for the 3 road-damage types.
We keep the full 5-class head from model.py intact (waterlogging + signage
will be trained with near-zero samples — still useful for inference).

Runtime:
  CPU  : ~30 min (use --epochs 5 for a quick test)
  GPU  : ~3 min on Colab T4

Usage:
  python train_mobilenet.py
  python train_mobilenet.py --epochs 5 --batch 16 --lr 3e-4
"""

import argparse
import os
import random
import sys

import torch
import torch.nn as nn
import torch.optim as optim
from PIL import Image
from torch.utils.data import DataLoader, Dataset, random_split
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small
from torchvision import transforms

# ── Config ────────────────────────────────────────────────────────────────────
DATASET_BASE = os.path.join(os.path.expanduser("~"), "Downloads", "archive5_extracted", "images")
MODEL_OUT    = os.path.join(os.path.dirname(__file__), "models", "roadwatch_cnn.pth")
os.makedirs(os.path.dirname(MODEL_OUT), exist_ok=True)

# RoadWatch 5 classes (must match model.py CLASSES order)
RW_CLASSES = ["pothole", "speed_breaker", "crack", "waterlogging", "missing_signage"]

# YOLO class -> RoadWatch label
YOLO_TO_RW = {
    3: 0,   # RoadDamages  -> pothole (primary) -- we'll also add crack below
    4: 1,   # SpeedBump    -> speed_breaker
    5: 2,   # UnsurfacedRoad -> crack
}
# For RoadDamages we alternate 60% pothole / 40% crack
RD_SPLIT = 0.6   # fraction -> pothole, rest -> crack

MAX_PER_CLASS = 800    # cap per RW class to keep training fast
VAL_SPLIT     = 0.15


# ── Dataset ───────────────────────────────────────────────────────────────────

class BBoxCropDataset(Dataset):
    def __init__(self, samples, transform=None):
        self.samples   = samples   # list of (img_path, lbl_path, class_id, rw_label)
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        img_path, lbl_path, yolo_cls, rw_label = self.samples[idx]
        try:
            crop = _crop_bbox(img_path, lbl_path, yolo_cls)
            if crop is None:
                raise ValueError("no bbox")
        except Exception:
            crop = Image.new("RGB", (224, 224), (128, 128, 128))

        if self.transform:
            crop = self.transform(crop)
        return crop, rw_label


def _crop_bbox(img_path, lbl_path, target_cls):
    with open(lbl_path) as f:
        lines = [l.strip().split() for l in f if l.strip()]
    bboxes = [(float(p[1]), float(p[2]), float(p[3]), float(p[4]))
              for p in lines if int(p[0]) == target_cls]
    if not bboxes:
        return None
    cx, cy, bw, bh = max(bboxes, key=lambda b: b[2] * b[3])
    img = Image.open(img_path).convert("RGB")
    W, H = img.size
    pad = 30
    x1 = max(0, int((cx - bw / 2) * W) - pad)
    y1 = max(0, int((cy - bh / 2) * H) - pad)
    x2 = min(W, int((cx + bw / 2) * W) + pad)
    y2 = min(H, int((cy + bh / 2) * H) + pad)
    if x2 - x1 < 32 or y2 - y1 < 32:
        return None
    return img.crop((x1, y1, x2, y2))


def build_sample_list(split="train"):
    img_dir = os.path.join(DATASET_BASE, split, "images")
    lbl_dir = os.path.join(DATASET_BASE, split, "labels")
    files   = sorted(os.listdir(img_dir))
    random.shuffle(files)

    per_class = {i: [] for i in range(len(RW_CLASSES))}
    rd_count  = 0

    for fname in files:
        if not fname.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        stem  = os.path.splitext(fname)[0]
        ipath = os.path.join(img_dir, fname)
        lpath = os.path.join(lbl_dir, stem + ".txt")
        if not os.path.exists(lpath):
            continue
        with open(lpath) as f:
            ids = {int(l.split()[0]) for l in f if l.strip()}

        for yolo_cls in [3, 4, 5]:
            if yolo_cls not in ids:
                continue
            if yolo_cls == 3:
                # Split RoadDamages between pothole and crack
                rw = 0 if (rd_count / max(1, rd_count + 1)) < RD_SPLIT else 2
                rd_count += 1
            else:
                rw = YOLO_TO_RW[yolo_cls]

            if len(per_class[rw]) < MAX_PER_CLASS:
                per_class[rw].append((ipath, lpath, yolo_cls, rw))

    samples = []
    for cls, lst in per_class.items():
        samples.extend(lst)
        if lst:
            print(f"  Class {cls} ({RW_CLASSES[cls]}): {len(lst)} samples")
    return samples


# ── Training ──────────────────────────────────────────────────────────────────

def train(epochs=10, batch=32, lr=1e-3, device_str="auto"):
    if device_str == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(device_str)
    print(f"Device: {device}")

    # Transforms
    train_tf = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    val_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    print("\nBuilding training dataset...")
    samples = build_sample_list("train")
    n_val   = max(1, int(len(samples) * VAL_SPLIT))
    n_train = len(samples) - n_val
    train_ds, val_ds = random_split(samples, [n_train, n_val])

    # Wrap with transform
    class WrapDS(Dataset):
        def __init__(self, subset, tf):
            self.subset = subset
            self.tf     = tf
        def __len__(self):
            return len(self.subset)
        def __getitem__(self, i):
            img_path, lbl_path, yolo_cls, rw_label = self.subset[i]
            try:
                crop = _crop_bbox(img_path, lbl_path, yolo_cls)
                if crop is None:
                    raise ValueError()
            except Exception:
                crop = Image.new("RGB", (224, 224), (100, 100, 100))
            return self.tf(crop), rw_label

    train_loader = DataLoader(WrapDS(train_ds, train_tf), batch_size=batch, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(WrapDS(val_ds,   val_tf),   batch_size=batch, shuffle=False, num_workers=0)
    print(f"Train: {n_train}  Val: {n_val}")

    # Model
    model = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    in_f  = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_f, len(RW_CLASSES))

    # Freeze backbone, train only head first
    for p in model.features.parameters():
        p.requires_grad = False
    for p in model.classifier.parameters():
        p.requires_grad = True

    model = model.to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=lr)
    scheduler = optim.lr_scheduler.OneCycleLR(optimizer, max_lr=lr, steps_per_epoch=len(train_loader), epochs=epochs)

    best_val_acc = 0.0

    for epoch in range(1, epochs + 1):
        # Unfreeze backbone after epoch 3
        if epoch == 4:
            for p in model.features.parameters():
                p.requires_grad = True
            optimizer = optim.Adam(model.parameters(), lr=lr * 0.1)
            scheduler = optim.lr_scheduler.OneCycleLR(optimizer, max_lr=lr * 0.1, steps_per_epoch=len(train_loader), epochs=epochs - 3)
            print("  [Unfroze backbone]")

        model.train()
        run_loss, correct, total = 0.0, 0, 0
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            out  = model(imgs)
            loss = criterion(out, labels)
            loss.backward()
            optimizer.step()
            scheduler.step()
            run_loss += loss.item() * imgs.size(0)
            correct  += (out.argmax(1) == labels).sum().item()
            total    += imgs.size(0)

        train_acc = correct / total * 100

        model.eval()
        v_correct, v_total = 0, 0
        with torch.no_grad():
            for imgs, labels in val_loader:
                imgs, labels = imgs.to(device), labels.to(device)
                out = model(imgs)
                v_correct += (out.argmax(1) == labels).sum().item()
                v_total   += imgs.size(0)
        val_acc = v_correct / v_total * 100

        print(f"Epoch {epoch:2d}/{epochs}  loss={run_loss/total:.4f}  train={train_acc:.1f}%  val={val_acc:.1f}%")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save(model.state_dict(), MODEL_OUT)
            print(f"  -> Saved best model (val={val_acc:.1f}%)")

    print(f"\nDone. Best val accuracy: {best_val_acc:.1f}%")
    print(f"Model saved: {MODEL_OUT}")
    print("Drop this file into roadwatch-ai/models/ to activate 80% model weight in detect_hazard().")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int,   default=10)
    parser.add_argument("--batch",  type=int,   default=32)
    parser.add_argument("--lr",     type=float, default=1e-3)
    parser.add_argument("--device", type=str,   default="auto")
    args = parser.parse_args()
    train(epochs=args.epochs, batch=args.batch, lr=args.lr, device_str=args.device)
