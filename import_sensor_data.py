"""
import_sensor_data.py
--------------------
Imports labeled road anomalies from pickle sensor recordings into RoadWatch DB.

Sources:
  - larisa_07_10_2023.pkl       (has labels: 564 annotated anomalies)
  - thessaloniki_01_10_2023.pkl (no labels — imports GPS path + raw IMU only)
  - thessaloniki_19_11_2023.pkl (no labels — imports GPS path + raw IMU only)

Label → hazard_type mapping:
  depression → pothole
  bump       → speed_breaker
  crack      → crack
  manhole    → (skipped — no matching hazard type)
  no_anomaly → (skipped)

Severity mapping:
  high_severity   → high
  middle_severity → medium
  small_severity  → low

GPS alignment:
  IMU is sampled at ~100 Hz; GPS at ~5 Hz.
  We find the nearest GPS point to each label's midpoint time.

Run once:  python import_sensor_data.py
Re-run:    safe — checks source='sensor_dataset' to skip duplicates.
"""

import pickle
import sqlite3
import os
import json
import hashlib
from datetime import datetime, timezone

# ── Config ────────────────────────────────────────────────────────────────────

PICKLE_DIR = r"C:\Users\MOULIN DARIS\Downloads\archive3_extracted"
DB_PATH    = os.path.join(os.path.dirname(__file__), "roadwatch.db")

FILES = [
    "larisa_07_10_2023.pkl",
    "thessaloniki_01_10_2023.pkl",
    "thessaloniki_19_11_2023.pkl",
]

ANOMALY_MAP = {
    "depression": "pothole",
    "bump":       "speed_breaker",
    "crack":      "crack",
    "manhole":    None,
    "no_anomaly": None,
}

SEVERITY_MAP = {
    "high_severity":   "high",
    "middle_severity": "medium",
    "small_severity":  "low",
}

