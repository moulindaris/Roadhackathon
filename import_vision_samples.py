"""
import_vision_samples.py
------------------------
Imports a diverse sample of road-damage images from the YOLO dataset
(archive 5) into RoadWatch DB as real reports with actual image crops.

Source: Downloads/archive5_extracted/images/
Classes used:
  3 = RoadDamages   -> pothole / crack (alternating for variety)
  4 = SpeedBump     -> speed_breaker
  5 = UnsurfacedRoad-> crack

Strategy:
  - 80 RoadDamages (40 -> pothole, 40 -> crack)
  - 30 SpeedBump    -> speed_breaker
  - 20 UnsurfacedRoad -> crack
  = 130 sample reports with real JPEG images

GPS assignment: spread across Indian cities to match project theme.
(Original footage is from Greece — remapped for demo plausibility.)

Run once: python import_vision_samples.py
Re-run safe: checks user_id='yolo_dataset' to skip.
"""

import os
import json
import hashlib
import random
import shutil
import sqlite3
from PIL import Image

# ── Config ────────────────────────────────────────────────────────────────────
DATASET_BASE = os.path.join(os.path.expanduser("~"), "Downloads", "archive5_extracted", "images")
TRAIN_IMG    = os.path.join(DATASET_BASE, "train", "images")
TRAIN_LBL    = os.path.join(DATASET_BASE, "train", "labels")
DB_PATH      = os.path.join(os.path.dirname(__file__), "roadwatch.db")
UPLOAD_DIR   = os.path.join(os.path.dirname(__file__), "uploads")

YOLO_CLASSES = ['HMV', 'LMV', 'Pedestrian', 'RoadDamages', 'SpeedBump', 'UnsurfacedRoad']

# YOLO class id -> (hazard_type, max_samples)
IMPORT_TARGETS = {
    3: [("pothole", 40), ("crack", 40)],   # RoadDamages
    4: [("speed_breaker", 30)],             # SpeedBump
    5: [("crack", 20)],                    # UnsurfacedRoad
}

# Indian city GPS clusters for demo plausibility
CITY_GPS = {
    "Chennai":    [(13.0827, 80.2707), (13.0674, 80.2376), (13.1067, 80.2206), (13.0500, 80.2824)],
    "Coimbatore": [(11.0168, 76.9558), (11.0238, 77.0067), (10.9981, 76.9718)],
    "Madurai":    [(9.9252, 78.1198),  (9.9156, 78.1337),  (9.9312, 78.0955)],
    "Salem":      [(11.6643, 78.1460), (11.6731, 78.1623), (11.6510, 78.1225)],
    "Tiruchirappalli": [(10.7905, 78.7047), (10.8098, 78.6937)],
    "Tirunelveli":     [(8.7139,  77.7567), (8.7023,  77.7431)],
}
ALL_GPS = [(lat + random.uniform(-0.005, 0.005), lon + random.uniform(-0.005, 0.005), city)
           for city, pts in CITY_GPS.items() for (lat, lon) in pts]

SEVERITY_BY_HAZARD = {
    "pothole":       ["high", "high", "medium", "medium", "low"],
    "crack":         ["medium", "medium", "low", "low", "high"],
    "speed_breaker": ["medium", "low", "medium"],
}

SOURCE_TAG = "yolo_dataset"

random.seed(42)

# ── DB helpers ────────────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def already_imported(cur):
    cur.execute("SELECT COUNT(*) as c FROM reports WHERE user_id=?", (SOURCE_TAG,))
    return cur.fetchone()["c"] > 0

# ── Image crop ────────────────────────────────────────────────────────────────
def crop_largest_bbox(img_path, label_path, target_class_id):
    """Return a PIL Image cropped to the largest bbox of target_class_id, or None."""
    if not os.path.exists(label_path):
        return None
    with open(label_path) as f:
        lines = [l.strip().split() for l in f if l.strip()]
    bboxes = [(float(p[1]), float(p[2]), float(p[3]), float(p[4]))
              for p in lines if int(p[0]) == target_class_id]
    if not bboxes:
        return None
    # Largest by area
    cx, cy, bw, bh = max(bboxes, key=lambda b: b[2] * b[3])
    try:
        img = Image.open(img_path).convert("RGB")
    except Exception:
        return None
    W, H = img.size
    x1 = max(0, int((cx - bw / 2) * W))
    y1 = max(0, int((cy - bh / 2) * H))
    x2 = min(W, int((cx + bw / 2) * W))
    y2 = min(H, int((cy + bh / 2) * H))
    if x2 - x1 < 32 or y2 - y1 < 32:
        return None
    # Add some padding for context
    pad = 40
    x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
    x2, y2 = min(W, x2 + pad), min(H, y2 + pad)
    return img.crop((x1, y1, x2, y2))

