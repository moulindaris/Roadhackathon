"""
import_classification_samples.py
---------------------------------
Imports road surface classification images from archive4 into RoadWatch DB.

Class mapping:
  Cracks          -> crack
  Patch           -> crack  (repaired area = prior crack)
  Potholes        -> pothole
  Surface_Defects -> pothole (general surface degradation)

Imports 25 images per class = 100 total reports with real images.

Run once: python import_classification_samples.py
Re-run safe: checks user_id='cls_dataset' to skip.
"""

import os, sqlite3, shutil, random

DATASET_BASE = os.path.join(os.path.expanduser("~"), "Downloads", "archive4_extracted")
DB_PATH      = os.path.join(os.path.dirname(__file__), "roadwatch.db")
UPLOAD_DIR   = os.path.join(os.path.dirname(__file__), "uploads")
SOURCE_TAG   = "cls_dataset"
N_PER_CLASS  = 25

# (folder_name, inner_folder, hazard_type, severity_weights)
CLASS_MAP = [
    ("Cracks",          "Cracks",          "crack",   ["medium","medium","low","low","high"]),
    ("Patch",           "Patch",           "crack",   ["low","low","medium"]),
    ("Potholes",        "Potholes",        "pothole", ["high","high","medium","medium","low"]),
    ("Surface_Defects", "Surface Defects", "pothole", ["medium","medium","low","high"]),
]

CITY_GPS = [
    (13.0827, 80.2707, "Chennai"),
    (11.0168, 76.9558, "Coimbatore"),
    (9.9252,  78.1198, "Madurai"),
    (11.6643, 78.1460, "Salem"),
    (10.7905, 78.7047, "Tiruchirappalli"),
    (12.9716, 77.5946, "Bengaluru"),
    (17.3850, 78.4867, "Hyderabad"),
    (19.0760, 72.8777, "Mumbai"),
]

SEV_CONF = {"high": 0.89, "medium": 0.74, "low": 0.61}

random.seed(7)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def already_imported(cur):
    cur.execute("SELECT COUNT(*) as c FROM reports WHERE user_id=?", (SOURCE_TAG,))
    return cur.fetchone()["c"] > 0

def main():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    conn = get_db()
    cur  = conn.cursor()

    if already_imported(cur):
        print(f"Already imported (user_id={SOURCE_TAG}). Skipping.")
        conn.close()
        return

    total = 0
    gps_i = 0

    for outer, inner, hazard_type, sev_weights in CLASS_MAP:
        src_dir = os.path.join(DATASET_BASE, outer, inner)
        if not os.path.exists(src_dir):
            print(f"  ! Missing: {src_dir}")
            continue

        files = sorted([f for f in os.listdir(src_dir) if f.lower().endswith(".jpg")])
        random.shuffle(files)
        sample = files[:N_PER_CLASS]

        imported = 0
        for fname in sample:
            src  = os.path.join(src_dir, fname)
            dst_name = f"cls_{outer}_{fname}"
            dst  = os.path.join(UPLOAD_DIR, dst_name)
            try:
                shutil.copy2(src, dst)
            except Exception as e:
                print(f"  copy error: {e}")
                continue

            lat0, lon0, city = CITY_GPS[gps_i % len(CITY_GPS)]
            lat = lat0 + random.uniform(-0.008, 0.008)
            lon = lon0 + random.uniform(-0.008, 0.008)
            gps_i += 1

            severity   = sev_weights[imported % len(sev_weights)]
            confidence = SEV_CONF[severity]
            priority   = "high" if severity == "high" else "moderate" if severity == "medium" else "low"
            address    = f"{city}, Tamil Nadu, India"
            desc       = f"Road surface classification: {outer.replace('_',' ')}. Auto-classified from high-resolution image dataset."

            cur.execute("""
                INSERT INTO reports
                    (hazard_type, severity, latitude, longitude, address, description,
                     image_path, confidence, status, district, city,
                     user_id, priority, civic_points)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                hazard_type, severity, lat, lon,
                address, desc, dst, confidence,
                "pending", city, city,
                SOURCE_TAG, priority, 0,
            ))
            imported += 1
            total    += 1

        print(f"  {outer} -> {hazard_type}: {imported} reports")

    conn.commit()
    conn.close()
    print(f"\nDone. Total classification reports imported: {total}")

if __name__ == "__main__":
    main()
