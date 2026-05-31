"""
import_archive1_samples.py
--------------------------
Imports samples from archive (1).zip — civic issues + road damage dataset.

Folder -> RoadWatch hazard mapping:
  Road Issues / Pothole Issues              -> pothole
  Road Issues / Broken Road Sign Issues     -> missing_signage
  Road Issues / Damaged Road issues         -> crack
  Road Issues / Mixed Issues                -> pothole (road damage)
  Road Issues / Illegal Parking Issues      -> skip
  Public Cleanliness .../Littering...       -> littering
  Public Cleanliness .../Vandalism Issues   -> vandalism

Imports up to N_PER_CLASS images per class.
Re-run safe: checks user_id='archive1_dataset'.
"""

import io, os, random, sqlite3, zipfile
from PIL import Image

ZIP_PATH    = os.path.join(os.path.expanduser("~"), "Downloads", "archive (1).zip")
DB_PATH     = os.path.join(os.path.dirname(__file__), "roadwatch.db")
UPLOAD_DIR  = os.path.join(os.path.dirname(__file__), "uploads")
SOURCE_TAG  = "archive1_dataset"
N_PER_CLASS = 60

FOLDER_TO_HAZARD = {
    "Pothole Issues":                          "pothole",
    "Broken Road Sign Issues":                 "missing_signage",
    "Damaged Road issues":                     "crack",
    "Mixed Issues":                            "pothole",
    "Littering Garbage on Public Places Issues": "littering",
    "Vandalism Issues":                        "vandalism",
    # Illegal Parking -> skip
}

SEV_WEIGHTS = {
    "pothole":         ["high", "high", "medium", "medium", "low"],
    "missing_signage": ["medium", "medium", "high", "low"],
    "crack":           ["medium", "low", "low", "medium", "high"],
    "littering":       ["low", "low", "medium", "medium"],
    "vandalism":       ["medium", "medium", "high", "low"],
}
SEV_CONF = {"high": 0.88, "medium": 0.76, "low": 0.62}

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

random.seed(99)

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
        print(f"Already imported ({SOURCE_TAG}). Skipping.")
        conn.close()
        return

    # Group images by folder (subfolder name is the category)
    folder_images = {}
    with zipfile.ZipFile(ZIP_PATH) as z:
        for entry in z.namelist():
            if not entry.lower().endswith(".jpg"):
                continue
            parts = entry.split("/")
            if len(parts) < 3:
                continue
            subfolder = parts[2]  # e.g. "Pothole Issues"
            if subfolder not in FOLDER_TO_HAZARD:
                continue
            folder_images.setdefault(subfolder, []).append(entry)

        for fld in folder_images:
            random.shuffle(folder_images[fld])

        total  = 0
        gps_i  = 0

        for subfolder, hazard in FOLDER_TO_HAZARD.items():
            imgs     = folder_images.get(subfolder, [])
            imported = 0
            print(f"  {subfolder[:40]:40s} -> {hazard} ({len(imgs)} available)")

            for img_path in imgs:
                if imported >= N_PER_CLASS:
                    break
                try:
                    with z.open(img_path) as f:
                        img = Image.open(io.BytesIO(f.read())).convert("RGB")
                    # Resize to reasonable size
                    img.thumbnail((640, 640), Image.LANCZOS)
                    stem     = img_path.split("/")[-1].replace(".jpg", "")[:50]
                    out_name = f"a1_{hazard[:4]}_{stem}.jpg"
                    out_path = os.path.join(UPLOAD_DIR, out_name)
                    img.save(out_path, "JPEG", quality=85)
                except Exception as e:
                    continue

                lat0, lon0, city = CITY_GPS[gps_i % len(CITY_GPS)]
                lat = lat0 + random.uniform(-0.015, 0.015)
                lon = lon0 + random.uniform(-0.015, 0.015)
                gps_i += 1

                sev_list   = SEV_WEIGHTS.get(hazard, ["medium"])
                severity   = sev_list[imported % len(sev_list)]
                confidence = SEV_CONF[severity]
                priority   = "high" if severity == "high" else "moderate" if severity == "medium" else "low"

                cur.execute("""
                    INSERT INTO reports
                        (hazard_type, severity, latitude, longitude, address, description,
                         image_path, confidence, status, district, city,
                         user_id, priority, civic_points)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    hazard, severity, lat, lon,
                    f"{city}, India",
                    f"Civic issue: {hazard.replace('_',' ')} detected via archive1 dataset. Folder: {subfolder}.",
                    out_path, confidence, "pending", city, city,
                    SOURCE_TAG, priority, 0,
                ))
                imported += 1
                total    += 1

            print(f"    Imported: {imported}")

    conn.commit()
    conn.close()
    print(f"\nDone. Total archive1 reports: {total}")

if __name__ == "__main__":
    main()