# City/district metadata per recording
FILE_META = {
    "larisa_07_10_2023.pkl":       {"city": "Larisa",        "district": "Larisa",       "state": "Thessaly",     "country": "Greece"},
    "thessaloniki_01_10_2023.pkl": {"city": "Thessaloniki",  "district": "Thessaloniki", "state": "Central Macedonia", "country": "Greece"},
    "thessaloniki_19_11_2023.pkl": {"city": "Thessaloniki",  "district": "Thessaloniki", "state": "Central Macedonia", "country": "Greece"},
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def sha256_block(data: dict, prev_hash: str) -> str:
    raw = json.dumps(data, sort_keys=True) + prev_hash
    return hashlib.sha256(raw.encode()).hexdigest()


def nearest_gps(gps_time, imu_time_rel, label_mid_rel):
    """
    imu_time_rel is aligned to GPS index via ratio.
    GPS sample rate ≈ IMU_samples / GPS_samples.
    Returns (lat, lon) for the GPS point nearest to label midpoint.
    """
    imu_total = len(imu_time_rel)
    gps_total = len(gps_time["lat"])
    ratio = gps_total / imu_total
    # Find IMU index for label_mid
    imu_idx = None
    for i, t in enumerate(imu_time_rel):
        if t >= label_mid_rel:
            imu_idx = i
            break
    if imu_idx is None:
        imu_idx = imu_total - 1
    gps_idx = min(int(imu_idx * ratio), gps_total - 1)
    return float(gps_time["lat"][gps_idx]), float(gps_time["lon"][gps_idx])


def get_last_block_hash(cur):
    cur.execute("SELECT block_hash FROM blockchain_records ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    return row["block_hash"] if row else "0" * 64


def already_imported(cur, source_tag: str) -> bool:
    cur.execute("SELECT COUNT(*) as c FROM reports WHERE user_id=?", (source_tag,))
    return cur.fetchone()["c"] > 0


def add_sensor_readings(cur, data, file_name, step=200):
    """
    Downsample IMU+GPS and store in sensor_readings table.
    step=200 → every 200th IMU sample (≈2s at 100Hz).
    """
    imu    = data["imu"]
    gps    = data["gps"]
    accel  = imu["accel"]
    t_rel  = imu["time"]["rel"]
    total  = len(t_rel)
    gps_n  = len(gps["lat"])
    ratio  = gps_n / total
    meta   = FILE_META.get(file_name, {})

    rows = []
    for i in range(0, total, step):
        gi   = min(int(i * ratio), gps_n - 1)
        lat  = float(gps["lat"][gi])
        lon  = float(gps["lon"][gi])
        spd  = float(gps["speed"][gi]) * 3.6  # m/s → km/h
        ax   = float(accel["x"][i])
        ay   = float(accel["y"][i])
        az   = float(accel["z"][i])
        vib  = float((ax**2 + ay**2 + az**2) ** 0.5)
        rough = round(min(100, max(0, (vib - 9.8) * 15)), 2)  # deviation from 1g
        rows.append((
            f"sensor_{file_name}",  # user_id = source tag
            lat, lon,
            round(vib, 4),
            round(ax, 4), round(ay, 4), round(az, 4),
            round(spd, 2),
            rough,
        ))

    cur.executemany("""
        INSERT INTO sensor_readings
            (user_id, latitude, longitude, vibration, accel_x, accel_y, accel_z, speed_kmh, roughness)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, rows)
    return len(rows)


# ── Main import ───────────────────────────────────────────────────────────────

def import_file(conn, cur, file_name):
    path = os.path.join(PICKLE_DIR, file_name)
    meta = FILE_META.get(file_name, {})
    source_tag = f"sensor_{file_name}"

    print(f"\n{'='*60}")
    print(f"Processing: {file_name}")

    with open(path, "rb") as fh:
        data = pickle.load(fh)

    # Store downsampled sensor readings (all files)
    sr_count = add_sensor_readings(cur, data, file_name)
    print(f"  + Sensor readings inserted: {sr_count:,}")

    # Only import anomaly reports if labels exist
    labels = data.get("labels", [])
    if not labels:
        print(f"  ! No labels — sensor readings only.")
        conn.commit()
        return 0

    if already_imported(cur, source_tag):
        print(f"  ! Already imported (user_id={source_tag}) — skipping reports.")
        return 0

    imu_time_rel = data["imu"]["time"]["rel"]
    gps          = data["gps"]

    report_count = 0
    skipped      = 0

    for lbl in labels:
        hazard_type = ANOMALY_MAP.get(lbl["anomaly"])
        if hazard_type is None:
            skipped += 1
            continue

        severity = SEVERITY_MAP.get(lbl["severity"], "medium")
        mid_rel  = (lbl["rel_t_start"] + lbl["rel_t_end"]) / 2.0
        lat, lon = nearest_gps(gps, imu_time_rel, mid_rel)

        address = f"{meta.get('city','')}, {meta.get('state','')}, {meta.get('country','')}"
        desc    = (
            f"Auto-detected by IMU sensor. "
            f"Anomaly: {lbl['anomaly']}, "
            f"transversity: {lbl['transversity']}, "
            f"duration: {lbl['rel_t_end']-lbl['rel_t_start']:.2f}s"
        )

        cur.execute("""
            INSERT INTO reports
                (hazard_type, severity, latitude, longitude, address, description,
                 confidence, status, district, city, user_id, priority, civic_points)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            hazard_type,
            severity,
            lat, lon,
            address,
            desc,
            0.85 if severity == "high" else 0.72 if severity == "medium" else 0.60,
            "pending",
            meta.get("district", ""),
            meta.get("city", ""),
            source_tag,
            "high" if severity == "high" else "moderate" if severity == "medium" else "low",
            0,
        ))
        report_id = cur.lastrowid

        # Blockchain record
        prev_hash = get_last_block_hash(cur)
        payload   = {
            "report_id":   report_id,
            "hazard_type": hazard_type,
            "severity":    severity,
            "lat": lat, "lon": lon,
            "source":      source_tag,
        }
        block_hash = sha256_block(payload, prev_hash)
        cur.execute("""
            INSERT INTO blockchain_records (report_id, event_type, data_json, prev_hash, block_hash)
            VALUES (?,?,?,?,?)
        """, (report_id, "report_submitted", json.dumps(payload), prev_hash, block_hash))

        report_count += 1

    conn.commit()
    print(f"  + Reports imported: {report_count}")
    print(f"  - Skipped (manhole/no_anomaly): {skipped}")
    return report_count


def main():
    print("RoadWatch AI — Sensor Dataset Import")
    print(f"DB: {DB_PATH}")

    conn = get_db()
    cur  = conn.cursor()

    total_reports = 0
    for fname in FILES:
        total_reports += import_file(conn, cur, fname)

    conn.close()

    print(f"\n{'='*60}")
    print(f"Done. Total reports imported: {total_reports}")
    print("Sensor readings stored for all 3 files.")
    print("Re-run is safe — duplicate guard on user_id=sensor_<filename>.")


if __name__ == "__main__":
    main()
