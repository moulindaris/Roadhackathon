"""
surface_model.py
----------------
PyTorch 1D-CNN road surface type classifier.
Input : (batch, 7, window) — accel_xyz + gyro_xyz + speed_kmh, window=300
Output: (batch, 3)         — asphalt | cobblestone | unpaved
"""

import torch
import torch.nn as nn

SURFACE_CLASSES = ["asphalt", "cobblestone", "unpaved"]

SURFACE_META = {
    "asphalt":    {"icon": "🛣️",  "color": "#22c55e", "desc": "Paved asphalt surface — good condition"},
    "cobblestone":{"icon": "🪨",  "color": "#f59e0b", "desc": "Cobblestone/brick surface — moderate roughness"},
    "unpaved":    {"icon": "🏚️", "color": "#ef4444", "desc": "Unpaved/dirt surface — poor road quality"},
}


class SurfaceCNN(nn.Module):
    def __init__(self, n_features=7, n_classes=3):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(n_features, 128, kernel_size=5, padding=2),
            nn.BatchNorm1d(128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.15),
            nn.Conv1d(128, 128, kernel_size=5, padding=2),
            nn.BatchNorm1d(128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.15),
            nn.Conv1d(128, 128, kernel_size=5, padding=2),
        )
        self.head = nn.Sequential(
            nn.BatchNorm1d(128),
            nn.Dropout(0.2),
            nn.Linear(128, 128),
            nn.ReLU(inplace=True),
            nn.Linear(128, n_classes),
        )

    def forward(self, x):
        x = self.conv(x)
        x = x.mean(dim=2)   # global average pool over time axis
        return self.head(x)


def heuristic_surface(ax, ay, az, speed_kmh=30.0):
    """
    Estimates surface type from raw accel arrays when no trained model exists.
    Returns (class_name, confidence, probabilities_dict)
    """
    import numpy as np
    mag      = np.sqrt(np.array(ax)**2 + np.array(ay)**2 + np.array(az)**2)
    roughness = float(mag.std())
    speed     = float(speed_kmh)

    if roughness < 0.8:
        probs = [0.80, 0.15, 0.05]
    elif roughness < 1.8:
        probs = [0.20, 0.65, 0.15]
    else:
        probs = [0.05, 0.20, 0.75]

    # lower speed on rough surface → bias toward unpaved
    if speed < 20 and roughness > 1.0:
        probs = [max(0.02, p * (0.5 if i != 2 else 1.8)) for i, p in enumerate(probs)]
        s = sum(probs)
        probs = [p / s for p in probs]

    idx  = int(max(range(3), key=lambda i: probs[i]))
    name = SURFACE_CLASSES[idx]
    conf = round(probs[idx], 4)
    return name, conf, {SURFACE_CLASSES[i]: round(probs[i], 4) for i in range(3)}
