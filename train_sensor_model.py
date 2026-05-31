"""
train_sensor_model.py
---------------------
Trains a Random Forest classifier on windowed IMU features from the labeled
Larisa recording, then saves the model as sensor_model.pkl.

Features per window (20-sample window ≈ 0.2s at 100Hz):
  accel_x mean/std/max, accel_y mean/std/max, accel_z mean/std/max,
  gyro_x mean/std, gyro_y mean/std, gyro_z mean/std,
  vibration magnitude mean/max,
  speed (from GPS nearest sample)

Labels (output classes):
  0 = no_anomaly
  1 = pothole       (depression)
  2 = speed_breaker (bump)
  3 = crack

Usage:
  python train_sensor_model.py
  -> writes sensor_model.pkl  (sklearn Pipeline: scaler + RF)
  -> prints accuracy + classification report
"""

import pickle
import os
import json
import numpy as np
from collections import Counter

# ── Paths ─────────────────────────────────────────────────────────────────────
PICKLE_DIR  = r"C:\Users\MOULIN DARIS\Downloads\archive3_extracted"
LABELED_FILE = os.path.join(PICKLE_DIR, "larisa_07_10_2023.pkl")
MODEL_OUT   = os.path.join(os.path.dirname(__file__), "sensor_model.pkl")
META_OUT    = os.path.join(os.path.dirname(__file__), "sensor_model_meta.json")

WINDOW      = 20    # IMU samples per window
STEP        = 10    # slide step (50% overlap)
IMU_HZ      = 100.0

LABEL_MAP = {
    "no_anomaly":  0,
    "depression":  1,   # pothole
    "bump":        2,   # speed_breaker
    "crack":       3,
    "manhole":     -1,  # excluded
}

CLASS_NAMES = ["no_anomaly", "pothole", "speed_breaker", "crack"]


# ── Feature extraction ────────────────────────────────────────────────────────

def extract_window_features(ax, ay, az, gx, gy, gz, speed):
    mag  = np.sqrt(ax**2 + ay**2 + az**2)
    feat = [
        ax.mean(), ax.std(), ax.max(),
        ay.mean(), ay.std(), ay.max(),
        az.mean(), az.std(), az.max(),
        gx.mean(), gx.std(),
        gy.mean(), gy.std(),
        gz.mean(), gz.std(),
        mag.mean(), mag.max(),
        float(speed),
    ]
    return feat

FEATURE_NAMES = [
    "ax_mean","ax_std","ax_max",
    "ay_mean","ay_std","ay_max",
    "az_mean","az_std","az_max",
    "gx_mean","gx_std",
    "gy_mean","gy_std",
    "gz_mean","gz_std",
    "vib_mean","vib_max",
    "speed",
]


def build_dataset(data):
    imu      = data["imu"]
    gps      = data["gps"]
    labels   = data["labels"]
    t_rel    = imu["time"]["rel"]
    ax, ay, az = imu["accel"]["x"], imu["accel"]["y"], imu["accel"]["z"]
    gx, gy, gz = imu["gyro"]["x"],  imu["gyro"]["y"],  imu["gyro"]["z"]
    gps_t    = gps.get("time", {}).get("rel", None)
    n_imu    = len(t_rel)
    n_gps    = len(gps["lat"])
    ratio    = n_gps / n_imu

    # Build a time -> label index for fast lookup
    # For each label create a time range that is "positive"
    def get_label_at_time(t):
        for lbl in labels:
            if lbl["rel_t_start"] <= t <= lbl["rel_t_end"]:
                return LABEL_MAP.get(lbl["anomaly"], -1)
        return 0  # no_anomaly

    X, y = [], []
    for start in range(0, n_imu - WINDOW, STEP):
        end   = start + WINDOW
        w_mid = float(t_rel[(start + end) // 2])

        # GPS speed
        gi    = min(int(((start + end) // 2) * ratio), n_gps - 1)
        speed = float(gps["speed"][gi]) * 3.6  # m/s -> km/h

        feat  = extract_window_features(
            ax[start:end], ay[start:end], az[start:end],
            gx[start:end], gy[start:end], gz[start:end],
            speed
        )

        label = get_label_at_time(w_mid)
        if label == -1:
            continue  # skip manhole

        X.append(feat)
        y.append(label)

    return np.array(X), np.array(y)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import classification_report, accuracy_score

    print("Loading labeled data...")
    with open(LABELED_FILE, "rb") as fh:
        data = pickle.load(fh)

    print("Extracting windowed features...")
    X, y = build_dataset(data)
    print(f"  Windows: {len(X):,}  |  Features: {X.shape[1]}")
    print(f"  Class distribution: {dict(Counter(y))}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("\nTraining Random Forest (100 trees)...")
    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("clf",    RandomForestClassifier(
            n_estimators=100,
            max_depth=12,
            min_samples_leaf=5,
            n_jobs=-1,
            random_state=42,
            class_weight="balanced",
        )),
    ])
    pipe.fit(X_train, y_train)

    y_pred = pipe.predict(X_test)
    acc    = accuracy_score(y_test, y_pred)
    print(f"\nTest accuracy: {acc:.4f}")
    print()
    print(classification_report(y_test, y_pred, target_names=CLASS_NAMES))

    # Feature importances
    rf    = pipe.named_steps["clf"]
    imps  = rf.feature_importances_
    fi    = sorted(zip(FEATURE_NAMES, imps), key=lambda x: -x[1])
    print("Top 10 feature importances:")
    for name, imp in fi[:10]:
        bar = "#" * int(imp * 200)
        print(f"  {name:<15} {imp:.4f}  {bar}")

    # Save model
    with open(MODEL_OUT, "wb") as fh:
        pickle.dump(pipe, fh)
    print(f"\nModel saved -> {MODEL_OUT}")

    # Save metadata
    meta = {
        "accuracy":       round(acc, 4),
        "n_train":        len(X_train),
        "n_test":         len(X_test),
        "window_samples": WINDOW,
        "step_samples":   STEP,
        "imu_hz":         IMU_HZ,
        "feature_names":  FEATURE_NAMES,
        "class_names":    CLASS_NAMES,
        "class_map":      {str(i): n for i, n in enumerate(CLASS_NAMES)},
        "feature_importances": {n: round(float(v), 5) for n, v in fi},
    }
    with open(META_OUT, "w") as fh:
        json.dump(meta, fh, indent=2)
    print(f"Meta saved   -> {META_OUT}")


if __name__ == "__main__":
    main()
