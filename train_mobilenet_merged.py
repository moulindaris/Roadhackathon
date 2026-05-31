"""
train_mobilenet_merged.py
--------------------------
Retrains MobileNetV3-Small on the merged dataset:
  - archive4: 400 whole-image classification photos (pothole, crack)
  - archive2: bbox crops from 2009 YOLO-labeled dashcam frames (pothole, crack, manhole)

6-class output head matching model.py CLASSES:
  0 pothole        <- archive4 Potholes/Surface_Defects + archive2 pothole crops
  1 speed_breaker  <- no data (heuristic handles it)
  2 crack          <- archive4 Cracks/Patch + archive2 crack crops
  3 waterlogging   <- no data (heuristic handles it)
  4 missing_signage<- no data (heuristic handles it)
  5 manhole        <- archive2 manhole crops (NEW)

Saves: models/roadwatch_cnn.pth  (replaces 5-class weights)

Usage:
  python train_mobilenet_merged.py
  python train_mobilenet_merged.py --epochs 15 --batch 16
"""

import argparse, io, json, os, random, ssl, zipfile
ssl._create_default_https_context = ssl._create_unverified_context

import torch, torch.nn as nn, torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
from torchvision import transforms
from PIL import Image

# ── Paths ─────────────────────────────────────────────────────────────────────
ARCHIVE4_BASE = os.path.join(os.path.expanduser("~"), "Downloads", "archive4_extracted")
ARCHIVE2_ZIP  = os.path.join(os.path.expanduser("~"), "Downloads", "archive (2).zip")
MODEL_OUT     = os.path.join(os.path.dirname(__file__), "models", "roadwatch_cnn.pth")
META_OUT      = os.path.join(os.path.dirname(__file__), "models", "roadwatch_cnn_meta.json")
os.makedirs(os.path.dirname(MODEL_OUT), exist_ok=True)

RW_CLASSES = ["pothole", "speed_breaker", "crack", "waterlogging", "missing_signage", "manhole"]

# archive4 folder -> RW index
ARCHIVE4_LABEL = {
    "Cracks":          2,
    "Patch":           2,
    "Potholes":        0,
    "Surface_Defects": 0,
}
ARCHIVE4_INNER = {
    "Cracks": "Cracks", "Patch": "Patch",
    "Potholes": "Potholes", "Surface_Defects": "Surface Defects",
}

# archive2 YOLO class -> RW index
ARCHIVE2_LABEL = {0: 0, 1: 2, 2: 5}   # pothole, crack, manhole

MAX_ARCHIVE2_PER_CLASS = 600
VAL_SPLIT = 0.18
random.seed(42)

# ── Sample builders ────────────────────────────────────────────────────────────

def archive4_samples():
    samples = []
    for folder, label in ARCHIVE4_LABEL.items():
        d = os.path.join(ARCHIVE4_BASE, folder, ARCHIVE4_INNER[folder])
        if not os.path.exists(d):
            continue
        for f in os.listdir(d):
            if f.lower().endswith(".jpg"):
                samples.append(("file", os.path.join(d, f), label))
    print(f"  archive4: {len(samples)} whole-image samples")
    return samples


def archive2_samples():
    samples = []
    counts  = {0: 0, 1: 0, 2: 0}
    with zipfile.ZipFile(ARCHIVE2_ZIP) as z:
        names = z.namelist()
        img_files = [n for n in names if n.startswith("data/images/") and n.endswith(".jpg")]
        yolo_map  = {n.split("/")[-1].replace(".txt",""): n
                     for n in names if n.startswith("data/labels-YOLO/") and n.endswith(".txt")}
        random.shuffle(img_files)

        for fname in img_files:
            stem  = fname.split("/")[-1].replace(".jpg","")
            lpath = yolo_map.get(stem)
            if not lpath:
                continue
            with z.open(lpath) as lf:
                rows = [l.split() for l in lf.read().decode().splitlines() if l.strip()]

            for row in rows:
                cid = int(row[0])
                if cid not in ARCHIVE2_LABEL:
                    continue
                rw = ARCHIVE2_LABEL[cid]
                if counts[cid] >= MAX_ARCHIVE2_PER_CLASS:
                    continue
                cx,cy,bw,bh = float(row[1]),float(row[2]),float(row[3]),float(row[4])
                samples.append(("zip", fname, rw, cx, cy, bw, bh))
                counts[cid] += 1

    print(f"  archive2: {len(samples)} bbox-crop samples  {dict(counts)}")
    return samples


# ── Dataset ───────────────────────────────────────────────────────────────────

