"""
import_archive2_samples.py
--------------------------
Imports ~150 annotated frames from archive2 (potholes/cracks/manholes)
directly from the zip without full extraction.

Selects:
  50 pothole frames  (class 0)
  50 crack frames    (class 1)
  50 manhole frames  (class 2)

GPS: spread across Indian cities.
Re-run safe: checks user_id='archive2_dataset'.
"""

import io, json, os, random, sqlite3, zipfile
from PIL import Image

ZIP_PATH  = os.path.join(os.path.expanduser("~"), "Downloads", "archive (2).zip")
DB_PATH   = os.path.join(os.path.dirname(__file__), "roadwatch.db")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
SOURCE_TAG = "archive2_dataset"

N_PER_CLASS = 50

YOLO_TO_RW = {0: "pothole", 1: "crack", 2: "manhole"}
SEV_WEIGHTS = {
    "pothole": ["high", "high", "medium", "medium", "low"],
    "crack":   ["medium", "medium", "low",  "low",   "high"],
    "manhole": ["high",  "medium","medium", "low",   "high"],
}
SEV_CONF = {"high": 0.91, "medium": 0.76, "low": 0.62}

CITY_GPS = [
    (13.0827, 80.2707, "Chennai"),
    (11.0168, 76.9558, "Coimbatore"),
    (9.9252,  78.1198, "Madurai"),
    (12.9716, 77.5946, "Bengaluru"),
    (17.3850, 78.4867, "Hyderabad"),
    (19.0760, 72.8777, "Mumbai"),
    (28.6139, 77.2090, "Delhi"),
    (22.5726, 88.3639, "Kolkata"),
    (23.0225, 72.5714, "Ahmedabad"),
    (18.5204, 73.8567, "Pune"),
]

random.seed(13)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def already_imported(cur):
    cur.execute("SELECT COUNT(*) as c FROM reports WHERE user_id=?", (SOURCE_TAG,))
    return cur.fetchone()["c"] > 0

def crop_bbox(img, cx, cy, bw, bh):
    W, H = img.size
    pad = 20
    x1 = max(0, int((cx - bw/2)*W) - pad)
    y1 = max(0, int((cy - bh/2)*H) - pad)
    x2 = min(W, int((cx + bw/2)*W) + pad)
    y2 = min(H, int((cy + bh/2)*H) + pad)
    if x2-x1 < 20 or y2-y1 < 20:
        return None
    return img.crop((x1, y1, x2, y2))

def main():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    conn = get_db()
    cur  = conn.cursor()

    if already_imported(cur):
        print(f"Already imported ({SOURCE_TAG}). Skipping.")
        conn.close()
        return

    with zipfile.ZipFile(ZIP_PATH) as z:
        names = z.namelist()
        img_files = [n for n in names if n.startswith("data/images/") and n.endswith(".jpg")]
        yolo_files = {n.split("/")[-1].replace(".txt",""):n
                      for n in names if n.startswith("data/labels-YOLO/") and n.endswith(".txt")}

        # Group image filenames by which classes they contain
        class_imgs = {0:[], 1:[], 2:[]}
        for fname in img_files:
            stem = fname.split("/")[-1].replace(".jpg","")
            lpath = yolo_files.get(stem)
            if not lpath:
                continue
            with z.open(lpath) as lf:
                ids = {int(line.split()[0]) for line in lf.read().decode().splitlines() if line.strip()}
            for cid in [0,1,2]:
                if cid in ids:
                    class_imgs[cid].append(fname)

        for cid, files in class_imgs.items():
            random.shuffle(files)

        total = 0
        gps_i = 0

        for class_id in [0, 1, 2]:
            hazard = YOLO_TO_RW[class_id]
            files  = class_imgs[class_id]
            imported = 0

            for fname in files:
                if imported >= N_PER_CLASS:
                    break
                stem  = fname.split("/")[-1].replace(".jpg","")
                lpath = yolo_files.get(stem)
                if not lpath:
                    continue

                # Find largest bbox of this class
                with z.open(lpath) as lf:
                    rows = [l.split() for l in lf.read().decode().splitlines() if l.strip()]
                bboxes = [(float(r[1]),float(r[2]),float(r[3]),float(r[4]))
                          for r in rows if int(r[0])==class_id]
                if not bboxes:
                    continue
                cx,cy,bw,bh = max(bboxes, key=lambda b: b[2]*b[3])

                # Load image and crop
                with z.open(fname) as f:
                    img = Image.open(io.BytesIO(f.read())).convert("RGB")
                cropped = crop_bbox(img, cx, cy, bw, bh)
                if cropped is None:
                    continue

                out_name = f"a2_{class_id}_{stem[:40]}.jpg"
                out_path = os.path.join(UPLOAD_DIR, out_name)
                cropped.save(out_path, "JPEG", quality=88)

                lat0, lon0, city = CITY_GPS[gps_i % len(CITY_GPS)]
                lat = lat0 + random.uniform(-0.01, 0.01)
                lon = lon0 + random.uniform(-0.01, 0.01)
                gps_i += 1

                sev_list = SEV_WEIGHTS[hazard]
                severity = sev_list[imported % len(sev_list)]
                conf     = SEV_CONF[severity]
                priority = "high" if severity=="high" else "moderate" if severity=="medium" else "low"

                cur.execute("""
                    INSERT INTO reports
                        (hazard_type, severity, latitude, longitude, address, description,
                         image_path, confidence, status, district, city,
                         user_id, priority, civic_points)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    hazard, severity, lat, lon,
                    f"{city}, India",
                    f"Dashcam-detected {hazard}. Polygon-annotated (archive2, Feb-Mar 2025).",
                    out_path, conf, "pending", city, city,
                    SOURCE_TAG, priority, 0,
                ))
                imported += 1
                total += 1

            print(f"  class {class_id} ({hazard}): {imported} reports")

    conn.commit()
    conn.close()
    print(f"\nDone. Total archive2 reports: {total}")

if __name__ == "__main__":
    main()
