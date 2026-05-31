"""
train_mobilenet_8class.py
--------------------------
8-class MobileNetV3-Small retrain combining all 5 datasets:

  archive4   : 400  whole-image photos      (pothole, crack)
  archive2   : 1700 bbox crops              (pothole, crack, manhole)
  archive.zip: 1500 bbox crops              (speed_breaker, pothole, crack)
  archive1   : folder-classified images     (pothole, missing_signage, crack,
                                             littering, vandalism)

8-class output:
  0 pothole          1 speed_breaker   2 crack          3 waterlogging
  4 missing_signage  5 manhole         6 littering       7 vandalism

Usage:
  python train_mobilenet_8class.py
  python train_mobilenet_8class.py --epochs 20 --batch 16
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
ARCHIVE_ZIP   = os.path.join(os.path.expanduser("~"), "Downloads", "archive.zip")
ARCHIVE1_ZIP  = os.path.join(os.path.expanduser("~"), "Downloads", "archive (1).zip")
MODEL_OUT     = os.path.join(os.path.dirname(__file__), "models", "roadwatch_cnn.pth")
META_OUT      = os.path.join(os.path.dirname(__file__), "models", "roadwatch_cnn_meta.json")
os.makedirs(os.path.dirname(MODEL_OUT), exist_ok=True)

RW_CLASSES = [
    "pothole", "speed_breaker", "crack", "waterlogging",
    "missing_signage", "manhole", "littering", "vandalism",
]

# archive4 folder -> class index
A4_LABEL = {"Cracks": 2, "Patch": 2, "Potholes": 0, "Surface_Defects": 0}
A4_INNER = {"Cracks": "Cracks", "Patch": "Patch", "Potholes": "Potholes", "Surface_Defects": "Surface Defects"}

# archive2 YOLO class -> class index  (pothole=0, crack=1, manhole=2)
A2_LABEL = {0: 0, 1: 2, 2: 5}
A2_CAP   = {0: 500, 1: 500, 2: 400}

# archive.zip YOLO class -> class index (speed_breaker=0, pothole=1, crack=2)
AX_LABEL = {0: 1, 1: 0, 2: 2}
AX_CAP   = {0: 600, 1: 300, 2: 300}

# archive1 folder -> class index  (per-class cap)
A1_FOLDER_LABEL = {
    "Pothole Issues":                              0,
    "Broken Road Sign Issues":                     4,
    "Damaged Road issues":                         2,
    "Mixed Issues":                                0,
    "Littering Garbage on Public Places Issues":   6,
    "Vandalism Issues":                            7,
}
A1_CAP = {0: 200, 2: 150, 4: 600, 6: 500, 7: 600}   # per-class caps for archive1

VAL_SPLIT = 0.17
random.seed(42)


# ── Sample builders ────────────────────────────────────────────────────────────

def archive4_samples():
    samples = []
    for folder, label in A4_LABEL.items():
        d = os.path.join(ARCHIVE4_BASE, folder, A4_INNER[folder])
        if not os.path.exists(d):
            continue
        for f in os.listdir(d):
            if f.lower().endswith(".jpg"):
                samples.append(("file4", os.path.join(d, f), label))
    print(f"  archive4:    {len(samples):>5} whole-image samples")
    return samples


def zip_samples(zip_path, class_label_map, class_cap, tag, label_prefix):
    samples = []
    counts  = {k: 0 for k in class_label_map}
    with zipfile.ZipFile(zip_path) as z:
        names   = z.namelist()
        imgs    = [n for n in names if n.lower().endswith(".jpg")]
        lbl_map = {n.split("/")[-1].replace(".txt", ""): n
                   for n in names if n.endswith(".txt")}
        random.shuffle(imgs)
        for ipath in imgs:
            stem  = ipath.split("/")[-1].replace(".jpg", "")
            lpath = lbl_map.get(stem)
            if not lpath:
                continue
            with z.open(lpath) as f:
                rows = [l.split() for l in f.read().decode().splitlines() if l.strip()]
            for row in rows:
                cid = int(row[0])
                if cid not in class_label_map:
                    continue
                rw = class_label_map[cid]
                if counts[cid] >= class_cap[cid]:
                    continue
                cx, cy, bw, bh = float(row[1]), float(row[2]), float(row[3]), float(row[4])
                samples.append((tag, zip_path, ipath, rw, cx, cy, bw, bh))
                counts[cid] += 1
    print(f"  {label_prefix}: {len(samples):>5} bbox crops   {dict(counts)}")
    return samples


def archive1_samples():
    """Whole-image classification samples from archive (1).zip."""
    samples = []
    counts  = {lbl: 0 for lbl in A1_CAP}
    with zipfile.ZipFile(ARCHIVE1_ZIP) as z:
        all_files = z.namelist()
        imgs = [n for n in all_files if n.lower().endswith(".jpg")]
        random.shuffle(imgs)
        for ipath in imgs:
            parts = ipath.split("/")
            if len(parts) < 3:
                continue
            subfolder = parts[2]
            if subfolder not in A1_FOLDER_LABEL:
                continue
            label = A1_FOLDER_LABEL[subfolder]
            cap   = A1_CAP.get(label, 0)
            if counts.get(label, 0) >= cap:
                continue
            samples.append(("zip1", ARCHIVE1_ZIP, ipath, label))
            counts[label] = counts.get(label, 0) + 1
    total = len(samples)
    dist  = {RW_CLASSES[k]: v for k, v in counts.items() if v > 0}
    print(f"  archive1:    {total:>5} whole-image samples  {dist}")
    return samples


def all_samples():
    s4  = archive4_samples()
    s2  = zip_samples(ARCHIVE2_ZIP, A2_LABEL, A2_CAP, "zip2", "archive2  ")
    sx  = zip_samples(ARCHIVE_ZIP,  AX_LABEL, AX_CAP, "zipx", "archive.zip")
    s1  = archive1_samples()
    combined = s4 + s2 + sx + s1
    random.shuffle(combined)
    return combined


# ── Dataset ───────────────────────────────────────────────────────────────────

def _crop(img, cx, cy, bw, bh, pad=20):
    W, H = img.size
    x1 = max(0, int((cx - bw / 2) * W) - pad)
    y1 = max(0, int((cy - bh / 2) * H) - pad)
    x2 = min(W, int((cx + bw / 2) * W) + pad)
    y2 = min(H, int((cy + bh / 2) * H) + pad)
    if x2 - x1 < 20 or y2 - y1 < 20:
        raise ValueError("crop too small")
    return img.crop((x1, y1, x2, y2))


class FullDataset(Dataset):
    def __init__(self, samples, transform):
        self.samples   = samples
        self.transform = transform
        self._zips     = {}

    def __len__(self):
        return len(self.samples)

    def _label(self, s):
        return s[2] if s[0] == "file4" else s[3]

    def __getitem__(self, idx):
        s = self.samples[idx]
        try:
            img = self._load(s)
        except Exception:
            img = Image.new("RGB", (224, 224), (120, 120, 120))
        return self.transform(img), self._label(s)

    def _load(self, s):
        if s[0] == "file4":
            return Image.open(s[1]).convert("RGB")
        tag, zip_path, ipath, label = s[0], s[1], s[2], s[3]
        if zip_path not in self._zips:
            self._zips[zip_path] = zipfile.ZipFile(zip_path)
        z = self._zips[zip_path]
        with z.open(ipath) as f:
            img = Image.open(io.BytesIO(f.read())).convert("RGB")
        if len(s) == 8:   # bbox crop
            _, _, _, _, cx, cy, bw, bh = s
            img = _crop(img, cx, cy, bw, bh)
        return img

    def close(self):
        for z in self._zips.values():
            z.close()
        self._zips.clear()


# ── Train ─────────────────────────────────────────────────────────────────────

def train(epochs=20, batch=16, lr=5e-4):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}  Epochs: {epochs}  Batch: {batch}  LR: {lr}\n")
    print("Building 8-class dataset...")

    combined = all_samples()
    from collections import Counter
    lbl_dist = Counter(s[2] if s[0] == "file4" else s[3] for s in combined)
    print(f"  Total: {len(combined)}")
    print(f"  Labels: { {RW_CLASSES[k]: v for k, v in sorted(lbl_dist.items())} }\n")

    n_val   = max(1, int(len(combined) * VAL_SPLIT))
    n_train = len(combined) - n_val
    train_s = combined[:n_train]
    val_s   = combined[n_train:]

    train_tf = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(p=0.15),
        transforms.ColorJitter(brightness=0.4, contrast=0.4, saturation=0.3, hue=0.06),
        transforms.RandomRotation(25),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    val_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    train_ds     = FullDataset(train_s, train_tf)
    val_ds       = FullDataset(val_s,   val_tf)
    train_loader = DataLoader(train_ds, batch_size=batch, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(val_ds,   batch_size=batch, shuffle=False, num_workers=0)

    model = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    in_f  = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_f, len(RW_CLASSES))

    # Load previous weights where shapes match (warm start)
    prev_pth = MODEL_OUT
    if os.path.exists(prev_pth):
        state   = torch.load(prev_pth, map_location="cpu")
        own     = model.state_dict()
        loaded  = 0
        for k, v in state.items():
            if k in own and own[k].shape == v.shape:
                own[k] = v
                loaded += 1
        model.load_state_dict(own)
        print(f"  Warm-start: {loaded} layers matched from previous checkpoint\n")

    model = model.to(device)

    for p in model.features.parameters():
        p.requires_grad = False

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=lr)
    best_val  = 0.0
    history   = []

    for epoch in range(1, epochs + 1):
        if epoch == 5:
            for p in model.features.parameters():
                p.requires_grad = True
            optimizer = optim.Adam(model.parameters(), lr=lr * 0.15)
            print(f"  [Epoch {epoch}] Backbone unfrozen lr->{lr*0.15:.1e}")

        model.train()
        rl, rc, rt = 0.0, 0, 0
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            out  = model(imgs)
            loss = criterion(out, labels)
            loss.backward()
            optimizer.step()
            rl += loss.item() * len(imgs)
            rc += (out.argmax(1) == labels).sum().item()
            rt += len(imgs)

        model.eval()
        vc, vt = 0, 0
        with torch.no_grad():
            for imgs, labels in val_loader:
                imgs, labels = imgs.to(device), labels.to(device)
                vc += (model(imgs).argmax(1) == labels).sum().item()
                vt += len(imgs)

        ta, va = rc / rt * 100, vc / vt * 100
        marker = ""
        if va > best_val:
            best_val = va
            torch.save(model.state_dict(), MODEL_OUT)
            marker = "  <- best"
        history.append({"epoch": epoch, "train": round(ta, 1), "val": round(va, 1)})
        print(f"Epoch {epoch:2d}/{epochs}  loss={rl/rt:.4f}  train={ta:.1f}%  val={va:.1f}%{marker}")

    train_ds.close()
    val_ds.close()

    print(f"\nBest val accuracy: {best_val:.1f}%")
    print(f"Model saved: {MODEL_OUT}")

    meta = {
        "architecture": "MobileNetV3-Small",
        "n_classes":    len(RW_CLASSES),
        "class_names":  RW_CLASSES,
        "datasets":     ["archive4", "archive2", "archive.zip", "archive1"],
        "n_train":      n_train, "n_val": n_val,
        "best_val_acc": round(best_val, 2),
        "epochs":       epochs, "history": history,
        "label_dist":   {RW_CLASSES[k]: v for k, v in sorted(lbl_dist.items())},
    }
    with open(META_OUT, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Meta:  {META_OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int,   default=20)
    parser.add_argument("--batch",  type=int,   default=16)
    parser.add_argument("--lr",     type=float, default=5e-4)
    args = parser.parse_args()
    train(epochs=args.epochs, batch=args.batch, lr=args.lr)