class MergedDataset(Dataset):
    def __init__(self, samples, transform, z=None):
        self.samples   = samples
        self.transform = transform
        self._z        = z   # kept open for zip samples

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        s = self.samples[idx]
        try:
            img = self._load(s)
        except Exception:
            img = Image.new("RGB", (224,224), (128,128,128))
        if self.transform:
            img = self.transform(img)
        return img, s[2] if s[0]=="file" else s[2]

    def _load(self, s):
        if s[0] == "file":
            return Image.open(s[1]).convert("RGB")
        # zip bbox crop: ("zip", fname, label, cx, cy, bw, bh)
        _, fname, label, cx, cy, bw, bh = s
        with self._z.open(fname) as f:
            img = Image.open(io.BytesIO(f.read())).convert("RGB")
        W, H = img.size
        pad = 20
        x1 = max(0, int((cx-bw/2)*W)-pad)
        y1 = max(0, int((cy-bh/2)*H)-pad)
        x2 = min(W, int((cx+bw/2)*W)+pad)
        y2 = min(H, int((cy+bh/2)*H)+pad)
        if x2-x1 < 20 or y2-y1 < 20:
            raise ValueError("too small")
        return img.crop((x1,y1,x2,y2))


# ── Train ─────────────────────────────────────────────────────────────────────

def train(epochs=14, batch=16, lr=5e-4):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}  Epochs: {epochs}  Batch: {batch}  LR: {lr}\n")

    print("Building merged dataset...")
    s4 = archive4_samples()
    s2 = archive2_samples()
    all_s = s4 + s2
    random.shuffle(all_s)

    n_val   = max(1, int(len(all_s)*VAL_SPLIT))
    n_train = len(all_s) - n_val
    train_s, val_s = all_s[:n_train], all_s[n_train:]
    print(f"Total: {len(all_s)}  Train: {n_train}  Val: {n_val}\n")

    from collections import Counter
    lbl_dist = Counter(s[2] if s[0]=="file" else s[2] for s in all_s)
    print("Label distribution:", {RW_CLASSES[k]:v for k,v in sorted(lbl_dist.items())})
    print()

    train_tf = transforms.Compose([
        transforms.Resize((256,256)),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(p=0.15),
        transforms.ColorJitter(brightness=0.4, contrast=0.4, saturation=0.3, hue=0.05),
        transforms.RandomRotation(20),
        transforms.ToTensor(),
        transforms.Normalize([0.485,0.456,0.406],[0.229,0.224,0.225]),
    ])
    val_tf = transforms.Compose([
        transforms.Resize((224,224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485,0.456,0.406],[0.229,0.224,0.225]),
    ])

    z = zipfile.ZipFile(ARCHIVE2_ZIP)  # keep open throughout training

    train_ds = MergedDataset(train_s, train_tf, z)
    val_ds   = MergedDataset(val_s,   val_tf,   z)
    train_loader = DataLoader(train_ds, batch_size=batch, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(val_ds,   batch_size=batch, shuffle=False, num_workers=0)

    model = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    in_f  = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_f, len(RW_CLASSES))
    model = model.to(device)

    for p in model.features.parameters():
        p.requires_grad = False

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=lr)
    best_val  = 0.0
    history   = []

    for epoch in range(1, epochs+1):
        if epoch == 5:
            for p in model.features.parameters():
                p.requires_grad = True
            optimizer = optim.Adam(model.parameters(), lr=lr*0.15)
            print(f"  [Epoch {epoch}] Backbone unfrozen, lr -> {lr*0.15:.2e}")

        model.train()
        rl, rc, rt = 0.0, 0, 0
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            out  = model(imgs)
            loss = criterion(out, labels)
            loss.backward()
            optimizer.step()
            rl += loss.item()*len(imgs)
            rc += (out.argmax(1)==labels).sum().item()
            rt += len(imgs)

        model.eval()
        vc, vt = 0, 0
        with torch.no_grad():
            for imgs, labels in val_loader:
                imgs, labels = imgs.to(device), labels.to(device)
                vc += (model(imgs).argmax(1)==labels).sum().item()
                vt += len(imgs)

        ta, va = rc/rt*100, vc/vt*100
        marker = ""
        if va > best_val:
            best_val = va
            torch.save(model.state_dict(), MODEL_OUT)
            marker = "  <- best"
        history.append({"epoch":epoch,"train":round(ta,1),"val":round(va,1)})
        print(f"Epoch {epoch:2d}/{epochs}  loss={rl/rt:.4f}  train={ta:.1f}%  val={va:.1f}%{marker}")

    z.close()
    print(f"\nBest val accuracy: {best_val:.1f}%")
    print(f"Model saved: {MODEL_OUT}")

    meta = {
        "architecture": "MobileNetV3-Small",
        "n_classes": len(RW_CLASSES),
        "class_names": RW_CLASSES,
        "dataset": "archive4 + archive2 merged",
        "n_train": n_train, "n_val": n_val,
        "best_val_acc": round(best_val,2),
        "epochs": epochs, "history": history,
    }
    with open(META_OUT,"w") as f:
        json.dump(meta, f, indent=2)
    print(f"Meta saved: {META_OUT}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int,   default=14)
    parser.add_argument("--batch",  type=int,   default=16)
    parser.add_argument("--lr",     type=float, default=5e-4)
    args = parser.parse_args()
    train(epochs=args.epochs, batch=args.batch, lr=args.lr)
