"""
train_mobilenet_cls.py
-----------------------
Fine-tunes MobileNetV3-Small on the 400-image road surface classification
dataset (archive4). Runs entirely on CPU in ~10-15 minutes.

Class mapping to model.py CLASSES:
  Cracks          -> 2 (crack)
  Patch           -> 2 (crack)
  Potholes        -> 0 (pothole)
  Surface_Defects -> 0 (pothole)

Output: models/roadwatch_cnn.pth
Effect: detect_hazard() switches from 45% model weight to 80%.

Usage:
  python train_mobilenet_cls.py
  python train_mobilenet_cls.py --epochs 15 --lr 5e-4
"""

import argparse, os, random, json, ssl
ssl._create_default_https_context = ssl._create_unverified_context  # corporate cert workaround
import torch, torch.nn as nn, torch.optim as optim
from torch.utils.data import Dataset, DataLoader, random_split
from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
from torchvision import transforms
from PIL import Image

# ── Config ────────────────────────────────────────────────────────────────────
DATASET_BASE = os.path.join(os.path.expanduser("~"), "Downloads", "archive4_extracted")
MODEL_OUT    = os.path.join(os.path.dirname(__file__), "models", "roadwatch_cnn.pth")
META_OUT     = os.path.join(os.path.dirname(__file__), "models", "roadwatch_cnn_meta.json")
os.makedirs(os.path.dirname(MODEL_OUT), exist_ok=True)

# Must match model.py CLASSES order exactly
RW_CLASSES = ["pothole", "speed_breaker", "crack", "waterlogging", "missing_signage"]

# archive4 folder -> RW class index
FOLDER_TO_LABEL = {
    "Cracks":          2,   # crack
    "Patch":           2,   # crack (repaired)
    "Potholes":        0,   # pothole
    "Surface_Defects": 0,   # pothole (general)
}
INNER_FOLDER = {
    "Cracks":          "Cracks",
    "Patch":           "Patch",
    "Potholes":        "Potholes",
    "Surface_Defects": "Surface Defects",
}

VAL_SPLIT = 0.20
random.seed(42)

# ── Dataset ───────────────────────────────────────────────────────────────────
class RoadSurfaceDataset(Dataset):
    def __init__(self, samples, transform=None):
        self.samples   = samples   # list of (path, label)
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        path, label = self.samples[idx]
        try:
            img = Image.open(path).convert("RGB")
        except Exception:
            img = Image.new("RGB", (224, 224), (128, 128, 128))
        if self.transform:
            img = self.transform(img)
        return img, label


def build_samples():
    samples = []
    for folder, label in FOLDER_TO_LABEL.items():
        inner = INNER_FOLDER[folder]
        d = os.path.join(DATASET_BASE, folder, inner)
        if not os.path.exists(d):
            print(f"  ! Missing: {d}")
            continue
        files = [f for f in os.listdir(d) if f.lower().endswith(".jpg")]
        for f in files:
            samples.append((os.path.join(d, f), label))
        print(f"  {folder} -> class {label} ({RW_CLASSES[label]}): {len(files)} images")
    return samples


# ── Train ─────────────────────────────────────────────────────────────────────
def train(epochs=12, batch=16, lr=5e-4):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}  |  Epochs: {epochs}  |  Batch: {batch}  |  LR: {lr}\n")

    train_tf = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(p=0.2),
        transforms.ColorJitter(brightness=0.4, contrast=0.4, saturation=0.3, hue=0.05),
        transforms.RandomRotation(15),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    val_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    print("Building dataset...")
    all_samples = build_samples()
    random.shuffle(all_samples)
    n_val   = max(1, int(len(all_samples) * VAL_SPLIT))
    n_train = len(all_samples) - n_val
    train_s = all_samples[:n_train]
    val_s   = all_samples[n_train:]
    print(f"Total: {len(all_samples)}  Train: {n_train}  Val: {n_val}\n")

    train_loader = DataLoader(RoadSurfaceDataset(train_s, train_tf), batch_size=batch, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(RoadSurfaceDataset(val_s,   val_tf),   batch_size=batch, shuffle=False, num_workers=0)

    # MobileNetV3-Small with 5-class head
    model      = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    in_f       = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_f, len(RW_CLASSES))
    model      = model.to(device)

    # Phase 1: train only classifier head (epochs 1-4)
    for p in model.features.parameters():
        p.requires_grad = False

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=lr)

    best_val_acc = 0.0
    history = []

    for epoch in range(1, epochs + 1):
        # Phase 2: unfreeze backbone at epoch 5
        if epoch == 5:
            for p in model.features.parameters():
                p.requires_grad = True
            optimizer = optim.Adam(model.parameters(), lr=lr * 0.2)
            print(f"  [Epoch {epoch}] Backbone unfrozen, lr -> {lr*0.2:.2e}")

        model.train()
        run_loss, correct, total = 0.0, 0, 0
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            out  = model(imgs)
            loss = criterion(out, labels)
            loss.backward()
            optimizer.step()
            run_loss += loss.item() * len(imgs)
            correct  += (out.argmax(1) == labels).sum().item()
            total    += len(imgs)

        train_acc = correct / total * 100

        # Validate
        model.eval()
        vc, vt = 0, 0
        with torch.no_grad():
            for imgs, labels in val_loader:
                imgs, labels = imgs.to(device), labels.to(device)
                out = model(imgs)
                vc += (out.argmax(1) == labels).sum().item()
                vt += len(imgs)
        val_acc = vc / vt * 100

        marker = ""
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save(model.state_dict(), MODEL_OUT)
            marker = "  <- best"

        history.append({"epoch": epoch, "train_acc": round(train_acc,1), "val_acc": round(val_acc,1)})
        print(f"Epoch {epoch:2d}/{epochs}  loss={run_loss/total:.4f}  train={train_acc:.1f}%  val={val_acc:.1f}%{marker}")

    print(f"\nBest val accuracy: {best_val_acc:.1f}%")
    print(f"Model saved: {MODEL_OUT}")

    meta = {
        "architecture": "MobileNetV3-Small",
        "n_classes":    len(RW_CLASSES),
        "class_names":  RW_CLASSES,
        "dataset":      "archive4_road_surface_classification",
        "n_train":      n_train,
        "n_val":        n_val,
        "best_val_acc": round(best_val_acc, 2),
        "epochs":       epochs,
        "history":      history,
    }
    with open(META_OUT, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Meta saved: {META_OUT}")
    print("\nTo activate: model is already at models/roadwatch_cnn.pth")
    print("detect_hazard() will now use 80% model weight automatically.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int,   default=12)
    parser.add_argument("--batch",  type=int,   default=16)
    parser.add_argument("--lr",     type=float, default=5e-4)
    args = parser.parse_args()
    train(epochs=args.epochs, batch=args.batch, lr=args.lr)
