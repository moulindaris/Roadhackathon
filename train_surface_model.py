"""
train_surface_model.py
-----------------------
Train the 1D-CNN road surface type classifier (SurfaceCNN) on the
PVS Passive Vehicular Sensors Dataset from Kaggle.

Classes: asphalt(0)  cobblestone(1)  unpaved(2)

Run on Google Colab (recommended — ~10 min on T4 GPU):
  1. Upload this file to Colab
  2. Add Kaggle API credentials  (kaggle.json)
  3. python train_surface_model.py

Run locally (if you have the PVS CSVs):
  python train_surface_model.py --data_dir /path/to/pvs --epochs 50

Usage:
  python train_surface_model.py [--data_dir DIR] [--epochs N] [--batch N] [--window N]
"""

import argparse, json, os, random
import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import Dataset, DataLoader
except ImportError:
    raise SystemExit("PyTorch required: pip install torch")

# ── Config ─────────────────────────────────────────────────────────────────────

SURFACE_CLASSES = ["asphalt", "cobblestone", "unpaved"]
FEATURES        = ["accel_x", "accel_y", "accel_z", "gyro_x", "gyro_y", "gyro_z", "speed_kmh"]
MODEL_OUT       = os.path.join(os.path.dirname(__file__), "models", "surface_model.pth")
META_OUT        = os.path.join(os.path.dirname(__file__), "models", "surface_model_meta.json")
os.makedirs(os.path.dirname(MODEL_OUT), exist_ok=True)

# PVS dataset surface type label column and values
PVS_LABEL_COL   = "surface_type"
PVS_LABEL_MAP   = {"asphalt": 0, "cobblestone": 1, "unpaved": 2}

random.seed(42)
np.random.seed(42)

# ── Model (duplicated so script is self-contained) ──────────────────────────────

class SurfaceCNN(nn.Module):
    def __init__(self, n_features=7, n_classes=3):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(n_features, 128, kernel_size=5, padding=2),
            nn.BatchNorm1d(128), nn.ReLU(inplace=True), nn.Dropout(0.15),
            nn.Conv1d(128, 128, kernel_size=5, padding=2),
            nn.BatchNorm1d(128), nn.ReLU(inplace=True), nn.Dropout(0.15),
            nn.Conv1d(128, 128, kernel_size=5, padding=2),
        )
        self.head = nn.Sequential(
            nn.BatchNorm1d(128), nn.Dropout(0.2),
            nn.Linear(128, 128), nn.ReLU(inplace=True),
            nn.Linear(128, n_classes),
        )

    def forward(self, x):
        x = self.conv(x)
        x = x.mean(dim=2)
        return self.head(x)


# ── Dataset ────────────────────────────────────────────────────────────────────

def load_pvs_csv(data_dir, window=300, step=150):
    """
    Loads PVS CSV files and creates windowed samples.
    Expected CSV format (per PVS dataset):
      columns include accel_x/y/z, gyro_x/y/z, speed_kmh, surface_type
    """
    import pandas as pd
    from pathlib import Path

    samples, labels = [], []

    for csv_file in Path(data_dir).glob("**/*.csv"):
        try:
            df = pd.read_csv(csv_file)
        except Exception:
            continue

        # Normalize column names
        df.columns = [c.lower().strip().replace(" ", "_") for c in df.columns]

        # Find surface label column
        label_col = None
        for candidate in ["surface_type", "road_type", "class", "label"]:
            if candidate in df.columns:
                label_col = candidate
                break
        if label_col is None:
            continue

        # Check required feature columns exist
        feat_cols = []
        for f in FEATURES:
            matches = [c for c in df.columns if f in c]
            if matches:
                feat_cols.append(matches[0])
        if len(feat_cols) < 3:
            continue

        # Map labels
        unique_labels = df[label_col].str.lower().unique()
        label_map = {}
        for ul in unique_labels:
            for name, idx in PVS_LABEL_MAP.items():
                if name in ul:
                    label_map[ul] = idx
                    break

        df["_label"] = df[label_col].str.lower().map(label_map)
        df = df.dropna(subset=["_label"])
        if df.empty:
            continue

        arr  = df[feat_cols[:7]].values.astype(np.float32)
        lbls = df["_label"].values.astype(int)

        # Pad features to 7 if fewer found
        if arr.shape[1] < 7:
            pad = np.zeros((len(arr), 7 - arr.shape[1]), dtype=np.float32)
            arr = np.concatenate([arr, pad], axis=1)

        # Normalize per-feature
        mu, sigma = arr.mean(axis=0), arr.std(axis=0) + 1e-8
        arr = (arr - mu) / sigma

        # Sliding windows
        for start in range(0, len(arr) - window, step):
            win = arr[start:start + window]
            # majority label in window
            window_labels = lbls[start:start + window]
            counts = np.bincount(window_labels, minlength=3)
            lbl = int(counts.argmax())
            samples.append(win.T)   # (7, 300) — channels_first for Conv1d
            labels.append(lbl)

    print(f"Loaded {len(samples)} windows from {data_dir}")
    return samples, labels


class SurfaceDataset(Dataset):
    def __init__(self, samples, labels):
        self.X = [torch.tensor(s, dtype=torch.float32) for s in samples]
        self.y = torch.tensor(labels, dtype=torch.long)

    def __len__(self):
        return len(self.X)

    def __getitem__(self, i):
        return self.X[i], self.y[i]


