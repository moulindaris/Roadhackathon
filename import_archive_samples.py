"""
import_archive_samples.py
--------------------------
Imports ~150 annotated frames from archive.zip (speed_breaker/pothole/crack)
directly from the zip without full extraction.

Class mapping:
  0 -> speed_breaker  (UnMarkedBump, SB_, Speed)
  1 -> pothole        (PotHoles, AN_unpaved)
  2 -> crack          (UnPavedRoad_, UngradedRoad)

Imports 50 per class = 150 total.
Re-run safe: checks user_id='archive_dataset'.
"""

import io, os, random, sqlite3, zipfile
from PIL import Image

ZIP_PATH   = os.path.join(os.path.expanduser("~"), "Downloads", "archive.zip")
DB_PATH    = os.path.join(os.path.dirname(__file__), "roadwatch.db")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
SOURCE_TAG = "archive_dataset"
N_PER_CLASS = 50

CLASS_MAP = {0: "speed_breaker", 1: "pothole", 2: "crack"}
SEV_WEIGHTS = {
    "speed_breaker": ["medium", "medium", "high", "low"],
    "pothole":       ["high", "high", "medium", "medium", "low"],
    "crack":         ["medium", "low", "low", "medium", "high"],
}
SEV_CONF = {"high": 0.90, "medium": 0.75, "low": 0.61}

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
    (26.8467, 80.9462, "Lucknow"),
    (21.1458, 79.0882, "Nagpur"),
]

random.seed(17)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def already_imported(cur):
    cur.execute("SELECT COUNT(*) as c FROM reports WHERE user_id=?", (SOURCE_TAG,))
    return cur.fetchone()["c"] > 0

def crop_bbox(img, cx, cy, bw, bh, pad=25):
    W, H = img.size
    x1 = max(0, int((cx - bw/2)*W) - pad)
    y1 = max(0, int((cy - bh/2)*H) - pad)
    x2 = min(W, int((cx + bw/2)*W) + pad)
    y2 = min(H, int((cy + bh/2)*H) + pad)
    if x2-x1 < 24 or y2-y1 < 24:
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
        names     = z.namelist()
        img_files = [n for n in names if n.endswith('.jpg')]
        lbl_map   = {n.split('/')[-1].replace('.txt',''): n
                     for n in names if n.endswith('.txt')}

        # Group images by which classes they contain
        class_imgs = {0: [], 1: [], 2: []}
        for n in img_files:
            stem  = n.split('/')[-1].replace('.jpg','')
            lpath = lbl_map.get(stem)
            if not lpath:
                continue
            with z.open(lpath) as f:
                ids = {int(l.split()[0]) for l in f.read().decode().splitlines() if l.strip()}
            for cid in [0, 1, 2]:
                if cid in ids:
                    class_imgs[cid].append(n)

        for cid in class_imgs:
            random.shuffle(class_imgs[cid])

        total = 0
        gps_i = 0

        for class_id in [0, 1, 2]:
            hazard   = CLASS_MAP[class_id]
            imported = 0

            for fname in class_imgs[class_id]:
                if imported >= N_PER_CLASS:
                    break
                stem  = fname.split('/')[-1].replace('.jpg','')
                lpath = lbl_map.get(stem)
                if not lpath:
                    continue

                with z.open(lpath) as f:
                    rows = [l.split() for l in f.read().decode().splitlines() if l.strip()]
                bboxes = [(float(r[1]),float(r[2]),float(r[3]),float(r[4]))
                          for r in rows if int(r[0]) == class_id]
                if not bboxes:
                    continue
                cx, cy, bw, bh = max(bboxes, key=lambda b: b[2]*b[3])

                with z.open(fname) as f:
                    img = Image.open(io.BytesIO(f.read())).convert("RGB")
                cropped = crop_bbox(img, cx, cy, bw, bh)
                if cropped is None:
                    continue

                out_name = f"arx_{class_id}_{stem[:45]}.jpg"
                out_path = os.path.join(UPLOAD_DIR, out_name)
                cropped.save(out_path, "JPEG", quality=88)

                lat0, lon0, city = CITY_GPS[gps_i % len(CITY_GPS)]
                lat = lat0 + random.uniform(-0.012, 0.012)
                lon = lon0 + random.uniform(-0.012, 0.012)
                gps_i += 1

                sev_list   = SEV_WEIGHTS[hazard]
                severity   = sev_list[imported % len(sev_list)]
                confidence = SEV_CONF[severity]
                priority   = "high" if severity=="high" else "moderate" if severity=="medium" else "low"

                cur.execute("""
                    INSERT INTO reports
                        (hazard_type, severity, latitude, longitude, address, description,
                         image_path, confidence, status, district, city,
                         user_id, priority, civic_points)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    hazard, severity, lat, lon,
                    f"{city}, India",
                    f"YOLO-detected {hazard} from dashcam (Dataset3Class). Source class {class_id}.",
                    out_path, confidence, "pending", city, city,
                    SOURCE_TAG, priority, 0,
                ))
                imported += 1
                total    += 1

            print(f"  class {class_id} ({hazard}): {imported} reports")

    conn.commit()
    conn.close()
    print(f"\nDone. Total archive reports: {total}")

if __name__ == "__main__":
    main()