# ── Main import ───────────────────────────────────────────────────────────────
def main():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    conn = get_db()
    cur  = conn.cursor()

    if already_imported(cur):
        print(f"Already imported (user_id={SOURCE_TAG}). Delete those rows to re-import.")
        conn.close()
        return

    # Build file list per target class
    all_files = sorted(os.listdir(TRAIN_IMG))
    random.shuffle(all_files)

    # Group files that have each target class
    class_files = {cid: [] for cid in IMPORT_TARGETS}
    for fname in all_files:
        if not fname.endswith(('.jpg', '.jpeg', '.png')):
            continue
        stem  = os.path.splitext(fname)[0]
        lpath = os.path.join(TRAIN_LBL, stem + ".txt")
        if not os.path.exists(lpath):
            continue
        with open(lpath) as f:
            ids = {int(l.split()[0]) for l in f if l.strip()}
        for cid in IMPORT_TARGETS:
            if cid in ids:
                class_files[cid].append(fname)

    print("Files per target class:")
    for cid, files in class_files.items():
        print(f"  [{cid}] {YOLO_CLASSES[cid]}: {len(files)} files")

    total = 0
    gps_idx = 0

    for class_id, targets in IMPORT_TARGETS.items():
        files = class_files[class_id]
        # Split files evenly across hazard types for this class
        files_per_target = len(files) // len(targets) if targets else 0

        for t_idx, (hazard_type, n_samples) in enumerate(targets):
            subset = files[t_idx * files_per_target : t_idx * files_per_target + n_samples * 3]

            imported = 0
            for fname in subset:
                if imported >= n_samples:
                    break
                stem   = os.path.splitext(fname)[0]
                ipath  = os.path.join(TRAIN_IMG, fname)
                lpath  = os.path.join(TRAIN_LBL, stem + ".txt")

                cropped = crop_largest_bbox(ipath, lpath, class_id)
                if cropped is None:
                    continue

                # Save to uploads/
                out_name = f"yolo_{stem[:40]}_{class_id}_{hazard_type}.jpg"
                out_path = os.path.join(UPLOAD_DIR, out_name)
                try:
                    cropped.save(out_path, "JPEG", quality=85)
                except Exception as e:
                    print(f"  save error: {e}")
                    continue

                # GPS assignment
                lat, lon, city = ALL_GPS[gps_idx % len(ALL_GPS)]
                lat += random.uniform(-0.002, 0.002)
                lon += random.uniform(-0.002, 0.002)
                gps_idx += 1

                severity = SEVERITY_BY_HAZARD.get(hazard_type, ["medium"])[imported % len(SEVERITY_BY_HAZARD.get(hazard_type, ["medium"]))]
                confidence = {"high": 0.88, "medium": 0.74, "low": 0.61}[severity]

                # District/city from our city list
                district = city
                address = f"{city}, Tamil Nadu, India"
                desc = f"Vision AI detected {YOLO_CLASSES[class_id]} via dashcam frame analysis. YOLO class: {YOLO_CLASSES[class_id]}."

                cur.execute("""
                    INSERT INTO reports
                        (hazard_type, severity, latitude, longitude, address, description,
                         image_path, confidence, status, district, city,
                         user_id, priority, civic_points)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    hazard_type, severity, lat, lon,
                    address, desc, out_path, confidence,
                    "pending", district, city,
                    SOURCE_TAG,
                    "high" if severity == "high" else "moderate" if severity == "medium" else "low",
                    0,
                ))
                imported += 1
                total += 1

            print(f"  [{class_id}] {YOLO_CLASSES[class_id]} -> {hazard_type}: {imported} reports")

    conn.commit()
    conn.close()
    print(f"\nDone. Total vision reports imported: {total}")
    print(f"Images saved to: {UPLOAD_DIR}")

if __name__ == "__main__":
    main()