def synthetic_dataset(n=2000, window=300):
    """
    Generates synthetic IMU windows for each surface class.
    Used when no real dataset is available (demonstration only).
    """
    samples, labels = [], []
    for _ in range(n):
        cls = random.randint(0, 2)
        t   = np.linspace(0, 10, window)

        if cls == 0:   # asphalt — low noise
            ax = np.random.normal(0, 0.3, window)
            ay = np.random.normal(0, 0.3, window)
            az = np.random.normal(9.8, 0.4, window)
            gx = np.random.normal(0, 0.05, window)
            gy = np.random.normal(0, 0.05, window)
            gz = np.random.normal(0, 0.05, window)
            sp = np.random.uniform(40, 80) * np.ones(window)
        elif cls == 1: # cobblestone — periodic bumps
            ax = np.random.normal(0, 0.8, window) + 0.6*np.sin(2*np.pi*3*t)
            ay = np.random.normal(0, 0.8, window) + 0.4*np.sin(2*np.pi*3*t + 1)
            az = np.random.normal(9.8, 1.2, window) + 0.8*np.sin(2*np.pi*3*t)
            gx = np.random.normal(0, 0.15, window)
            gy = np.random.normal(0, 0.15, window)
            gz = np.random.normal(0, 0.10, window)
            sp = np.random.uniform(20, 40) * np.ones(window)
        else:          # unpaved — high random noise
            ax = np.random.normal(0, 2.0, window)
            ay = np.random.normal(0, 2.0, window)
            az = np.random.normal(9.8, 3.0, window)
            gx = np.random.normal(0, 0.40, window)
            gy = np.random.normal(0, 0.40, window)
            gz = np.random.normal(0, 0.30, window)
            sp = np.random.uniform(10, 30) * np.ones(window)

        win = np.stack([ax, ay, az, gx, gy, gz, sp], axis=0).astype(np.float32)
        samples.append(win)
        labels.append(cls)

    print(f"Synthetic dataset: {n} windows")
    return samples, labels


# ── Train ──────────────────────────────────────────────────────────────────────

def train(data_dir=None, epochs=60, batch=64, lr=1e-3, window=300):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}  Epochs: {epochs}  Batch: {batch}\n")

    if data_dir and os.path.isdir(data_dir):
        samples, labels = load_pvs_csv(data_dir, window=window)
        source = "pvs_dataset"
    else:
        print("No data_dir provided — using synthetic dataset (demo quality only).")
        samples, labels = synthetic_dataset(n=3000, window=window)
        source = "synthetic"

    from collections import Counter
    dist = Counter(labels)
    print(f"Total: {len(samples)}  Distribution: {dict(dist)}\n")

    n_val    = max(1, int(len(samples) * 0.15))
    idx      = list(range(len(samples)))
    random.shuffle(idx)
    val_idx  = idx[:n_val]
    tr_idx   = idx[n_val:]

    tr_samples  = [samples[i] for i in tr_idx]
    tr_labels   = [labels[i]  for i in tr_idx]
    val_samples = [samples[i] for i in val_idx]
    val_labels  = [labels[i]  for i in val_idx]

    train_ds  = SurfaceDataset(tr_samples,  tr_labels)
    val_ds    = SurfaceDataset(val_samples, val_labels)
    train_loader = DataLoader(train_ds, batch_size=batch, shuffle=True,  num_workers=0)
    val_loader   = DataLoader(val_ds,   batch_size=batch, shuffle=False, num_workers=0)

    model     = SurfaceCNN(n_features=7, n_classes=3).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=lr)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    best_val  = 0.0
    history   = []

    for epoch in range(1, epochs + 1):
        model.train()
        rl, rc, rt = 0.0, 0, 0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            out  = model(x)
            loss = criterion(out, y)
            loss.backward()
            optimizer.step()
            rl += loss.item() * len(x)
            rc += (out.argmax(1) == y).sum().item()
            rt += len(x)
        scheduler.step()

        model.eval()
        vc, vt = 0, 0
        with torch.no_grad():
            for x, y in val_loader:
                x, y = x.to(device), y.to(device)
                vc += (model(x).argmax(1) == y).sum().item()
                vt += len(x)

        ta, va = rc / rt * 100, vc / vt * 100
        marker = ""
        if va > best_val:
            best_val = va
            torch.save(model.state_dict(), MODEL_OUT)
            marker = "  <- best"
        history.append({"epoch": epoch, "train": round(ta, 1), "val": round(va, 1)})
        if epoch % 5 == 0 or epoch == 1 or marker:
            print(f"Epoch {epoch:3d}/{epochs}  loss={rl/rt:.4f}  train={ta:.1f}%  val={va:.1f}%{marker}")

    print(f"\nBest val accuracy: {best_val:.1f}%")
    print(f"Model: {MODEL_OUT}")

    meta = {
        "architecture":  "SurfaceCNN-1D",
        "n_classes":     3,
        "class_names":   SURFACE_CLASSES,
        "n_features":    7,
        "window_size":   window,
        "training_source": source,
        "best_val_acc":  round(best_val, 2),
        "epochs":        epochs,
        "history":       history,
    }
    with open(META_OUT, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Meta:  {META_OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str,   default=None)
    parser.add_argument("--epochs",   type=int,   default=60)
    parser.add_argument("--batch",    type=int,   default=64)
    parser.add_argument("--lr",       type=float, default=1e-3)
    parser.add_argument("--window",   type=int,   default=300)
    args = parser.parse_args()
    train(data_dir=args.data_dir, epochs=args.epochs,
          batch=args.batch, lr=args.lr, window=args.window)
