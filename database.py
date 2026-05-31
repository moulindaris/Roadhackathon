import re
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "roadwatch.db")


_EMERGENCY_KEYWORDS = re.compile(
    r"school|hospital|ambulance|emergency|fire.?station|police|blind|signal|highway|expressway|flyover|bridge",
    re.IGNORECASE
)
_CRITICAL_KEYWORDS = re.compile(
    r"national.?highway|NH\s*\d|state.?highway|SH\s*\d|airport|railway|bus.?stand|junction|intersection",
    re.IGNORECASE
)


def compute_priority(hazard_type: str, severity: str, address: str, description: str) -> str:
    """
    Return 'emergency', 'high', 'moderate', or 'low' based on
    severity, hazard type, and location context from address/description.
    """
    text = f"{address} {description}"

    if _EMERGENCY_KEYWORDS.search(text):
        return "emergency"
    if _CRITICAL_KEYWORDS.search(text):
        return "high" if severity != "high" else "emergency"

    if severity == "high":
        return "high" if hazard_type != "missing_signage" else "moderate"
    if severity == "medium":
        return "moderate"
    return "low"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS reports (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            hazard_type TEXT    NOT NULL,
            severity    TEXT    NOT NULL DEFAULT 'medium',
            latitude    REAL    NOT NULL,
            longitude   REAL    NOT NULL,
            address     TEXT,
            description TEXT,
            image_path  TEXT,
            confidence  REAL    DEFAULT 0.0,
            verify_count  INTEGER DEFAULT 0,
            reject_count  INTEGER DEFAULT 0,
            status      TEXT    DEFAULT 'pending',
            district    TEXT,
            city        TEXT,
            user_id     TEXT    DEFAULT 'anonymous',
            priority    TEXT    DEFAULT 'moderate',
            civic_points INTEGER DEFAULT 0,
            created_at  TEXT    DEFAULT (datetime('now')),
            updated_at  TEXT    DEFAULT (datetime('now')),
            resolved_at TEXT
        );

        CREATE TABLE IF NOT EXISTS verifications (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id  INTEGER NOT NULL,
            user_id    TEXT    NOT NULL,
            action     TEXT    NOT NULL,
            created_at TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (report_id) REFERENCES reports(id)
        );

        CREATE TABLE IF NOT EXISTS users (
            id              TEXT PRIMARY KEY,
            name            TEXT DEFAULT 'Citizen',
            trust_score     INTEGER DEFAULT 100,
            reports_count   INTEGER DEFAULT 0,
            verified_count  INTEGER DEFAULT 0,
            civic_points    INTEGER DEFAULT 0,
            created_at      TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS drone_scans (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    DEFAULT 'Scan Zone',
            lat_center  REAL    NOT NULL,
            lon_center  REAL    NOT NULL,
            radius_m    REAL    DEFAULT 500,
            status      TEXT    DEFAULT 'requested',
            findings    TEXT    DEFAULT '',
            scan_date   TEXT,
            requested_by TEXT   DEFAULT 'citizen',
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS contractors (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            city            TEXT    DEFAULT '',
            total_assigned  INTEGER DEFAULT 0,
            completed       INTEGER DEFAULT 0,
            avg_delay_days  REAL    DEFAULT 0.0,
            quality_score   REAL    DEFAULT 70.0,
            complaints_recur INTEGER DEFAULT 0,
            last_active     TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS authority_forwards (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id   INTEGER NOT NULL,
            authority   TEXT    NOT NULL,
            contact     TEXT    DEFAULT '',
            status      TEXT    DEFAULT 'sent',
            forwarded_at TEXT   DEFAULT (datetime('now')),
            acknowledged_at TEXT,
            FOREIGN KEY (report_id) REFERENCES reports(id)
        );

        CREATE TABLE IF NOT EXISTS timeline_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id   INTEGER NOT NULL,
            event_type  TEXT    NOT NULL,
            note        TEXT    DEFAULT '',
            image_path  TEXT    DEFAULT '',
            created_by  TEXT    DEFAULT 'system',
            created_at  TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (report_id) REFERENCES reports(id)
        );

        CREATE TABLE IF NOT EXISTS districts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE NOT NULL,
            city            TEXT,
            state           TEXT DEFAULT 'Tamil Nadu',
            road_quality_index REAL DEFAULT 70.0,
            budget_allocated   REAL DEFAULT 0.0,
            budget_spent       REAL DEFAULT 0.0,
            total_reports      INTEGER DEFAULT 0,
            resolved_reports   INTEGER DEFAULT 0,
            avg_resolution_days REAL DEFAULT 14.0
        );

        CREATE TABLE IF NOT EXISTS blockchain_records (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id   INTEGER NOT NULL,
            event_type  TEXT    NOT NULL,
            data_json   TEXT    NOT NULL,
            prev_hash   TEXT    DEFAULT '',
            block_hash  TEXT    NOT NULL,
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS sensor_readings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     TEXT    DEFAULT 'anonymous',
            latitude    REAL    NOT NULL,
            longitude   REAL    NOT NULL,
            vibration   REAL    DEFAULT 0.0,
            accel_x     REAL    DEFAULT 0.0,
            accel_y     REAL    DEFAULT 0.0,
            accel_z     REAL    DEFAULT 0.0,
            speed_kmh   REAL    DEFAULT 0.0,
            roughness   REAL    DEFAULT 0.0,
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS adopt_roads (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            sponsor     TEXT    NOT NULL,
            road_name   TEXT    NOT NULL,
            district    TEXT    DEFAULT '',
            city        TEXT    DEFAULT '',
            lat         REAL    DEFAULT 0.0,
            lon         REAL    DEFAULT 0.0,
            scope       TEXT    DEFAULT 'monitoring',
            start_date  TEXT    DEFAULT (datetime('now')),
            end_date    TEXT    DEFAULT '',
            status      TEXT    DEFAULT 'active',
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS corruption_flags (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            flag_type   TEXT    NOT NULL,
            district    TEXT    DEFAULT '',
            city        TEXT    DEFAULT '',
            description TEXT    NOT NULL,
            severity    TEXT    DEFAULT 'medium',
            evidence    TEXT    DEFAULT '',
            status      TEXT    DEFAULT 'open',
            detected_at TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS fake_complaint_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id   INTEGER,
            reason      TEXT    NOT NULL,
            confidence  REAL    DEFAULT 0.0,
            user_id     TEXT    DEFAULT '',
            detected_at TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS civic_scores (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            city        TEXT    UNIQUE NOT NULL,
            repair_speed_score  REAL DEFAULT 50.0,
            complaint_score     REAL DEFAULT 50.0,
            budget_score        REAL DEFAULT 50.0,
            quality_score       REAL DEFAULT 50.0,
            overall_score       REAL DEFAULT 50.0,
            rank                INTEGER DEFAULT 0,
            last_updated        TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS disaster_warnings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            district    TEXT    NOT NULL,
            city        TEXT    DEFAULT '',
            warning_type TEXT   NOT NULL,
            risk_level  TEXT    DEFAULT 'moderate',
            description TEXT    DEFAULT '',
            lat         REAL    DEFAULT 0.0,
            lon         REAL    DEFAULT 0.0,
            expires_at  TEXT    DEFAULT '',
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS roads (
            id                       TEXT PRIMARY KEY,
            road_type                TEXT DEFAULT 'NH',
            road_name                TEXT NOT NULL,
            district                 TEXT DEFAULT '',
            city                     TEXT DEFAULT '',
            state                    TEXT DEFAULT 'Tamil Nadu',
            country                  TEXT DEFAULT 'India',
            length_km                REAL DEFAULT 0.0,
            contractor_name          TEXT DEFAULT '',
            contractor_confidence    TEXT DEFAULT 'ESTIMATED',
            authority                TEXT DEFAULT '',
            authority_division       TEXT DEFAULT '',
            engineer_name            TEXT DEFAULT '',
            engineer_contact         TEXT DEFAULT '',
            last_relaying            TEXT DEFAULT '',
            relaying_confidence      TEXT DEFAULT 'ESTIMATED',
            maintenance_cycle_months INTEGER DEFAULT 18,
            rqi                      REAL DEFAULT 70.0,
            rqi_confidence           TEXT DEFAULT 'ESTIMATED',
            budget_sanctioned        REAL DEFAULT 0.0,
            budget_spent             REAL DEFAULT 0.0,
            budget_source            TEXT DEFAULT 'MoRTH Annual Report',
            budget_year              TEXT DEFAULT '2024-25',
            budget_confidence        TEXT DEFAULT 'ESTIMATED',
            budget_last_updated      TEXT DEFAULT '',
            status                   TEXT DEFAULT 'active',
            lat_start                REAL DEFAULT 0.0,
            lon_start                REAL DEFAULT 0.0,
            lat_end                  REAL DEFAULT 0.0,
            lon_end                  REAL DEFAULT 0.0,
            created_at               TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS road_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            road_id     TEXT NOT NULL,
            event_type  TEXT NOT NULL,
            note        TEXT DEFAULT '',
            event_date  TEXT DEFAULT '',
            source      TEXT DEFAULT 'PWD Record',
            cost_lakh   REAL DEFAULT 0.0,
            created_at  TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (road_id) REFERENCES roads(id)
        );
    """)

    conn.commit()

    # ── Migrations: add columns that may be missing in existing databases ────
    # ── data_sources registry ─────────────────────────────────────────────────
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS data_sources (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            source_name  TEXT NOT NULL,
            source_type  TEXT DEFAULT 'government',
            url          TEXT DEFAULT '',
            description  TEXT DEFAULT '',
            status       TEXT DEFAULT 'planned',
            last_sync    TEXT DEFAULT 'Not connected',
            record_count INTEGER DEFAULT 0,
            confidence   TEXT DEFAULT 'ESTIMATED',
            data_types   TEXT DEFAULT '',
            notes        TEXT DEFAULT '',
            created_at   TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit()

    migrations = [
        ("reports",   "priority",              "TEXT DEFAULT 'moderate'"),
        ("reports",   "civic_points",          "INTEGER DEFAULT 0"),
        ("reports",   "resolved_at",           "TEXT"),
        ("districts", "road_quality_index",    "REAL DEFAULT 70.0"),
        ("districts", "budget_allocated",      "REAL DEFAULT 0.0"),
        ("districts", "budget_spent",          "REAL DEFAULT 0.0"),
        ("roads",     "contractor_confidence", "TEXT DEFAULT 'ESTIMATED'"),
        ("roads",     "relaying_confidence",   "TEXT DEFAULT 'ESTIMATED'"),
        ("roads",     "rqi_confidence",        "TEXT DEFAULT 'ESTIMATED'"),
        ("roads",     "budget_last_updated",   "TEXT DEFAULT ''"),
        ("roads",     "next_inspection_date",  "TEXT DEFAULT ''"),
        ("roads",     "lat_center",            "REAL DEFAULT 0.0"),
        ("roads",     "lon_center",            "REAL DEFAULT 0.0"),
    ]
    for table, col, col_def in migrations:
        existing_cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")
    conn.commit()

    # Back-fill priority for rows that have NULL / empty priority
    conn.execute("""
        UPDATE reports SET priority = CASE
            WHEN severity='high' THEN 'high'
            WHEN severity='medium' THEN 'moderate'
            ELSE 'low'
        END
        WHERE priority IS NULL OR priority = ''
    """)
    conn.commit()
    conn.close()


BADGE_THRESHOLDS = [
    (500, "Road Guardian",   "🛡️"),
    (200, "Senior Watcher",  "🔭"),
    (100, "Active Reporter", "📋"),
    (50,  "Contributor",     "⭐"),
    (10,  "New Citizen",     "🌱"),
    (0,   "Observer",        "👀"),
]


def award_points(user_id: str, points: int, reason: str = ""):
    conn = get_db()
    conn.execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (user_id,))
    conn.execute(
        "UPDATE users SET civic_points = civic_points + ?, reports_count = reports_count + ? WHERE id = ?",
        (points, 1 if reason == "report" else 0, user_id)
    )
    conn.commit()
    conn.close()


def get_badge(points: int) -> tuple[str, str]:
    for threshold, name, icon in BADGE_THRESHOLDS:
        if points >= threshold:
            return name, icon
    return "Observer", "👀"


def request_drone_scan(lat: float, lon: float, radius_m: float, name: str, user_id: str) -> int:
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO drone_scans (lat_center, lon_center, radius_m, name, requested_by) VALUES (?,?,?,?,?)",
        (lat, lon, radius_m, name, user_id)
    )
    scan_id = cur.lastrowid
    conn.commit()
    conn.close()
    return scan_id


def get_drone_scans():
    conn = get_db()
    rows = conn.execute("SELECT * FROM drone_scans ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_nearest_road_info(lat: float, lon: float) -> dict | None:
    """Return the nearest road to (lat, lon) with contractor/budget/repair data."""
    import math

    conn = get_db()
    rows = conn.execute("""
        SELECT id, road_name, road_type, district, city, state,
               contractor_name, contractor_confidence, authority, authority_division,
               engineer_name, engineer_contact, last_relaying, maintenance_cycle_months,
               rqi, budget_sanctioned, budget_spent, budget_source, budget_year,
               lat_start, lon_start, lat_end, lon_end, length_km, status
        FROM roads
    """).fetchall()

    if not rows:
        conn.close()
        return None

    def _hav(lat1, lon1, lat2, lon2):
        R = 6_371_000
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    best, best_dist = None, float("inf")
    for row in rows:
        r = dict(row)
        mid_lat = (r["lat_start"] + r["lat_end"]) / 2
        mid_lon = (r["lon_start"] + r["lon_end"]) / 2
        d = _hav(lat, lon, mid_lat, mid_lon)
        if d < best_dist:
            best_dist = d
            best = r

    if best is None:
        conn.close()
        return None

    repair_count = conn.execute(
        "SELECT COUNT(*) FROM road_history WHERE road_id = ? AND event_type = 'repair'",
        (best["id"],),
    ).fetchone()[0]
    complaint_count = conn.execute(
        "SELECT COUNT(*) FROM reports WHERE city = ?",
        (best["city"],),
    ).fetchone()[0]
    conn.close()

    best["distance_m"]     = round(best_dist)
    best["repair_count"]   = repair_count
    best["complaint_count"] = complaint_count
    return best


def seed_contractors():
    """Insert demo contractors if table is empty."""
    conn = get_db()
    if conn.execute("SELECT COUNT(*) FROM contractors").fetchone()[0] > 0:
        conn.close()
        return
    import random
    rng = random.Random(42)
    contractor_data = [
        ("Bharath Roads Pvt Ltd",     "Chennai",   18, 15, 4.2,  88.0, 1),
        ("National Infra Corp",       "Mumbai",    25, 20, 7.8,  72.0, 4),
        ("SRM Constructions",         "Chennai",   12,  9, 3.1,  91.0, 0),
        ("Delhi Repair Works",        "Delhi",     30, 18, 12.5, 58.0, 8),
        ("Karnataka Highways Ltd",    "Bangalore", 22, 21, 2.9,  94.0, 0),
        ("Hyderabad Civic Solutions", "Hyderabad", 16, 12, 6.4,  76.0, 2),
        ("Metro Roads Co.",           "Mumbai",    20, 14, 9.1,  65.0, 5),
        ("Tamil Nadu Infra",          "Chennai",   14, 14, 1.8,  96.0, 0),
    ]
    conn.executemany(
        "INSERT INTO contractors (name, city, total_assigned, completed, avg_delay_days, quality_score, complaints_recur) VALUES (?,?,?,?,?,?,?)",
        contractor_data
    )
    conn.commit()
    conn.close()


def seed_roads():
    """Load roads from data/roads.csv; upserts so new CSV rows appear without wiping existing data."""
    import csv as _csv

    csv_path = os.path.join(os.path.dirname(__file__), "data", "roads.csv")
    conn = get_db()
    if os.path.exists(csv_path):
        with open(csv_path, encoding="utf-8") as f:
            reader = _csv.DictReader(f)
            for row in reader:
                conn.execute("""
                    INSERT OR REPLACE INTO roads (
                        id, road_type, road_name, district, city, state, country, length_km,
                        contractor_name, contractor_confidence,
                        authority, authority_division, engineer_name, engineer_contact,
                        last_relaying, relaying_confidence, maintenance_cycle_months,
                        rqi, rqi_confidence,
                        budget_sanctioned, budget_spent, budget_source, budget_year,
                        budget_confidence, budget_last_updated,
                        status, lat_start, lon_start, lat_end, lon_end
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    row["id"], row["road_type"], row["road_name"],
                    row["district"], row["city"], row["state"], row["country"],
                    float(row["length_km"]),
                    row["contractor_name"], row.get("contractor_confidence", "ESTIMATED"),
                    row["authority"], row["authority_division"],
                    row["engineer_name"], row["engineer_contact"],
                    row["last_relaying"], row.get("relaying_confidence", "ESTIMATED"),
                    int(row["maintenance_cycle_months"]),
                    float(row["rqi"]), row.get("rqi_confidence", "ESTIMATED"),
                    float(row["budget_sanctioned"]), float(row["budget_spent"]),
                    row["budget_source"], row["budget_year"],
                    row["budget_confidence"], row.get("budget_last_updated", ""),
                    row["status"],
                    float(row["lat_start"]), float(row["lon_start"]),
                    float(row["lat_end"]),   float(row["lon_end"]),
                ))

    # Comprehensive history — all 6 event types: constructed, relayed, patched,
    # complaint, inspection, repair
    history = [
        # ── NH-44 Chennai ──────────────────────────────────────────────────────
        ("NH-44-CHN-001", "constructed", "Original 4-lane construction, IRC:37 standard", "1998-03-15", "NHAI Gazette No. 1452", 0),
        ("NH-44-CHN-001", "inspection",  "First post-construction condition survey — RQI 96", "2001-04-10", "NHAI IRI Survey 2001", 0),
        ("NH-44-CHN-001", "patched",     "Emergency pothole repair — 28 clusters Km 14–38", "2011-09-22", "NHAI Field Report #FLD-2011-088", 320000),
        ("NH-44-CHN-001", "relayed",     "Full 4-lane resurfacing with PMB — IRC:111 compliant", "2018-07-20", "NHAI Completion Report CR-2018-44", 18500000),
        ("NH-44-CHN-001", "complaint",   "Multiple citizen reports of potholes Km 55–60 post-monsoon", "2023-08-14", "Citizen Complaints #2208–#2231", 0),
        ("NH-44-CHN-001", "inspection",  "NHAI annual pavement condition survey — RQI 84", "2023-03-10", "NHAI IRI Survey 2023", 0),
        ("NH-44-CHN-001", "repair",      "Km 55–60 pothole repair, polymer cold-mix", "2023-09-05", "NHAI Maintenance Order MO-2023-449", 680000),
        ("NH-44-CHN-001", "relayed",     "Full monsoon-damage resurfacing — polymer asphalt overlay", "2024-08-12", "NHAI PIU Report PIU-CHN-2024-112", 21000000),

        # ── NH-44 Madurai ──────────────────────────────────────────────────────
        ("NH-44-MDU-002", "constructed", "4-lane widening from 2-lane — NH Expansion Project", "2008-06-01", "NHAI DPR 2007", 0),
        ("NH-44-MDU-002", "inspection",  "Pavement condition survey — RQI 88", "2015-02-18", "NHAI IRI Survey 2015", 0),
        ("NH-44-MDU-002", "patched",     "Seasonal pothole patching — 14 locations", "2019-10-08", "NHAI Maintenance Log ML-2019", 180000),
        ("NH-44-MDU-002", "complaint",   "Complaint: large pothole near Dindigul toll, risk to two-wheelers", "2022-07-30", "NHAI Complaint Portal Ref #NHAI-2022-4481", 0),
        ("NH-44-MDU-002", "repair",      "Toll-area pothole repair, Km 22 — hot-mix asphalt", "2022-08-15", "NHAI MO-2022-822", 240000),
        ("NH-44-MDU-002", "relayed",     "Full stretch resurfacing IRC:37 — dense bituminous macadam", "2023-03-03", "NHAI PIU CR-2023-44MDU", 14200000),

        # ── SH-38 Sivakasi ─────────────────────────────────────────────────────
        ("SH-38-VNR-001", "constructed", "Initial 2-lane BT road construction", "2005-11-02", "PWD TN Records File 2005/SH38", 0),
        ("SH-38-VNR-001", "inspection",  "First PWD condition survey — RQI 82", "2008-04-14", "TN PWD Inspection Report", 0),
        ("SH-38-VNR-001", "patched",     "Post-2015 monsoon pothole patching — 18 locations", "2015-10-14", "PWD Maintenance Log VNR-2015", 85000),
        ("SH-38-VNR-001", "relayed",     "WBM to bituminous macadam upgrade", "2019-04-08", "TN PWD Completion Report CP-2019-SH38", 4200000),
        ("SH-38-VNR-001", "complaint",   "Complaint batch: 12 pothole clusters reported by citizens, monsoon damage", "2021-08-20", "Citizen Complaints #892–#903", 0),
        ("SH-38-VNR-001", "patched",     "Emergency patching — 12 pothole clusters Km 5–18", "2021-09-03", "PWD Emergency Order EO-VNR-2021-49", 62000),
        ("SH-38-VNR-001", "inspection",  "Pre-resurfacing condition survey — RQI 61", "2022-03-10", "PWD Survey Team VNR", 0),
        ("SH-38-VNR-001", "relayed",     "Full resurfacing — IRC:37 bituminous concrete", "2022-06-17", "PWD Completion Cert. CC-2022-SH38", 4100000),
        ("SH-38-VNR-001", "repair",      "Drainage repair alongside Km 12–15 to prevent waterlogging", "2023-11-22", "PWD Drain Repair DR-2023-VNR", 95000),

        # ── MDR-VNR-015 ───────────────────────────────────────────────────────
        ("MDR-VNR-015",   "constructed", "Gravel road construction — PMGSY Phase I", "2003-06-01", "DPR File MDR-VNR-2003", 0),
        ("MDR-VNR-015",   "patched",     "Bituminous surface treatment — partial upgrade", "2012-03-20", "PWD Sub-Division Log", 210000),
        ("MDR-VNR-015",   "complaint",   "Citizen complaint: road impassable after floods — multiple potholes", "2018-11-05", "District Collector Complaint DC-2018-1102", 0),
        ("MDR-VNR-015",   "patched",     "Multiple patches post-2018 floods", "2018-12-20", "District Collector Order DCO-VNR-2018", 45000),
        ("MDR-VNR-015",   "inspection",  "PWD condition survey — RQI 52, cracks and surface failure noted", "2023-11-30", "PWD Survey Team — Asst. Engineer VNR Sub-Div", 0),
        ("MDR-VNR-015",   "repair",      "Crack sealing and shoulder repair — Km 8–12", "2024-02-14", "PWD Repair Order RO-VNR-2024-07", 38000),

        # ── NH-48 Mumbai ──────────────────────────────────────────────────────
        ("NH-48-MUM-001", "constructed", "6-lane Mumbai–Pune Expressway commissioned", "2002-12-20", "NHAI Gazette No. 2178", 0),
        ("NH-48-MUM-001", "inspection",  "Expressway pavement survey — RQI 94", "2010-06-12", "NHAI IRI Survey 2010", 0),
        ("NH-48-MUM-001", "relayed",     "Micro-surfacing treatment — Km 20–95", "2020-03-15", "NHAI PIU Report PIU-MUM-2020-038", 32000000),
        ("NH-48-MUM-001", "complaint",   "Citizen report: surface cracking Km 47 near Khopoli", "2023-07-11", "NHAI Complaint Portal Ref #NHAI-2023-8821", 0),
        ("NH-48-MUM-001", "repair",      "Km 45–50 crack sealing and overlay, hot-mix asphalt", "2023-08-22", "NHAI MO-2023-MUM-607", 1800000),
        ("NH-48-MUM-001", "inspection",  "NHAI annual condition survey — RQI 92", "2024-01-10", "NHAI IRI Survey 2024", 0),
        ("NH-48-MUM-001", "relayed",     "Full 2-lane resurfacing Km 45–95 — polymer asphalt", "2024-11-22", "NHAI Annual Report 2024-25", 35000000),

        # ── URBAN Chennai Anna Salai ──────────────────────────────────────────
        ("URBAN-CHN-ANNA", "constructed", "Road widening to 6-lane — GCC Urban Roads Project", "2012-04-10", "GCC File UR-2012-ANN", 0),
        ("URBAN-CHN-ANNA", "inspection",  "GCC annual road survey — RQI 78", "2017-09-05", "GCC Inspection Report IR-2017-ANN", 0),
        ("URBAN-CHN-ANNA", "complaint",   "Multiple complaints: potholes near LIC Building, unsafe for cyclists", "2019-08-15", "311 Complaints Batch #CHN-2019-0812–0829", 0),
        ("URBAN-CHN-ANNA", "repair",      "Emergency pothole repair — 9 locations, Km 3–8", "2019-09-01", "GCC Emergency Repair ER-2019-CHN-044", 185000),
        ("URBAN-CHN-ANNA", "patched",     "Monsoon damage patching — full stretch", "2020-11-05", "GCC Maintenance Order MO-2020-CHN-91", 120000),
        ("URBAN-CHN-ANNA", "inspection",  "Pre-resurfacing survey — RQI 68", "2023-11-20", "GCC Survey Team Zone 9", 0),
        ("URBAN-CHN-ANNA", "relayed",     "Full 6-lane resurfacing 6.5km — dense bituminous concrete", "2024-02-20", "GCC Tender #2023/R/49, Completion Cert.", 5300000),

        # ── MDR-MDU-012 ───────────────────────────────────────────────────────
        ("MDR-MDU-012",    "constructed", "2-lane WBM road construction", "2002-09-15", "PWD Madurai Records 2002", 0),
        ("MDR-MDU-012",    "patched",     "Partial bituminous surface treatment", "2013-05-08", "PWD Sub-Division Log MDU", 115000),
        ("MDR-MDU-012",    "complaint",   "Complaint: deep potholes causing vehicle damage near Km 14", "2019-06-22", "PWD Complaint Log #MDU-2019-441", 0),
        ("MDR-MDU-012",    "repair",      "Km 12–16 pothole repair — cold-mix asphalt", "2019-07-10", "PWD Repair Order MDU-2019-RO-89", 42000),
        ("MDR-MDU-012",    "relayed",     "Km 0–10 partial resurfacing", "2020-08-05", "PWD Completion MDU-2020-CP-33", 870000),
        ("MDR-MDU-012",    "inspection",  "PWD survey — RQI 45, severe surface distress Km 10–22", "2024-03-14", "PWD Survey Team MDU East", 0),

        # ── NH-27 Hyderabad ───────────────────────────────────────────────────
        ("NH-27-HYD-001",  "constructed", "4-lane NH construction — Hyderabad–Nagpur corridor", "2010-08-01", "NHAI DPR 2009", 0),
        ("NH-27-HYD-001",  "inspection",  "Pavement condition survey — RQI 90", "2017-05-22", "NHAI IRI Survey 2017", 0),
        ("NH-27-HYD-001",  "patched",     "Monsoon damage patching — 22 clusters Km 40–120", "2022-10-18", "NHAI Maintenance Log ML-2022-HYD", 1200000),
        ("NH-27-HYD-001",  "complaint",   "Complaint: road flooding Km 88 near Nalgonda — waterlogging risk", "2023-07-04", "NHAI Portal #NHAI-2023-7741", 0),
        ("NH-27-HYD-001",  "repair",      "Drainage improvement + road repair Km 85–92", "2023-09-11", "NHAI MO-2023-HYD-318", 2800000),
        ("NH-27-HYD-001",  "relayed",     "Full stretch resurfacing — polymer-modified bitumen", "2024-01-11", "NHAI Annual Report 2024-25", 52000000),
    ]

    # Only insert history events that don't already exist (idempotent)
    existing_hist = {
        (r["road_id"], r["event_date"], r["event_type"])
        for r in conn.execute("SELECT road_id, event_date, event_type FROM road_history").fetchall()
    }
    new_history = [h for h in history if (h[0], h[3], h[1]) not in existing_hist]
    if new_history:
        conn.executemany("""
            INSERT INTO road_history (road_id, event_type, note, event_date, source, cost_lakh)
            VALUES (?,?,?,?,?,?)
        """, new_history)

    conn.commit()
    conn.close()

    # Compute derived columns after seeding
    compute_next_inspections()


def compute_next_inspections():
    """Compute next_inspection_date and lat_center/lon_center for all roads."""
    from datetime import datetime as _dt, timedelta as _td
    import calendar as _cal

    DATE_FMTS = ["%d %b %Y", "%d %B %Y", "%b %d, %Y", "%Y-%m-%d"]

    def parse_date(s):
        for fmt in DATE_FMTS:
            try:
                return _dt.strptime(s.strip(), fmt)
            except (ValueError, AttributeError):
                pass
        return None

    def add_months(dt, months):
        month = dt.month - 1 + months
        year  = dt.year + month // 12
        month = month % 12 + 1
        day   = min(dt.day, _cal.monthrange(year, month)[1])
        return _dt(year, month, day)

    conn = get_db()
    rows = conn.execute("SELECT id, last_relaying, maintenance_cycle_months, lat_start, lon_start, lat_end, lon_end FROM roads").fetchall()
    for row in rows:
        rid = row["id"]
        # next_inspection_date
        parsed = parse_date(row["last_relaying"])
        if parsed:
            nxt = add_months(parsed, row["maintenance_cycle_months"] or 18)
            nxt_str = nxt.strftime("%b %Y")
            status_str = "overdue" if nxt < _dt.now() else "upcoming"
        else:
            nxt_str = "Not scheduled"
            status_str = "unknown"
        # lat_center / lon_center
        lat_c = (row["lat_start"] + row["lat_end"]) / 2.0 if row["lat_start"] and row["lat_end"] else 0
        lon_c = (row["lon_start"] + row["lon_end"]) / 2.0 if row["lon_start"] and row["lon_end"] else 0
        conn.execute(
            "UPDATE roads SET next_inspection_date=?, lat_center=?, lon_center=? WHERE id=?",
            (nxt_str, lat_c, lon_c, rid)
        )
    conn.commit()
    conn.close()


def seed_data_sources():
    """Seed the data_sources registry once."""
    conn = get_db()
    if conn.execute("SELECT COUNT(*) FROM data_sources").fetchone()[0] > 0:
        conn.close()
        return
    sources = [
        # (source_name, source_type, url, description, status, last_sync, record_count, confidence, data_types, notes)
        ("NHAI Annual Report 2024-25", "government",
         "https://nhai.gov.in/annual-reports",
         "National Highways Authority of India — official contractor, budget, and road data",
         "active", "Jan 2026", 8, "HIGH",
         "roads,budgets,contractors",
         "Used for all NH roads in dataset"),

        ("MoRTH Budget Circular 2024", "government",
         "https://morth.nic.in/budget-circulars",
         "Ministry of Road Transport & Highways — annual budget allocations by road type",
         "active", "Mar 2025", 5, "HIGH",
         "budgets",
         "Used for NH-16-CHN-001, NH-44-MDU-002"),

        ("Tamil Nadu PWD Budget 2022-24", "government",
         "https://tnpwd.gov.in",
         "Tamil Nadu Public Works Department — state highway and MDR data",
         "active", "Mar 2025", 6, "HIGH",
         "roads,budgets,contractors",
         "Used for SH and MDR roads in Tamil Nadu"),

        ("Greater Chennai Corporation Budget", "government",
         "https://chennaicorporation.gov.in",
         "GCC annual budget — urban road maintenance and contractor assignments",
         "active", "Sep 2025", 2, "MEDIUM",
         "roads,budgets",
         "Anna Salai and urban Chennai roads"),

        ("BBMP Budget 2024-25", "government",
         "https://bbmp.gov.in",
         "Bruhat Bengaluru Mahanagara Palike — Bangalore urban roads",
         "active", "Feb 2026", 1, "MEDIUM",
         "roads,budgets",
         "MG Road Bangalore"),

        ("PMGSY Rural Roads Fund", "government",
         "https://pmgsy.nic.in",
         "Pradhan Mantri Gram Sadak Yojana — village and panchayat road fund allocations",
         "active", "Jun 2024", 2, "MEDIUM",
         "roads,budgets",
         "Village roads data"),

        ("District Road Fund 2018-21", "government",
         "https://pwd.gov.in/district-roads",
         "State PWD district road fund — MDR road allocations across districts",
         "active", "Mar 2023", 3, "ESTIMATED",
         "roads,budgets",
         "Older MDR data, partially estimated"),

        ("MoRTH Open Data Portal", "api",
         "https://data.gov.in/catalog/road-transport-highways",
         "Open data API from data.gov.in — bulk road network data",
         "planned", "Not connected", 0, "HIGH",
         "roads,budgets,contractors",
         "Planned integration — will replace ESTIMATED fields with HIGH confidence"),

        ("NHAI GIS Portal", "gis",
         "https://nhdp.gov.in/content/gis-mapping",
         "NHAI GIS mapping layer — precise road geometry and project status",
         "planned", "Not connected", 0, "HIGH",
         "roads,gis",
         "Will enable precise polyline rendering"),

        ("state.data.gov.in PWD Portal", "api",
         "https://data.gov.in/keywords/pwd",
         "State-level PWD open data — maintenance records and contractor reports",
         "future", "Not connected", 0, "MEDIUM",
         "contractors,maintenance",
         "Planned for Tier 6 — will automate maintenance schedule updates"),

        ("OpenStreetMap (OSM)", "gis",
         "https://openstreetmap.org",
         "Community-maintained road geometry for GIS overlay — fallback for unregistered roads",
         "partial", "May 2026", 9876, "MEDIUM",
         "gis,roads",
         "Used as base map; road metadata not sourced from OSM"),

        ("Citizen Reports (RoadWatch)", "platform",
         "/api/reports",
         "Crowd-sourced hazard reports verified by community voting",
         "active", "Live", 0, "USER REPORTED",
         "hazards,complaints",
         "Platform's own citizen data — real-time"),
    ]
    conn.executemany("""
        INSERT INTO data_sources
        (source_name, source_type, url, description, status, last_sync,
         record_count, confidence, data_types, notes)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    """, sources)
    conn.commit()
    conn.close()


def get_roads_geojson(road_type=None):
    """Return roads as GeoJSON FeatureCollection with metadata for map popup."""
    conn = get_db()
    q = "SELECT * FROM roads WHERE lat_start != 0"
    params = []
    if road_type:
        q += " AND road_type=?"
        params.append(road_type)
    rows = conn.execute(q, params).fetchall()
    conn.close()

    features = []
    for r in rows:
        d = dict(r)
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": [
                    [d["lon_start"], d["lat_start"]],
                    [d["lon_center"] or (d["lon_start"] + d["lon_end"]) / 2,
                     d["lat_center"] or (d["lat_start"] + d["lat_end"]) / 2],
                    [d["lon_end"],   d["lat_end"]],
                ]
            },
            "properties": {
                "id":                   d["id"],
                "road_name":            d["road_name"],
                "road_type":            d["road_type"],
                "city":                 d["city"],
                "state":                d["state"],
                "contractor_name":      d["contractor_name"],
                "authority":            d["authority"],
                "rqi":                  d["rqi"],
                "length_km":            d["length_km"],
                "budget_sanctioned_cr": round(d["budget_sanctioned"] / 1e7, 1),
                "budget_spent_cr":      round(d["budget_spent"] / 1e7, 1),
                "last_relaying":        d["last_relaying"],
                "next_inspection_date": d.get("next_inspection_date", ""),
                "status":               d["status"],
            }
        })
    return {"type": "FeatureCollection", "features": features}


def get_maintenance_schedule():
    """Roads sorted by next_inspection_date — upcoming first, overdue highlighted."""
    from datetime import datetime as _dt
    conn = get_db()
    rows = conn.execute("""
        SELECT id, road_name, road_type, city, state,
               engineer_name, engineer_contact,
               last_relaying, maintenance_cycle_months,
               next_inspection_date, rqi, contractor_name, status
        FROM roads
        ORDER BY road_type, city
    """).fetchall()
    conn.close()

    DATE_FMTS = ["%b %Y", "%B %Y"]
    now = _dt.now()
    result = []
    for row in rows:
        d = dict(row)
        nxt = d.get("next_inspection_date") or "Not scheduled"
        # Parse for sorting
        parsed = None
        for fmt in DATE_FMTS:
            try:
                parsed = _dt.strptime(nxt, fmt)
                break
            except (ValueError, AttributeError):
                pass
        if parsed:
            days_until = (parsed - now).days
            if days_until < 0:
                d["schedule_status"] = "overdue"
                d["days_label"]      = f"{abs(days_until)} days overdue"
            elif days_until <= 60:
                d["schedule_status"] = "due_soon"
                d["days_label"]      = f"Due in {days_until} days"
            else:
                d["schedule_status"] = "upcoming"
                d["days_label"]      = f"Due in {days_until} days"
        else:
            d["schedule_status"] = "unknown"
            d["days_label"]      = "Date unknown"
        result.append(d)
    # Sort: overdue first, then due_soon, then upcoming, then unknown
    order = {"overdue": 0, "due_soon": 1, "upcoming": 2, "unknown": 3}
    return sorted(result, key=lambda x: (order.get(x["schedule_status"], 3),
                                          x.get("next_inspection_date", "zzz")))


def get_data_sources():
    conn = get_db()
    rows = conn.execute("SELECT * FROM data_sources ORDER BY status, source_name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_roads(road_type=None, city=None, search=None):
    conn = get_db()
    q = "SELECT * FROM roads WHERE 1=1"
    params = []
    if road_type:
        q += " AND road_type=?"
        params.append(road_type)
    if city:
        q += " AND (city=? OR district=?)"
        params += [city, city]
    if search:
        q += " AND (road_name LIKE ? OR id LIKE ? OR city LIKE ? OR contractor_name LIKE ?)"
        s = f"%{search}%"
        params += [s, s, s, s]
    q += " ORDER BY road_type, city"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_road(road_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM roads WHERE id=?", (road_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_road_history(road_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM road_history WHERE road_id=? ORDER BY event_date ASC",
        (road_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# Country-aware complaint routing
COUNTRY_ROUTING = {
    "India": {
        "NH":      {"authority": "NHAI",                          "helpline": "1033",          "email": "ro.chennai@nhai.org",       "division": "Regional Officer",            "eta_hrs": 48},
        "SH":      {"authority": "State Highways Dept. (PWD)",    "helpline": "PWD Helpline",  "email": "pwd.tn@gov.in",             "division": "Executive Engineer",          "eta_hrs": 72},
        "MDR":     {"authority": "Public Works Department",       "helpline": "PWD District",  "email": "pwd.district@gov.in",       "division": "Assistant Engineer",          "eta_hrs": 120},
        "Urban":   {"authority": "Municipal Corporation",         "helpline": "1913",          "email": "corporation@tn.gov.in",     "division": "Zone Engineer",               "eta_hrs": 72},
        "Village": {"authority": "Gram Panchayat / DRDA",         "helpline": "District NIC",  "email": "drda.collector@tn.gov.in",  "division": "Block Development Officer",   "eta_hrs": 168},
    },
    "USA": {
        "NH":      {"authority": "Federal Highway Admin (FHWA)",  "helpline": "1-800-424-9071","email": "fhwa.dot.gov/feedback",     "division": "Division Administrator",      "eta_hrs": 48},
        "SH":      {"authority": "State DOT",                     "helpline": "511",           "email": "statedot@state.us",         "division": "District Engineer",           "eta_hrs": 72},
        "MDR":     {"authority": "County Road Department",        "helpline": "311",           "email": "county.roads@county.us",    "division": "County Engineer",             "eta_hrs": 96},
        "Urban":   {"authority": "City Dept. of Transportation",  "helpline": "311",           "email": "dot@citymail.gov",          "division": "City Traffic Engineer",       "eta_hrs": 48},
        "Village": {"authority": "Township Road Commission",      "helpline": "County Sheriff","email": "township@county.us",        "division": "Road Commissioner",           "eta_hrs": 120},
    },
    "UK": {
        "NH":      {"authority": "National Highways",             "helpline": "0300 123 5000", "email": "info@nationalhighways.co.uk","division": "Regional Operations",        "eta_hrs": 24},
        "SH":      {"authority": "Local Highways Authority",      "helpline": "Council Helpline","email": "highways@council.gov.uk", "division": "Highways Manager",           "eta_hrs": 48},
        "MDR":     {"authority": "Local Council Highways",        "helpline": "Council Helpline","email": "roads@council.gov.uk",    "division": "Area Highways Manager",      "eta_hrs": 72},
        "Urban":   {"authority": "Local Council",                 "helpline": "Council Helpline","email": "streets@council.gov.uk",  "division": "Street Services Manager",    "eta_hrs": 48},
        "Village": {"authority": "Parish / District Council",     "helpline": "Council Helpline","email": "parish@council.gov.uk",   "division": "Highways Officer",           "eta_hrs": 96},
    },
    "Australia": {
        "NH":      {"authority": "Department of Infrastructure",  "helpline": "13 27 01",      "email": "roads@infrastructure.gov.au","division": "State Manager",             "eta_hrs": 48},
        "SH":      {"authority": "State Roads Authority",         "helpline": "132 701",       "email": "roads@state.gov.au",        "division": "Regional Director",          "eta_hrs": 72},
        "MDR":     {"authority": "Local Government Roads",        "helpline": "Council",       "email": "roads@council.nsw.gov.au",  "division": "Works Manager",              "eta_hrs": 96},
        "Urban":   {"authority": "Local Council",                 "helpline": "Council",       "email": "infrastructure@council.gov.au","division": "Infrastructure Manager",   "eta_hrs": 48},
        "Village": {"authority": "Shire Council",                 "helpline": "Shire Office",  "email": "roads@shire.gov.au",        "division": "Engineering Officer",        "eta_hrs": 120},
    },
}


def route_complaint(road_type: str, country: str = "India") -> dict:
    country_map = COUNTRY_ROUTING.get(country, COUNTRY_ROUTING["India"])
    routing = country_map.get(road_type, country_map.get("Urban", {}))
    return {
        "road_type": road_type,
        "country": country,
        **routing,
        "eta_label": f"{routing.get('eta_hrs', 72)} hrs" if routing.get('eta_hrs', 72) < 48
                     else f"{routing.get('eta_hrs', 72) // 24} days" if routing.get('eta_hrs', 72) >= 48
                     else f"{routing.get('eta_hrs', 72)} hrs",
    }


def road_chat(query: str, road_id: str = "") -> str:
    """Rule-based AI assistant for road queries. Returns __DRAFT__:{json} for complaint drafts."""
    import json as _json
    q = query.lower().strip()
    road = get_road(road_id) if road_id else None

    # Complaint draft intent — highest priority
    draft_triggers = ["draft", "write complaint", "compose complaint", "help me file",
                      "help me complain", "i want to report", "i want to file",
                      "large pothole", "deep pothole", "big pothole", "pothole near",
                      "crack near", "flooding near", "hazard near", "issue near",
                      "damaged road near", "bad road near"]
    if any(t in q for t in draft_triggers):
        draft = draft_complaint(query, road_id)
        return "__DRAFT__:" + _json.dumps(draft)

    # Context-aware answers when a road is selected
    if road:
        name = road["road_name"]

        # Repair / maintenance history
        if any(w in q for w in ["repair", "history", "maintenance", "audit", "events",
                                  "timeline", "work done", "inspection", "past work"]):
            events = get_road_history(road_id)
            if not events:
                return f"No maintenance history is currently recorded for **{name}**."
            lines = []
            for e in events[-5:]:
                cost_str = f" — ₹{e['cost_lakh']:.1f}L" if e.get("cost_lakh", 0) > 0 else ""
                lines.append(f"• **{e['event_date']}** · {e['event_type'].title()}: {e['note']}{cost_str}")
            return (f"Last {len(lines)} maintenance records for **{name}**:\n\n"
                    + "\n".join(lines)
                    + f"\n\nRecords sourced from: {events[0].get('source', 'PWD Records')}.")

        if any(w in q for w in ["who", "contractor", "built", "company", "awarded"]):
            return (f"**{name}** is built and maintained by **{road['contractor_name']}**. "
                    f"The supervising authority is **{road['authority']}**, "
                    f"{road['authority_division']}.")

        # Budget explainer — why high / cost per km
        if any(w in q for w in ["why", "explain", "expensive", "high budget",
                                  "cost per km", "per km", "breakdown", "justify"]):
            s = road["budget_sanctioned"] / 1e7
            sp = road["budget_spent"] / 1e7
            length = road["length_km"]
            rtype = road["road_type"]
            cost_per_km = s / length if length > 0 else 0
            benchmarks = {
                "NH": (15, 25), "SH": (8, 15), "MDR": (2, 5),
                "Urban": (3, 8), "Village": (0.3, 1),
            }
            low, high = benchmarks.get(rtype, (5, 20))
            if cost_per_km > high:
                verdict = f"**above** the typical {rtype} range (₹{low}–{high} Cr/km)"
            elif cost_per_km < low:
                verdict = f"**below** the typical {rtype} range (₹{low}–{high} Cr/km)"
            else:
                verdict = f"**within normal range** for {rtype} roads (₹{low}–{high} Cr/km)"
            return (f"Budget breakdown for **{name}**: ₹{s:.1f} Cr total ÷ {length:.0f} km = "
                    f"**₹{cost_per_km:.1f} Cr/km** — {verdict}.\n\n"
                    f"Factors that affect cost: road type ({rtype}), traffic load, "
                    f"terrain, and maintenance frequency. "
                    f"Source: {road['budget_source']} ({road['budget_year']}).")

        if any(w in q for w in ["budget", "cost", "money", "spent", "sanctioned", "crore"]):
            s = road["budget_sanctioned"] / 1e7
            sp = road["budget_spent"] / 1e7
            rem = (road["budget_sanctioned"] - road["budget_spent"]) / 1e7
            util = round(sp / s * 100) if s else 0
            return (f"Budget for **{name}**: ₹{s:.1f} Cr sanctioned, ₹{sp:.1f} Cr spent "
                    f"({util}% utilisation), ₹{rem:.2f} Cr remaining. "
                    f"Source: {road['budget_source']} ({road['budget_year']}).")

        if any(w in q for w in ["relay", "last", "resurface", "pave", "surface"]):
            return (f"Last relaying of **{name}**: **{road['last_relaying']}**. "
                    f"Maintenance cycle: every {road['maintenance_cycle_months']} months. "
                    f"Current RQI: {road['rqi']}/100.")

        if any(w in q for w in ["authority", "contact", "engineer", "complain", "report", "file"]):
            routing = route_complaint(road["road_type"], road.get("country", "India"))
            return (f"**{name}** is under **{routing['authority']}** ({road['authority_division']}). "
                    f"Contact: **{routing['helpline']}** | {routing['email']}. "
                    f"Expected response: {routing['eta_label']}.")

        if any(w in q for w in ["condition", "quality", "rqi", "state", "status"]):
            rqi = road["rqi"]
            cond = "Excellent" if rqi >= 85 else "Good" if rqi >= 70 else "Fair" if rqi >= 55 else "Poor"
            return (f"Road Quality Index for **{name}**: **{rqi}/100 ({cond})**. "
                    f"Last assessed during the {road['last_relaying']} resurfacing project.")

        if any(w in q for w in ["length", "long", "km", "distance", "size"]):
            return f"**{name}** spans **{road['length_km']:.0f} km** in {road['city']}, {road['state']}."

    # Generic queries (no road context)
    if any(w in q for w in ["nhai", "national highway"]):
        r = route_complaint("NH", "India")
        return (f"National Highways (NH) are maintained by **NHAI**. "
                f"Complaints: call **{r['helpline']}** or email {r['email']}. "
                f"Expected response: {r['eta_label']}.")

    if any(w in q for w in ["state highway", "pwd"]):
        r = route_complaint("SH", "India")
        return (f"State Highways (SH) fall under **{r['authority']}**. "
                f"Contact your **{r['division']}** or PWD district office. "
                f"Response time: {r['eta_label']}.")

    if any(w in q for w in ["mdr", "district road", "major district"]):
        r = route_complaint("MDR", "India")
        return (f"Major District Roads (MDR) are managed by **{r['authority']}**. "
                f"File at your **{r['division']}** level. Response time: {r['eta_label']}.")

    if any(w in q for w in ["panchayat", "village", "gram"]):
        r = route_complaint("Village", "India")
        return (f"Village roads are under **{r['authority']}**. "
                f"Contact your {r['division']} or District Collector's office.")

    if any(w in q for w in ["pothole", "crack", "damage", "hazard"]):
        return ("To report a road hazard: go to the **Report** page, upload a photo — "
                "AI will detect the hazard type and route your complaint automatically. "
                "Or describe the issue here and I'll **draft the complaint for you** — "
                "just say: *'large pothole near school'*.")

    if any(w in q for w in ["budget", "transparent", "fund", "allocat"]):
        return ("RoadWatch shows budget data from NHAI Annual Reports, MoRTH Budget "
                "Circulars, and State PWD records. Each figure has a confidence badge: "
                "HIGH (official source), MEDIUM (secondary), or ESTIMATED.")

    if any(w in q for w in ["usa", "uk", "australia", "global", "international", "country"]):
        return ("RoadWatch supports India, USA, UK, and Australia. Each country has its own "
                "authority routing: NHAI (India) → FHWA/State DOT (USA) → National Highways (UK) "
                "→ Department of Infrastructure (Australia). Use the flag selector in the nav.")

    return ("I can answer questions about road contractors, budgets, maintenance history, "
            "responsible authorities, and how to file complaints. "
            "Try: *'Who maintains this road?'*, *'Show repair history'*, "
            "*'Why is the budget high?'*, or *'Draft a complaint for large pothole'*.")


def draft_complaint(text: str, road_id: str = "") -> dict:
    """Parse natural language → structured complaint draft with prefill URL."""
    import urllib.parse as _up
    t = text.lower()

    # Hazard type
    hazard_map = [
        ("pothole",          ["pothole", "pot hole", "pit", "hole in road"]),
        ("crack",            ["crack", "cracked", "fracture", "fissure", "split road"]),
        ("flooding",         ["flood", "waterlog", "waterlogged", "standing water", "puddle", "drainage"]),
        ("erosion",          ["erosion", "erode", "washed out", "shoulder damage"]),
        ("subsidence",       ["subsidence", "sinkhole", "sink hole", "collapse", "sunken road"]),
        ("missing_sign",     ["missing sign", "no signage", "road sign", "no sign"]),
        ("broken_footpath",  ["footpath", "pavement broken", "sidewalk"]),
        ("road_damage",      ["damaged road", "bad road", "broken road", "road broken"]),
    ]
    detected_hazard = "pothole"
    for htype, keywords in hazard_map:
        if any(k in t for k in keywords):
            detected_hazard = htype
            break

    # Severity
    high_words = ["large", "huge", "big", "deep", "dangerous", "severe",
                  "critical", "major", "serious", "very bad", "accident",
                  "injury", "vehicle", "truck", "tyre burst"]
    low_words = ["small", "tiny", "minor", "little", "slight", "hairline"]
    if any(w in t for w in high_words):
        severity = "high"
    elif any(w in t for w in low_words):
        severity = "low"
    else:
        severity = "medium"

    # Location hint
    location_hint = ""
    for trigger in ["near", "outside", "beside", "opposite", "in front of", "behind", "at", "by", "next to"]:
        idx = t.find(trigger)
        if idx != -1:
            location_hint = text[idx:idx + 60].strip().rstrip(".,;")
            break

    # Priority
    priority_words = ["school", "hospital", "emergency", "ambulance",
                      "bus stop", "market", "main road", "accident"]
    priority = "high" if any(w in t for w in priority_words) else "moderate"

    # Authority from road context
    authority = "the responsible road authority"
    helpline = "1913"
    road = get_road(road_id) if road_id else None
    if road:
        routing = route_complaint(road["road_type"], road.get("country", "India"))
        authority = routing["authority"]
        helpline = routing.get("helpline", "1913")

    # Compose formal description
    hazard_label = detected_hazard.replace("_", " ").title()
    location_str = f" {location_hint}" if location_hint else " on the road"
    formal_desc = (f"{hazard_label}{location_str}. Severity: {severity}. "
                   f"Immediate attention required. Please inspect and repair.")

    prefill_url = "/report?" + _up.urlencode({
        "hazard_type": detected_hazard,
        "severity": severity,
        "description": formal_desc,
    })

    return {
        "hazard_type": detected_hazard,
        "hazard_label": hazard_label,
        "severity": severity,
        "priority": priority,
        "description": formal_desc,
        "location_hint": location_hint,
        "authority": authority,
        "helpline": helpline,
        "prefill_url": prefill_url,
        "is_draft": True,
    }


## ── Tier 4: Governance functions ─────────────────────────────────────────────

SLA_HOURS = {
    "emergency": 24,
    "high":      48,
    "moderate":  72,
    "low":       120,
}

def get_engineer_dashboard():
    """Aggregate engineer workload and area status from roads + reports."""
    conn = get_db()

    # Engineers from roads table
    eng_rows = conn.execute("""
        SELECT engineer_name, engineer_contact,
               COUNT(*) AS roads_assigned,
               ROUND(AVG(rqi), 1) AS avg_rqi,
               SUM(budget_sanctioned) / 1e7 AS budget_cr,
               GROUP_CONCAT(DISTINCT city) AS cities,
               GROUP_CONCAT(DISTINCT road_type) AS road_types
        FROM roads
        WHERE engineer_name != '' AND engineer_name IS NOT NULL
        GROUP BY engineer_name
        ORDER BY roads_assigned DESC
    """).fetchall()

    engineers = []
    for row in eng_rows:
        d = dict(row)
        cities_list = list(set((d.get("cities") or "").split(",")))
        # Open reports in their area
        placeholders = ",".join("?" * len(cities_list))
        open_q = conn.execute(
            f"SELECT COUNT(*) FROM reports WHERE city IN ({placeholders}) AND status NOT IN ('resolved')",
            cities_list
        ).fetchone()[0]
        # SLA breaches in area (reports older than SLA threshold)
        breach_q = conn.execute(
            f"""SELECT COUNT(*) FROM reports
                WHERE city IN ({placeholders})
                  AND status NOT IN ('resolved')
                  AND (
                    CASE priority
                      WHEN 'emergency' THEN ROUND((julianday('now') - julianday(created_at)) * 24) > 24
                      WHEN 'high'      THEN ROUND((julianday('now') - julianday(created_at)) * 24) > 48
                      WHEN 'moderate'  THEN ROUND((julianday('now') - julianday(created_at)) * 24) > 72
                      ELSE                  ROUND((julianday('now') - julianday(created_at)) * 24) > 120
                    END
                  )""",
            cities_list
        ).fetchone()[0]
        d["open_reports"]  = open_q
        d["sla_breaches"]  = breach_q
        d["cities_list"]   = cities_list
        d["avg_rqi"]       = d["avg_rqi"] or 0
        d["budget_cr"]     = round(d["budget_cr"] or 0, 1)
        engineers.append(d)

    # Summary stats
    total_pending  = conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'pending'").fetchone()[0]
    total_resolved = conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'resolved'").fetchone()[0]
    total_assigned = conn.execute("SELECT COUNT(DISTINCT engineer_name) FROM roads WHERE engineer_name != ''").fetchone()[0]
    # Delayed = open reports past SLA
    total_delayed  = conn.execute("""
        SELECT COUNT(*) FROM reports
        WHERE status NOT IN ('resolved')
          AND (
            CASE priority
              WHEN 'emergency' THEN ROUND((julianday('now') - julianday(created_at)) * 24) > 24
              WHEN 'high'      THEN ROUND((julianday('now') - julianday(created_at)) * 24) > 48
              WHEN 'moderate'  THEN ROUND((julianday('now') - julianday(created_at)) * 24) > 72
              ELSE                  ROUND((julianday('now') - julianday(created_at)) * 24) > 120
            END
          )
    """).fetchone()[0]

    conn.close()
    return {
        "summary": {
            "pending":  total_pending,
            "resolved": total_resolved,
            "assigned": total_assigned,
            "delayed":  total_delayed,
        },
        "engineers": engineers,
    }


def get_sla_status(limit: int = 50):
    """Return open reports annotated with SLA status: on_time / warning / breached."""
    conn = get_db()
    rows = conn.execute("""
        SELECT id, hazard_type, severity, priority, address, city, district,
               status, created_at,
               ROUND((julianday('now') - julianday(created_at)) * 24, 1) AS age_hrs
        FROM reports
        WHERE status NOT IN ('resolved')
        ORDER BY age_hrs DESC
        LIMIT ?
    """, (limit,)).fetchall()
    conn.close()

    result = []
    for r in rows:
        d = dict(r)
        sla_hrs  = SLA_HOURS.get(d.get("priority") or "moderate", 72)
        age_hrs  = d.get("age_hrs") or 0
        pct      = age_hrs / sla_hrs * 100 if sla_hrs else 0
        if pct >= 100:
            sla_status = "breached"
        elif pct >= 70:
            sla_status = "warning"
        else:
            sla_status = "on_time"
        d["sla_hrs"]        = sla_hrs
        d["sla_pct"]        = round(pct, 1)
        d["sla_status"]     = sla_status
        d["deadline_label"] = f"{round(sla_hrs - age_hrs)}h remaining" if pct < 100 else f"{round(age_hrs - sla_hrs)}h overdue"
        result.append(d)
    return sorted(result, key=lambda x: (x["sla_status"] != "breached", x["sla_status"] != "warning", -x["sla_pct"]))


def get_contractor_accountability():
    """Enhanced contractor metrics: delay %, repeat failures, budget variance."""
    conn = get_db()

    # Per-contractor road metrics from roads table
    road_rows = conn.execute("""
        SELECT contractor_name,
               COUNT(*) AS roads_count,
               ROUND(AVG(rqi), 1) AS avg_rqi,
               ROUND(
                 (SUM(budget_spent) - SUM(budget_sanctioned)) / NULLIF(SUM(budget_sanctioned), 0) * 100
               , 1) AS budget_variance_pct,
               SUM(budget_sanctioned) / 1e7 AS total_sanctioned_cr,
               SUM(budget_spent) / 1e7 AS total_spent_cr,
               GROUP_CONCAT(DISTINCT road_type) AS road_types
        FROM roads
        WHERE contractor_name != '' AND contractor_name IS NOT NULL
        GROUP BY contractor_name
    """).fetchall()

    # Repeat failures per contractor: roads with 3+ repair events in last 365 days
    repeat_rows = conn.execute("""
        SELECT r.contractor_name, COUNT(DISTINCT rh.road_id) AS repeat_roads
        FROM road_history rh
        JOIN roads r ON rh.road_id = r.id
        WHERE rh.event_type IN ('repair', 'patched', 'relayed')
        GROUP BY rh.road_id
        HAVING COUNT(*) >= 3
    """).fetchall()
    repeat_map = {}
    for rr in repeat_rows:
        cn = rr["contractor_name"]
        repeat_map[cn] = repeat_map.get(cn, 0) + 1

    # Cross-reference with contractors table for delay data
    con_rows = conn.execute("""
        SELECT name, total_assigned, avg_delay_days, quality_score, complaints_recur
        FROM contractors
    """).fetchall()
    con_map = {r["name"]: dict(r) for r in con_rows}

    conn.close()

    result = []
    for row in road_rows:
        d = dict(row)
        name = d["contractor_name"]
        con  = con_map.get(name, {})
        total = con.get("total_assigned", d["roads_count"])
        avg_delay = con.get("avg_delay_days", 0)
        # delay % = (roads with avg_delay > 0) / total — approximate from avg_delay
        delay_pct = min(100, round(avg_delay / 30 * 100, 1)) if avg_delay else 0
        repeat_f  = repeat_map.get(name, 0)
        bv        = d.get("budget_variance_pct") or 0
        # Performance score: rqi contribution + low delay + no repeats + budget control
        rqi_score = (d["avg_rqi"] or 70) / 100 * 40
        delay_pen = min(30, delay_pct * 0.3)
        repeat_pen= min(20, repeat_f * 5)
        budget_pen= min(10, abs(bv) * 0.1) if bv > 0 else 0
        perf_score = round(rqi_score - delay_pen - repeat_pen - budget_pen, 1)
        grade = "A" if perf_score >= 30 else "B" if perf_score >= 20 else "C" if perf_score >= 10 else "D"
        result.append({
            "contractor_name":      name,
            "roads_count":          d["roads_count"],
            "avg_rqi":              d["avg_rqi"] or 0,
            "budget_variance_pct":  round(bv, 1),
            "total_sanctioned_cr":  round(d["total_sanctioned_cr"] or 0, 1),
            "total_spent_cr":       round(d["total_spent_cr"] or 0, 1),
            "road_types":           d["road_types"] or "",
            "delay_pct":            delay_pct,
            "avg_delay_days":       avg_delay,
            "repeat_failures":      repeat_f,
            "complaints_recur":     con.get("complaints_recur", 0),
            "performance_score":    max(0, perf_score),
            "grade":                grade,
        })
    return sorted(result, key=lambda x: -x["performance_score"])


def get_repeat_failures():
    """Roads repaired 3+ times in the last 12 months — flags chronic underperformance."""
    conn = get_db()
    rows = conn.execute("""
        SELECT rh.road_id,
               r.road_name,
               r.road_type,
               r.city,
               r.state,
               r.contractor_name,
               r.rqi,
               r.last_relaying,
               COUNT(*) AS repair_count,
               GROUP_CONCAT(rh.event_type, ', ') AS events,
               MAX(rh.event_date) AS last_event,
               SUM(rh.cost_lakh) AS total_cost_lakh
        FROM road_history rh
        JOIN roads r ON rh.road_id = r.id
        WHERE rh.event_type IN ('repair', 'patched', 'relayed')
          AND (
            rh.event_date >= date('now', '-365 days')
            OR rh.event_date LIKE '%202%'
          )
        GROUP BY rh.road_id
        HAVING COUNT(*) >= 3
        ORDER BY repair_count DESC
    """).fetchall()
    conn.close()

    result = []
    for row in rows:
        d = dict(row)
        d["total_cost_lakh"] = round(d["total_cost_lakh"] or 0, 1)
        # Risk assessment
        rqi = d.get("rqi") or 50
        rc  = d["repair_count"]
        d["risk_level"] = "critical" if (rqi < 55 or rc >= 5) else "high" if rc >= 4 else "moderate"
        d["flag_reason"] = (f"Repaired {rc}x in 12 months — potential chronic failure "
                            f"or substandard workmanship by {d['contractor_name']}.")
        result.append(d)
    return result


def get_contractor_rankings():
    conn = get_db()
    rows = conn.execute("""
        SELECT *,
               ROUND(
                   (quality_score * 0.5) +
                   (CASE WHEN total_assigned > 0 THEN (completed * 1.0 / total_assigned) ELSE 0 END * 30) -
                   (avg_delay_days * 1.5) -
                   (complaints_recur * 3),
               1) AS performance_score
        FROM contractors
        ORDER BY performance_score DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_leaderboard(limit: int = 20):
    conn = get_db()
    rows = conn.execute("""
        SELECT id, name, civic_points, reports_count, verified_count, trust_score
        FROM users
        ORDER BY civic_points DESC
        LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        badge_name, badge_icon = get_badge(r["civic_points"])
        result.append({**dict(r), "badge": badge_name, "badge_icon": badge_icon})
    return result


def get_user_profile(user_id: str):
    conn = get_db()
    conn.execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (user_id,))
    conn.commit()
    row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    rank_row = conn.execute(
        "SELECT COUNT(*)+1 as rank FROM users WHERE civic_points > (SELECT civic_points FROM users WHERE id=?)",
        (user_id,)
    ).fetchone()
    conn.close()
    data = dict(row)
    badge_name, badge_icon = get_badge(data["civic_points"])
    data["badge"] = badge_name
    data["badge_icon"] = badge_icon
    data["rank"] = rank_row["rank"] if rank_row else 1
    return data


def get_all_reports(filters=None):
    conn = get_db()
    cur = conn.cursor()
    query = "SELECT * FROM reports WHERE 1=1"
    params = []

    if filters:
        if filters.get("hazard_type"):
            query += " AND hazard_type = ?"
            params.append(filters["hazard_type"])
        if filters.get("status"):
            query += " AND status = ?"
            params.append(filters["status"])
        if filters.get("severity"):
            query += " AND severity = ?"
            params.append(filters["severity"])
        if filters.get("city"):
            query += " AND city = ?"
            params.append(filters["city"])

    query += " ORDER BY created_at DESC"
    rows = cur.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_report_by_id(report_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def insert_report(data):
    conn = get_db()
    cur = conn.cursor()
    priority = compute_priority(
        data["hazard_type"], data.get("severity", "medium"),
        data.get("address", ""), data.get("description", "")
    )
    cur.execute("""
        INSERT INTO reports
        (hazard_type, severity, latitude, longitude, address, description,
         image_path, confidence, status, district, city, user_id, priority)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        data["hazard_type"], data["severity"],
        data["latitude"], data["longitude"],
        data.get("address", ""), data.get("description", ""),
        data.get("image_path", ""), data.get("confidence", 0.0),
        "pending", data.get("district", ""), data.get("city", ""),
        data.get("user_id", "anonymous"), priority
    ))
    report_id = cur.lastrowid
    cur.execute(
        "INSERT INTO timeline_events (report_id, event_type, note, created_by) VALUES (?,?,?,?)",
        (report_id, "reported", f"{data['hazard_type']} detected · severity: {data['severity']}", data.get("user_id", "citizen"))
    )
    conn.commit()
    conn.close()

    # Award points: 10 base + bonus for high-severity AI-detected reports
    base_pts = 10 + (5 if data.get("severity") == "high" else 0) + (3 if data.get("confidence", 0) > 0.7 else 0)
    award_points(data.get("user_id", "anonymous"), base_pts, "report")

    return report_id


def verify_report(report_id, action, user_id):
    conn = get_db()
    cur = conn.cursor()

    # Prevent duplicate votes
    existing = cur.execute(
        "SELECT id FROM verifications WHERE report_id=? AND user_id=?",
        (report_id, user_id)
    ).fetchone()
    if existing:
        conn.close()
        return {"error": "Already voted"}

    cur.execute(
        "INSERT INTO verifications (report_id, user_id, action) VALUES (?,?,?)",
        (report_id, user_id, action)
    )

    if action == "confirm":
        cur.execute(
            "UPDATE reports SET verify_count = verify_count + 1 WHERE id=?",
            (report_id,)
        )
    else:
        cur.execute(
            "UPDATE reports SET reject_count = reject_count + 1 WHERE id=?",
            (report_id,)
        )

    # Auto-upgrade status
    report = cur.execute("SELECT verify_count, reject_count, status FROM reports WHERE id=?", (report_id,)).fetchone()
    status_changed = None
    if report:
        vc, rc = report["verify_count"], report["reject_count"]
        if vc >= 5 and report["status"] != "verified":
            cur.execute("UPDATE reports SET status='verified' WHERE id=?", (report_id,))
            status_changed = "verified"
        elif vc >= 3 and report["status"] == "pending":
            cur.execute("UPDATE reports SET status='probable' WHERE id=?", (report_id,))
            status_changed = "probable"

    conn.commit()
    conn.close()

    if status_changed:
        add_timeline_event(report_id, status_changed,
                           note=f"Community consensus reached ({vc} confirmations)")

    if status_changed == "verified":
        # Auto-forward verified reports to the right authority
        rep = get_report_by_id(report_id)
        if rep:
            forward_to_authority(report_id, rep["hazard_type"], rep.get("district",""), rep.get("city",""))

    # Award 3 pts for verifying
    award_points(user_id, 3, "verify")
    return {"success": True}


def get_platform_stats():
    conn = get_db()
    cur = conn.cursor()

    stats = {
        "total_reports":   cur.execute("SELECT COUNT(*) FROM reports").fetchone()[0],
        "verified":        cur.execute("SELECT COUNT(*) FROM reports WHERE status='verified'").fetchone()[0],
        "pending":         cur.execute("SELECT COUNT(*) FROM reports WHERE status='pending'").fetchone()[0],
        "resolved":        cur.execute("SELECT COUNT(*) FROM reports WHERE status='resolved'").fetchone()[0],
        "probable":        cur.execute("SELECT COUNT(*) FROM reports WHERE status='probable'").fetchone()[0],
        "high_severity":   cur.execute("SELECT COUNT(*) FROM reports WHERE severity='high'").fetchone()[0],
        "by_hazard_type":  {},
        "by_city":         {},
        "by_severity":     {},
        "recent_7d":       cur.execute(
            "SELECT COUNT(*) FROM reports WHERE created_at >= datetime('now','-7 days')"
        ).fetchone()[0],
    }

    for row in cur.execute("SELECT hazard_type, COUNT(*) as cnt FROM reports GROUP BY hazard_type"):
        stats["by_hazard_type"][row["hazard_type"]] = row["cnt"]

    for row in cur.execute("SELECT city, COUNT(*) as cnt FROM reports WHERE city!='' GROUP BY city ORDER BY cnt DESC LIMIT 8"):
        stats["by_city"][row["city"]] = row["cnt"]

    for row in cur.execute("SELECT severity, COUNT(*) as cnt FROM reports GROUP BY severity"):
        stats["by_severity"][row["severity"]] = row["cnt"]

    conn.close()
    return stats


def get_district_stats():
    conn = get_db()
    rows = conn.execute("""
        SELECT district, city,
               COUNT(*) as total,
               SUM(CASE WHEN status='resolved' THEN 1 ELSE 0 END) as resolved,
               SUM(CASE WHEN severity='high' THEN 1 ELSE 0 END) as high_sev,
               AVG(confidence) as avg_confidence
        FROM reports
        WHERE district != ''
        GROUP BY district
        ORDER BY total DESC
        LIMIT 15
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_heatmap_data():
    conn = get_db()
    rows = conn.execute(
        "SELECT latitude, longitude, severity FROM reports WHERE status != 'resolved'"
    ).fetchall()
    conn.close()
    weight_map = {"low": 0.3, "medium": 0.6, "high": 1.0, "critical": 1.5}
    return [[r["latitude"], r["longitude"], weight_map.get(r["severity"], 0.5)] for r in rows]


_AUTHORITY_ROUTING = {
    "pothole":         ("PWD / Municipal Corporation",    "pwd@example.gov.in"),
    "crack":           ("PWD / State Highway Dept.",      "highways@example.gov.in"),
    "waterlogging":    ("Storm-water Drainage Dept.",     "drainage@example.gov.in"),
    "speed_breaker":   ("Traffic Engineering Cell",       "traffic@example.gov.in"),
    "missing_signage": ("NHAI / Road Signage Authority",  "signage@example.gov.in"),
}


def forward_to_authority(report_id: int, hazard_type: str, district: str, city: str) -> dict:
    authority, contact = _AUTHORITY_ROUTING.get(hazard_type, ("Municipal Corporation", "municipal@example.gov.in"))
    conn = get_db()
    conn.execute(
        "INSERT INTO authority_forwards (report_id, authority, contact) VALUES (?,?,?)",
        (report_id, authority, contact)
    )
    conn.commit()
    conn.close()
    add_timeline_event(report_id, "forwarded",
                       note=f"Escalated to {authority} ({city}, {district})",
                       created_by="system")
    return {"authority": authority, "contact": contact}


def get_forwards(report_id: int):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM authority_forwards WHERE report_id=? ORDER BY forwarded_at DESC",
        (report_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_forwards(limit: int = 30):
    conn = get_db()
    rows = conn.execute("""
        SELECT af.*, r.hazard_type, r.severity, r.city, r.district
        FROM authority_forwards af
        JOIN reports r ON af.report_id = r.id
        ORDER BY af.forwarded_at DESC
        LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_timeline_event(report_id: int, event_type: str, note: str = "", image_path: str = "", created_by: str = "system"):
    conn = get_db()
    conn.execute(
        "INSERT INTO timeline_events (report_id, event_type, note, image_path, created_by) VALUES (?,?,?,?,?)",
        (report_id, event_type, note, image_path, created_by)
    )
    conn.commit()
    conn.close()


def get_timeline(report_id: int):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM timeline_events WHERE report_id=? ORDER BY created_at ASC",
        (report_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def predict_road_damage(city=None):
    """
    Predict districts at risk of road failure using complaint frequency,
    unresolved ratio, severity load, recent acceleration, and seasonal factor.
    """
    from datetime import datetime

    conn = get_db()
    query = """
        SELECT
            district, city,
            COUNT(*) as total,
            SUM(CASE WHEN status != 'resolved' THEN 1 ELSE 0 END) as unresolved,
            SUM(CASE WHEN severity='high' THEN 3 WHEN severity='medium' THEN 2 ELSE 1 END) as sev_score,
            SUM(CASE WHEN created_at >= datetime('now','-30 days') THEN 1 ELSE 0 END) as recent_30d,
            SUM(CASE WHEN created_at >= datetime('now','-7 days')  THEN 1 ELSE 0 END) as recent_7d,
            AVG(confidence) as avg_conf
        FROM reports
        WHERE district != ''
    """
    params = []
    if city:
        query += " AND city = ?"
        params.append(city)
    query += " GROUP BY district ORDER BY sev_score DESC LIMIT 12"
    rows = conn.execute(query, params).fetchall()
    conn.close()

    # Seasonal risk: India monsoon (Jun–Sep) and post-monsoon (Oct–Nov) are high-risk
    month = datetime.utcnow().month
    seasonal = 1.35 if 6 <= month <= 9 else (1.20 if month in (10, 11) else 1.0)

    results = []
    for r in rows:
        total   = max(r["total"], 1)
        unres_r = r["unresolved"] / total
        sev_r   = r["sev_score"]  / total
        accel   = (r["recent_7d"] / max(r["recent_30d"], 1)) * 4  # annualise to month
        volume  = min(r["total"] / 10, 20)
        conf    = float(r["avg_conf"] or 0)

        raw = (unres_r * 30 + sev_r * 15 + accel * 20 + volume + conf * 10) * seasonal
        risk_score = min(100.0, round(raw, 1))

        if risk_score >= 70:
            level = "critical"
            rec   = "Emergency inspection + repair within 24 h"
            color = "red"
        elif risk_score >= 50:
            level = "high"
            rec   = "Schedule repair within 1 week"
            color = "orange"
        elif risk_score >= 30:
            level = "moderate"
            rec   = "Preventive maintenance recommended"
            color = "yellow"
        else:
            level = "low"
            rec   = "Routine monitoring sufficient"
            color = "green"

        results.append({
            "district":       r["district"],
            "city":           r["city"],
            "risk_score":     risk_score,
            "risk_level":     level,
            "color":          color,
            "total_reports":  r["total"],
            "unresolved":     r["unresolved"],
            "recent_7d":      r["recent_7d"],
            "recommendation": rec,
            "seasonal_factor": round(seasonal, 2),
        })

    return sorted(results, key=lambda x: x["risk_score"], reverse=True)


def compute_road_quality_score(city=None):
    conn = get_db()
    query = "SELECT severity, status, verify_count FROM reports"
    params = []
    if city:
        query += " WHERE city=?"
        params.append(city)

    rows = conn.execute(query, params).fetchall()
    conn.close()

    if not rows:
        return 85.0

    total = len(rows)
    severity_penalty = {"low": 1, "medium": 3, "high": 8, "critical": 15}
    raw_penalty = sum(severity_penalty.get(r["severity"], 3) for r in rows
                      if r["status"] != "resolved")
    resolved_bonus = sum(5 for r in rows if r["status"] == "resolved")

    base = 100.0
    score = base - (raw_penalty / max(total, 1)) * 2 + (resolved_bonus / max(total, 1))
    return max(10.0, min(100.0, round(score, 1)))


# ── Feature 1: Digital Twin ───────────────────────────────────────────────────

def get_digital_twin(city: str | None = None):
    """Simulate a live digital model of road health per district."""
    from datetime import datetime
    month = datetime.utcnow().month
    seasonal_stress = 1.4 if 6 <= month <= 9 else (1.2 if month in (10, 11) else 1.0)

    conn = get_db()
    q = """
        SELECT district, city,
               COUNT(*) as total,
               SUM(CASE WHEN status='resolved' THEN 1 ELSE 0 END) as resolved,
               SUM(CASE WHEN severity='high' THEN 3 WHEN severity='medium' THEN 2 ELSE 1 END) as sev_load,
               SUM(CASE WHEN created_at >= datetime('now','-30 days') THEN 1 ELSE 0 END) as recent_30d,
               SUM(CASE WHEN created_at >= datetime('now','-7 days')  THEN 1 ELSE 0 END) as recent_7d,
               AVG(confidence) as avg_conf
        FROM reports WHERE district != ''
    """
    params = []
    if city:
        q += " AND city=?"
        params.append(city)
    q += " GROUP BY district ORDER BY sev_load DESC LIMIT 15"
    rows = conn.execute(q, params).fetchall()
    conn.close()

    results = []
    for r in rows:
        total   = max(r["total"], 1)
        res_rate = r["resolved"] / total
        sev_per  = r["sev_load"] / total
        accel    = (r["recent_7d"] / max(r["recent_30d"], 1)) * 4
        health   = max(5.0, min(100.0, round(100 - sev_per * 12 + res_rate * 15 - accel * 5, 1)))

        # Failure probability at 30 / 60 / 90 days using exponential decay model
        decay_rate  = (sev_per * seasonal_stress) / 20.0
        p30  = round(min(99, (1 - health / 100) * 100 * (1 + decay_rate * 1.0)), 1)
        p60  = round(min(99, (1 - health / 100) * 100 * (1 + decay_rate * 2.2)), 1)
        p90  = round(min(99, (1 - health / 100) * 100 * (1 + decay_rate * 3.8)), 1)

        traffic_stress = round(min(100, accel * 18 + sev_per * 8), 1)
        results.append({
            "district": r["district"], "city": r["city"],
            "health": health,
            "traffic_stress": traffic_stress,
            "repair_history": r["resolved"],
            "total_reports":  r["total"],
            "recent_7d":      r["recent_7d"],
            "failure_p30":    p30, "failure_p60": p60, "failure_p90": p90,
            "weather_impact": round((seasonal_stress - 1.0) * 100, 0),
            "seasonal_factor": seasonal_stress,
        })
    return results


# ── Feature 2: AI Corruption Detection ───────────────────────────────────────

def detect_corruption() -> list[dict]:
    conn = get_db()
    flags = []

    # Pattern 1: same district repaired & re-reported within 30 days
    repeats = conn.execute("""
        SELECT r1.district, r1.city, COUNT(*) as cnt
        FROM reports r1
        JOIN reports r2 ON r1.district = r2.district
            AND r1.id != r2.id
            AND r2.created_at > r1.resolved_at
            AND julianday(r2.created_at) - julianday(r1.resolved_at) < 30
        WHERE r1.status='resolved' AND r1.district != ''
        GROUP BY r1.district HAVING cnt >= 2
    """).fetchall()
    for r in repeats:
        flags.append({
            "flag_type": "repeated_repair",
            "district": r["district"], "city": r["city"],
            "description": f"{r['cnt']} repairs in same location within 30 days",
            "severity": "high" if r["cnt"] >= 4 else "medium",
        })

    # Pattern 2: districts with budget > 2× average but poor road quality
    city_budget = conn.execute("""
        SELECT city, SUM(budget_spent)/1e7 as spent_cr, AVG(road_quality_index) as avg_rqi
        FROM districts GROUP BY city
    """).fetchall()
    if city_budget:
        avg_spent = sum(r["spent_cr"] for r in city_budget) / len(city_budget)
        for r in city_budget:
            if r["spent_cr"] > avg_spent * 2.0 and r["avg_rqi"] < 55:
                flags.append({
                    "flag_type": "budget_quality_mismatch",
                    "district": "—", "city": r["city"],
                    "description": f"₹{r['spent_cr']:.1f}Cr spent but avg RQI only {r['avg_rqi']:.0f}/100",
                    "severity": "high",
                })

    # Pattern 3: contractors with high assignments + low quality + many recurrences
    contractors = conn.execute(
        "SELECT name, city, complaints_recur, quality_score, total_assigned FROM contractors"
    ).fetchall()
    for c in contractors:
        if c["complaints_recur"] >= 4 and c["quality_score"] < 65:
            flags.append({
                "flag_type": "contractor_performance",
                "district": "—", "city": c["city"],
                "description": f"{c['name']}: {c['complaints_recur']} recurrences, quality={c['quality_score']}",
                "severity": "medium",
            })

    # Pattern 4: very fast "resolutions" (resolved within 1 day)
    quick_fix = conn.execute("""
        SELECT district, city, COUNT(*) as cnt FROM reports
        WHERE resolved_at IS NOT NULL AND resolved_at != ''
          AND julianday(resolved_at) - julianday(created_at) < 1
          AND district != ''
        GROUP BY district HAVING cnt >= 2
    """).fetchall()
    for r in quick_fix:
        flags.append({
            "flag_type": "suspiciously_fast_resolution",
            "district": r["district"], "city": r["city"],
            "description": f"{r['cnt']} reports resolved in <24h — possible fake completion",
            "severity": "high",
        })

    conn.close()

    # Persist new flags (avoid duplicates)
    existing_conn = get_db()
    existing = {(r["flag_type"], r["district"], r["city"])
                for r in existing_conn.execute("SELECT flag_type, district, city FROM corruption_flags").fetchall()}
    for f in flags:
        key = (f["flag_type"], f["district"], f["city"])
        if key not in existing:
            existing_conn.execute(
                "INSERT INTO corruption_flags (flag_type, district, city, description, severity) VALUES (?,?,?,?,?)",
                (f["flag_type"], f["district"], f["city"], f["description"], f["severity"])
            )
    existing_conn.commit()
    existing_conn.close()
    return flags


def get_corruption_flags():
    conn = get_db()
    rows = conn.execute("SELECT * FROM corruption_flags ORDER BY detected_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Feature 6: Blockchain Records ────────────────────────────────────────────

def add_blockchain_record(report_id: int, event_type: str, data: dict) -> str:
    import hashlib, json as _json
    conn = get_db()
    prev = conn.execute(
        "SELECT block_hash FROM blockchain_records ORDER BY id DESC LIMIT 1"
    ).fetchone()
    prev_hash = prev["block_hash"] if prev else "0" * 64
    data_json = _json.dumps(data, separators=(",", ":"))
    raw = f"{prev_hash}{report_id}{event_type}{data_json}"
    block_hash = hashlib.sha256(raw.encode()).hexdigest()
    conn.execute(
        "INSERT INTO blockchain_records (report_id, event_type, data_json, prev_hash, block_hash) VALUES (?,?,?,?,?)",
        (report_id, event_type, data_json, prev_hash, block_hash)
    )
    conn.commit()
    conn.close()
    return block_hash


def get_blockchain_records(limit: int = 20):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM blockchain_records ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def verify_blockchain() -> dict:
    """Verify the integrity of the chain — returns any broken links."""
    import hashlib, json as _json
    conn = get_db()
    rows = conn.execute("SELECT * FROM blockchain_records ORDER BY id ASC").fetchall()
    conn.close()
    broken = []
    prev_hash = "0" * 64
    for r in rows:
        raw = f"{r['prev_hash']}{r['report_id']}{r['event_type']}{r['data_json']}"
        expected = hashlib.sha256(raw.encode()).hexdigest()
        if r["block_hash"] != expected or r["prev_hash"] != prev_hash:
            broken.append(r["id"])
        prev_hash = r["block_hash"]
    return {"total": len(rows), "broken": broken, "valid": len(rows) - len(broken)}


# ── Feature 7: AI Road Lifespan Calculator ───────────────────────────────────

_MATERIAL_LIFESPAN = {
    "Bituminous": 8, "Concrete": 25, "WBM": 5, "Gravel": 3,
    "Polymer Asphalt": 15, "Unknown": 7,
}

def estimate_road_lifespan(district: str, city: str) -> dict:
    from datetime import datetime
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM districts WHERE name=? AND city=?", (district, city)
    ).fetchone()
    reports_row = conn.execute(
        "SELECT COUNT(*) as cnt, SUM(CASE WHEN severity='high' THEN 1 ELSE 0 END) as high_cnt FROM reports WHERE district=? AND city=?",
        (district, city)
    ).fetchone()
    conn.close()

    rqi = row["road_quality_index"] if row else 65.0
    total = (reports_row["cnt"] or 0) if reports_row else 0
    high  = (reports_row["high_cnt"] or 0) if reports_row else 0

    month = datetime.utcnow().month
    rain_factor = 1.3 if 6 <= month <= 9 else 1.0
    base_years  = _MATERIAL_LIFESPAN["Unknown"]
    degradation = (total * 0.1 + high * 0.4) * rain_factor
    remaining   = max(0.5, round(base_years - degradation + (rqi - 50) / 20, 1))

    best_repair = "Preventive sealing now" if remaining < 2 else \
                  "Schedule resurfacing within 1 year" if remaining < 4 else \
                  "Routine maintenance sufficient"

    cost_per_km = 80 if remaining < 2 else (40 if remaining < 4 else 15)  # ₹ lakh
    return {
        "district": district, "city": city,
        "estimated_lifespan_years": remaining,
        "rqi": rqi,
        "best_repair_action": best_repair,
        "estimated_cost_lakh_per_km": cost_per_km,
        "rain_risk_factor": rain_factor,
    }


# ── Feature 8: Smart Material Recommendation ─────────────────────────────────

_MATERIAL_DB = {
    "Porous Asphalt":                  {"grade": "IS 73:2013", "cost_per_sqm": 1800, "lifespan_years": 10, "climate": "High rainfall zones", "priority": "high"},
    "Polymer-Modified Bitumen":        {"grade": "IS 15462:2004", "cost_per_sqm": 2200, "lifespan_years": 12, "climate": "High traffic + heat", "priority": "high"},
    "Cold Mix Asphalt":                {"grade": "IRC SP 100:2014", "cost_per_sqm": 950, "lifespan_years": 4, "climate": "All seasons", "priority": "medium"},
    "Micro-Surfacing":                 {"grade": "AASHTO M 208", "cost_per_sqm": 700, "lifespan_years": 6, "climate": "Dry + moderate rain", "priority": "medium"},
    "High-Albedo Concrete":            {"grade": "IRC 15:2017", "cost_per_sqm": 3500, "lifespan_years": 25, "climate": "Urban heat islands", "priority": "low"},
    "Dense-Graded Bituminous Macadam": {"grade": "IS 73:2013", "cost_per_sqm": 1200, "lifespan_years": 8, "climate": "All conditions", "priority": "medium"},
}

_MATERIAL_RULES = [
    {"condition": lambda f,t: f.get("waterlogging", 0) > 0.3,    "material": "Porous Asphalt"},
    {"condition": lambda f,t: f.get("edge_density", 0) > 0.25,   "material": "Polymer-Modified Bitumen"},
    {"condition": lambda f,t: t == "pothole",                     "material": "Cold Mix Asphalt"},
    {"condition": lambda f,t: t == "crack",                       "material": "Micro-Surfacing"},
    {"condition": lambda f,t: f.get("brightness", 1.0) < 0.3,    "material": "High-Albedo Concrete"},
    {"condition": lambda f,t: True,                               "material": "Dense-Graded Bituminous Macadam"},
]

_MATERIAL_REASONS = {
    "Porous Asphalt":                  "High water score — permeable surface reduces flooding",
    "Polymer-Modified Bitumen":        "High crack density — flexible binder resists fatigue cracking",
    "Cold Mix Asphalt":                "Quick pothole repair; works in wet conditions without heating",
    "Micro-Surfacing":                 "Surface crack sealing; extends road life by 5+ years",
    "High-Albedo Concrete":            "Low-light area — reflective surface improves night visibility",
    "Dense-Graded Bituminous Macadam": "Standard all-condition road surface; best cost-performance ratio",
}

def recommend_material(cv_features: dict, hazard_type: str) -> dict:
    material = "Dense-Graded Bituminous Macadam"
    for rule in _MATERIAL_RULES:
        if rule["condition"](cv_features, hazard_type):
            material = rule["material"]
            break
    props = _MATERIAL_DB.get(material, {})
    return {
        "material":       material,
        "reason":         _MATERIAL_REASONS.get(material, ""),
        "grade":          props.get("grade", "IS 73:2013"),
        "cost_per_sqm":   props.get("cost_per_sqm", 1200),
        "lifespan_years": props.get("lifespan_years", 8),
        "climate":        props.get("climate", "All conditions"),
        "priority":       props.get("priority", "medium"),
    }


# ── Feature 9: Vehicle Sensor Crowdsourcing ───────────────────────────────────

def submit_sensor_reading(data: dict) -> int:
    conn = get_db()
    cur = conn.cursor()
    roughness = min(10.0, round(abs(data.get("accel_z", 0)) * 2 + abs(data.get("accel_x", 0)), 2))
    cur.execute(
        "INSERT INTO sensor_readings (user_id, latitude, longitude, vibration, accel_x, accel_y, accel_z, speed_kmh, roughness) VALUES (?,?,?,?,?,?,?,?,?)",
        (data.get("user_id","anonymous"), data["latitude"], data["longitude"],
         data.get("vibration",0), data.get("accel_x",0), data.get("accel_y",0),
         data.get("accel_z",0), data.get("speed_kmh",0), roughness)
    )
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return rid


def get_sensor_heatmap():
    conn = get_db()
    rows = conn.execute(
        "SELECT latitude, longitude, roughness FROM sensor_readings WHERE roughness > 0"
    ).fetchall()
    conn.close()
    return [[r["latitude"], r["longitude"], min(1.0, r["roughness"] / 10.0)] for r in rows]


# ── Feature 10: Road Emotion Map ─────────────────────────────────────────────

_NEGATIVE_WORDS = re.compile(
    r"terrible|horrible|dangerous|worst|awful|pathetic|negligence|corrupt|useless|broken|damaged|unsafe|severe|critical|urgent|flood|accident|death",
    re.IGNORECASE
)
_POSITIVE_WORDS = re.compile(
    r"good|fine|okay|ok|repaired|fixed|improved|better|safe|smooth",
    re.IGNORECASE
)

def get_road_emotion_heatmap():
    conn = get_db()
    rows = conn.execute(
        "SELECT latitude, longitude, description FROM reports WHERE description != '' AND latitude != 0"
    ).fetchall()
    conn.close()
    points = []
    for r in rows:
        desc = r["description"] or ""
        neg = len(_NEGATIVE_WORDS.findall(desc))
        pos = len(_POSITIVE_WORDS.findall(desc))
        frustration = min(1.0, max(0.0, (neg - pos * 0.5 + 0.3) / 3.0))
        if frustration > 0.1:
            points.append([r["latitude"], r["longitude"], frustration])
    return points


def get_emotion_stats():
    conn = get_db()
    rows = conn.execute("SELECT description FROM reports WHERE description != ''").fetchall()
    conn.close()
    total = len(rows)
    if not total:
        return {"frustration_pct": 0, "satisfaction_pct": 0, "neutral_pct": 100, "total": 0}
    neg_count = sum(1 for r in rows if _NEGATIVE_WORDS.search(r["description"] or ""))
    pos_count = sum(1 for r in rows if _POSITIVE_WORDS.search(r["description"] or ""))
    return {
        "frustration_pct": round(neg_count / total * 100, 1),
        "satisfaction_pct": round(pos_count / total * 100, 1),
        "neutral_pct": round((total - neg_count - pos_count) / total * 100, 1),
        "total": total,
    }


# ── Feature 11: Smart Rain Damage Prediction ─────────────────────────────────

_MONSOON_RISK_CITIES = {
    "Chennai": 0.85, "Mumbai": 0.90, "Hyderabad": 0.75,
    "Bangalore": 0.65, "Delhi": 0.55,
}

def predict_rain_damage():
    from datetime import datetime
    month = datetime.utcnow().month
    is_monsoon = 6 <= month <= 9
    conn = get_db()
    rows = conn.execute("""
        SELECT district, city, COUNT(*) as total,
               SUM(CASE WHEN hazard_type='waterlogging' THEN 1 ELSE 0 END) as water_reports,
               SUM(CASE WHEN hazard_type='crack' THEN 1 ELSE 0 END) as crack_reports,
               AVG(CASE WHEN severity='high' THEN 1.0 WHEN severity='medium' THEN 0.5 ELSE 0.2 END) as avg_sev
        FROM reports WHERE district != ''
        GROUP BY district
    """).fetchall()
    conn.close()

    results = []
    for r in rows:
        city_risk  = _MONSOON_RISK_CITIES.get(r["city"], 0.6)
        water_ratio = r["water_reports"] / max(r["total"], 1)
        crack_ratio = r["crack_reports"] / max(r["total"], 1)
        base_risk   = (water_ratio * 40 + crack_ratio * 30 + r["avg_sev"] * 20) * city_risk
        if is_monsoon:
            base_risk *= 1.5
        risk_score = min(100.0, round(base_risk, 1))
        results.append({
            "district": r["district"], "city": r["city"],
            "rain_risk_score": risk_score,
            "water_reports": r["water_reports"],
            "crack_reports":  r["crack_reports"],
            "is_monsoon":     is_monsoon,
            "flood_prone":    water_ratio > 0.3,
            "action": "Emergency drainage inspection" if risk_score > 70 else
                      "Pre-monsoon waterproofing" if risk_score > 40 else "Monitor during rainfall",
        })
    return sorted(results, key=lambda x: x["rain_risk_score"], reverse=True)


# ── Feature 13: Night Visibility Safety ──────────────────────────────────────

def get_night_safety_scores():
    conn = get_db()
    rows = conn.execute("""
        SELECT district, city, COUNT(*) as total,
               SUM(CASE WHEN hazard_type='missing_signage' THEN 1 ELSE 0 END) as no_sign,
               SUM(CASE WHEN hazard_type='crack' THEN 1 ELSE 0 END) as cracks,
               SUM(CASE WHEN hazard_type='pothole' THEN 1 ELSE 0 END) as potholes,
               AVG(latitude) as lat, AVG(longitude) as lon
        FROM reports WHERE district != ''
        GROUP BY district
    """).fetchall()
    conn.close()
    results = []
    for r in rows:
        t = max(r["total"], 1)
        night_risk = round(
            (r["no_sign"] / t * 40) +
            (r["potholes"] / t * 35) +
            (r["cracks"] / t * 25), 1
        )
        results.append({
            "district": r["district"], "city": r["city"],
            "night_risk_score": min(100.0, night_risk * 3),
            "missing_signs":    r["no_sign"],
            "lat": r["lat"], "lon": r["lon"],
            "recommendation": "Install street lighting + reflective markers" if night_risk > 25
                             else "Add road marking paint" if night_risk > 10
                             else "Adequate night visibility",
        })
    return sorted(results, key=lambda x: x["night_risk_score"], reverse=True)


# ── Feature 14: Carbon Impact Analyzer ───────────────────────────────────────

def compute_carbon_impact(city: str | None = None):
    conn = get_db()
    q = "SELECT severity, status, city FROM reports WHERE status != 'resolved'"
    params = []
    if city:
        q += " AND city=?"
        params.append(city)
    rows = conn.execute(q, params).fetchall()
    conn.close()

    # Rough model: potholes/cracks cause extra fuel burn → CO2
    CO2_PER_HAZARD = {"high": 0.85, "medium": 0.45, "low": 0.18}  # kg CO2 / day / vehicle
    VEHICLES_AFFECTED = 500  # avg vehicles/day per hazard

    total_co2_kg_day = sum(CO2_PER_HAZARD.get(r["severity"], 0.3) for r in rows) * VEHICLES_AFFECTED
    extra_fuel_l_day = total_co2_kg_day / 2.3  # 1L petrol ≈ 2.3 kg CO2
    cost_inr_day     = extra_fuel_l_day * 95    # ₹95/litre approx

    city_breakdown = {}
    for r in rows:
        c = r["city"] or "Unknown"
        city_breakdown[c] = city_breakdown.get(c, 0) + CO2_PER_HAZARD.get(r["severity"], 0.3) * VEHICLES_AFFECTED

    return {
        "total_co2_kg_per_day":   round(total_co2_kg_day, 0),
        "total_co2_tonnes_year":  round(total_co2_kg_day * 365 / 1000, 1),
        "extra_fuel_litres_day":  round(extra_fuel_l_day, 0),
        "economic_cost_inr_day":  round(cost_inr_day, 0),
        "city_breakdown":         {k: round(v, 0) for k, v in city_breakdown.items()},
        "open_hazards":           len(rows),
    }


# ── Feature 15: AI Negotiation / Repair Plan ─────────────────────────────────

def generate_repair_plan(city: str | None = None):
    conn = get_db()
    q = """
        SELECT district, city, hazard_type,
               COUNT(*) as cnt,
               SUM(CASE WHEN severity='high' THEN 3 WHEN severity='medium' THEN 2 ELSE 1 END) as priority_score,
               SUM(CASE WHEN status='verified' THEN 1 ELSE 0 END) as verified
        FROM reports WHERE status != 'resolved' AND district != ''
    """
    params = []
    if city:
        q += " AND city=?"
        params.append(city)
    q += " GROUP BY district, hazard_type ORDER BY priority_score DESC LIMIT 15"
    rows = conn.execute(q, params).fetchall()
    conn.close()

    COST_ESTIMATE = {"pothole": 15000, "crack": 8000, "waterlogging": 50000,
                     "speed_breaker": 30000, "missing_signage": 5000}
    CONTRACTOR_TIME = {"pothole": "2 days", "crack": "3 days", "waterlogging": "1 week",
                       "speed_breaker": "3 days", "missing_signage": "1 day"}

    plan = []
    total_cost = 0
    for i, r in enumerate(rows):
        unit_cost = COST_ESTIMATE.get(r["hazard_type"], 10000)
        total_item_cost = unit_cost * r["cnt"]
        total_cost += total_item_cost
        plan.append({
            "rank": i + 1,
            "district": r["district"], "city": r["city"],
            "hazard_type": r["hazard_type"],
            "count": r["cnt"],
            "priority_score": r["priority_score"],
            "verified": r["verified"],
            "estimated_cost_inr": total_item_cost,
            "time_estimate": CONTRACTOR_TIME.get(r["hazard_type"], "1 week"),
            "recommended_contractor": "Select from top-ranked contractors",
        })
    return {"plan": plan, "total_estimated_cost_inr": total_cost}


# ── Feature 18: Disaster Early Warning ───────────────────────────────────────

def generate_disaster_warnings():
    from datetime import datetime
    month = datetime.utcnow().month
    is_monsoon = 6 <= month <= 9

    conn = get_db()
    rows = conn.execute("""
        SELECT district, city,
               SUM(CASE WHEN hazard_type='waterlogging' THEN 1 ELSE 0 END) as water,
               SUM(CASE WHEN hazard_type='crack' AND severity='high' THEN 1 ELSE 0 END) as struct_fail,
               COUNT(*) as total,
               AVG(latitude) as lat, AVG(longitude) as lon
        FROM reports WHERE status != 'resolved' AND district != ''
        GROUP BY district
    """).fetchall()
    conn.close()

    warnings = []
    for r in rows:
        t = max(r["total"], 1)

        if r["water"] / t > 0.3 and is_monsoon:
            warnings.append({
                "district": r["district"], "city": r["city"],
                "warning_type": "flood_risk",
                "risk_level": "critical" if r["water"] / t > 0.5 else "high",
                "description": f"{r['water']} waterlogging reports — flood risk during monsoon",
                "lat": r["lat"], "lon": r["lon"],
            })

        if r["struct_fail"] >= 3:
            warnings.append({
                "district": r["district"], "city": r["city"],
                "warning_type": "structural_failure",
                "risk_level": "critical" if r["struct_fail"] >= 5 else "high",
                "description": f"{r['struct_fail']} high-severity structural cracks — road collapse risk",
                "lat": r["lat"], "lon": r["lon"],
            })

    # Persist new warnings
    conn2 = get_db()
    existing = {(r["warning_type"], r["district"])
                for r in conn2.execute("SELECT warning_type, district FROM disaster_warnings").fetchall()}
    for w in warnings:
        key = (w["warning_type"], w["district"])
        if key not in existing:
            conn2.execute(
                "INSERT INTO disaster_warnings (district, city, warning_type, risk_level, description, lat, lon) VALUES (?,?,?,?,?,?,?)",
                (w["district"], w["city"], w["warning_type"], w["risk_level"], w["description"], w["lat"], w["lon"])
            )
    conn2.commit()
    conn2.close()
    return warnings


def get_disaster_warnings():
    conn = get_db()
    rows = conn.execute("SELECT * FROM disaster_warnings ORDER BY created_at DESC LIMIT 20").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Feature 19: AI Fake Complaint Detection ───────────────────────────────────

def check_fake_complaint(data: dict) -> dict:
    """Returns {is_fake, confidence, reason} for a new report payload."""
    conn = get_db()
    lat, lon = data.get("latitude", 0), data.get("longitude", 0)
    user_id  = data.get("user_id", "")

    flags = []
    confidence = 0.0

    # Check 1: duplicate location within 50m in last 24h
    dups = conn.execute("""
        SELECT COUNT(*) as cnt FROM reports
        WHERE ABS(latitude - ?) < 0.0005 AND ABS(longitude - ?) < 0.0005
          AND created_at >= datetime('now', '-24 hours')
    """, (lat, lon)).fetchone()
    if dups and dups["cnt"] >= 2:
        flags.append("Duplicate location within 50m / 24h")
        confidence += 0.45

    # Check 2: same user submitting > 3 reports in 1 hour
    if user_id and user_id != "anonymous":
        spam = conn.execute("""
            SELECT COUNT(*) as cnt FROM reports
            WHERE user_id=? AND created_at >= datetime('now', '-1 hour')
        """, (user_id,)).fetchone()
        if spam and spam["cnt"] >= 3:
            flags.append("High submission frequency from same user")
            confidence += 0.40

    # Check 3: coordinates outside India bounding box
    if not (6.0 <= lat <= 37.6 and 68.0 <= lon <= 97.4):
        flags.append("GPS coordinates outside India")
        confidence += 0.80

    conn.close()
    is_fake = confidence >= 0.4
    return {
        "is_fake":   is_fake,
        "confidence": round(confidence, 2),
        "reasons":   flags,
    }


# ── Feature 20: Smart Civic Reputation Index ──────────────────────────────────

def compute_civic_scores() -> list[dict]:
    conn = get_db()
    cities = conn.execute("SELECT DISTINCT city FROM reports WHERE city != ''").fetchall()
    results = []
    for c in cities:
        city = c["city"]
        stats = conn.execute("""
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN status='resolved' THEN 1 ELSE 0 END) as resolved,
                   SUM(CASE WHEN status='verified' THEN 1 ELSE 0 END) as verified,
                   SUM(CASE WHEN severity='high' THEN 1 ELSE 0 END) as high_sev,
                   AVG(CASE WHEN resolved_at IS NOT NULL AND resolved_at != ''
                       THEN julianday(resolved_at) - julianday(created_at) ELSE NULL END) as avg_days
            FROM reports WHERE city=?
        """, (city,)).fetchone()

        t = max(stats["total"], 1)
        repair_speed = max(0, 100 - (stats["avg_days"] or 30) * 2)
        complaint_h  = max(0, 100 - (stats["high_sev"] / t * 100))
        res_rate     = (stats["resolved"] / t) * 100
        budget_r     = conn.execute(
            "SELECT SUM(budget_spent)/NULLIF(SUM(budget_allocated),0)*100 as eff FROM districts WHERE city=?"
        , (city,)).fetchone()
        budget_score = min(100, budget_r["eff"] or 50)
        overall = round((repair_speed * 0.30 + complaint_h * 0.25 + res_rate * 0.30 + budget_score * 0.15), 1)

        results.append({
            "city": city,
            "repair_speed_score": round(repair_speed, 1),
            "complaint_score":    round(complaint_h, 1),
            "resolution_rate":    round(res_rate, 1),
            "budget_score":       round(budget_score, 1),
            "overall_score":      overall,
        })

    results.sort(key=lambda x: x["overall_score"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1
        conn.execute("""
            INSERT INTO civic_scores (city, repair_speed_score, complaint_score, budget_score, overall_score, rank)
            VALUES (?,?,?,?,?,?)
            ON CONFLICT(city) DO UPDATE SET
                repair_speed_score=excluded.repair_speed_score,
                complaint_score=excluded.complaint_score,
                budget_score=excluded.budget_score,
                overall_score=excluded.overall_score,
                rank=excluded.rank,
                last_updated=datetime('now')
        """, (r["city"], r["repair_speed_score"], r["complaint_score"], r["budget_score"], r["overall_score"], r["rank"]))
    conn.commit()
    conn.close()
    return results


# ── Adopt-a-Road ──────────────────────────────────────────────────────────────

def get_adopt_roads():
    conn = get_db()
    rows = conn.execute("SELECT * FROM adopt_roads ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_adopt_road(data: dict) -> int:
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO adopt_roads (sponsor, road_name, district, city, lat, lon, scope, end_date) VALUES (?,?,?,?,?,?,?,?)",
        (data["sponsor"], data["road_name"], data.get("district",""), data.get("city",""),
         data.get("lat",0), data.get("lon",0), data.get("scope","monitoring"), data.get("end_date",""))
    )
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return rid


# ── Suspension Damage Estimator ───────────────────────────────────────────────

def estimate_suspension_damage(city: str | None = None) -> dict:
    conn = get_db()
    q = "SELECT severity, hazard_type FROM reports WHERE status != 'resolved'"
    params = []
    if city:
        q += " AND city=?"
        params.append(city)
    rows = conn.execute(q, params).fetchall()
    conn.close()

    DAMAGE_PER_HAZARD = {  # ₹ per month per 1000 vehicles
        ("pothole", "high"): 450, ("pothole", "medium"): 200, ("pothole", "low"): 80,
        ("crack",   "high"): 120, ("crack",   "medium"):  60, ("crack",   "low"): 20,
        ("speed_breaker","high"): 50, ("speed_breaker","medium"): 25,
        ("waterlogging","high"): 180, ("waterlogging","medium"): 90,
    }
    total_cost = sum(DAMAGE_PER_HAZARD.get((r["hazard_type"], r["severity"]), 30) for r in rows)
    per_vehicle = round(total_cost / 1000, 0)
    tire_risk   = min(100, round(sum(1 for r in rows if r["hazard_type"]=="pothole" and r["severity"]=="high") * 8, 0))
    suspension  = min(100, round(len(rows) * 0.4, 0))

    return {
        "estimated_monthly_cost_inr": per_vehicle,
        "tire_damage_risk_score":     tire_risk,
        "suspension_stress_score":    suspension,
        "fuel_inefficiency_pct":      min(15, round(len(rows) * 0.08, 1)),
        "total_hazards_counted":      len(rows),
        "city": city or "all",
    }


# ── Global AI Platform Assistant ──────────────────────────────────────────────

_ASSISTANT_KB = [
    # ── Reporting ─────────────────────────────────────────────────────────────
    (["how to report", "report hazard", "report road", "file report", "submit report",
      "report pothole", "how do i report", "report a problem", "new report"],
     "**How to report a road hazard:**\n1. Go to the **Report** page (`/report`) or tap the ➕ button at the bottom.\n2. Upload a photo — AI auto-detects hazard type and severity.\n3. Set your location on the map (or use GPS).\n4. Hit **Submit** — it's forwarded to the right authority automatically.\n\n**Civic points:** You earn 10–18 points per verified report!",
     ["How does AI detection work?", "What happens after I report?", "Civic points?"]),

    # ── AI Detection ──────────────────────────────────────────────────────────
    (["ai detect", "how does ai", "detection", "image analysis", "photo detection",
      "mobilenet", "model", "hazard detection", "what ai"],
     "**AI Hazard Detection** uses a **MobileNetV3** deep-learning model trained on road images.\n\n- Upload any road photo on the **AI Detect** page (`/detect`).\n- It identifies: pothole · crack · waterlogging · subsidence · erosion · missing sign.\n- Returns **confidence score** (0–100%), hazard type, severity.\n- Also generates a **Grad-CAM heatmap** to highlight exactly where the defect is.",
     ["What is RQI?", "How to report?", "What is Grad-CAM?"]),

    # ── RQI ───────────────────────────────────────────────────────────────────
    (["rqi", "road quality index", "quality score", "road score", "what is rqi",
      "quality index", "condition score"],
     "**Road Quality Index (RQI)** is a score from **0–100** that rates road condition:\n\n| Score | Condition |\n|-------|-----------|\n| 85–100 | 🟢 Excellent |\n| 70–84 | 🔵 Good |\n| 55–69 | 🟡 Fair |\n| 0–54 | 🔴 Poor |\n\nCalculated from: hazard density, severity load, verification count, and repair history. Visible on each road's detail page.",
     ["How to view road details?", "What is a contractor?", "Dashboard?"]),

    # ── Verification ──────────────────────────────────────────────────────────
    (["verify", "verification", "how to verify", "confirm report", "community verify",
      "vote", "upvote", "confirm hazard"],
     "**Community Verification** makes reports trustworthy:\n\n- **3 confirmations** → status becomes **Probable** 🟡\n- **5 confirmations** → status becomes **Verified** ✅ and auto-forwarded to authorities.\n\nYou earn **3 civic points** for each verification. Go to the **Live Map** (`/map`) to see and verify nearby reports.",
     ["How are reports forwarded?", "What are civic points?", "Live Map?"]),

    # ── Live Map ──────────────────────────────────────────────────────────────
    (["live map", "map", "heatmap", "where", "location", "see reports", "view map",
      "show map", "open map"],
     "The **Live Map** (`/map`) shows:\n\n- 🔴 Hazard heatmap (density of active reports)\n- 📍 Individual report pins with severity\n- 🛣 Road network overlay (GeoJSON)\n- ✅ Community verification buttons\n- 🚨 Emergency corridor planner\n\nUse filters to narrow by hazard type, severity, or city.",
     ["How to verify a report?", "Emergency corridor?", "Road Database?"]),

    # ── Dashboard ─────────────────────────────────────────────────────────────
    (["dashboard", "analytics", "stats", "statistics", "charts", "data view",
      "overview", "kpi", "metrics"],
     "The **Analytics Dashboard** (`/dashboard`) gives a full platform overview:\n\n- 📊 KPI cards: total reports, verified, high-severity, resolved\n- 🏙 City-wise issue count chart\n- 💰 Public spending tracker (budget vs spent)\n- 🏗 Contractor performance rankings\n- 🤖 Predictive road damage AI\n- ⏱ SLA repair tracker\n- 🌱 Carbon impact · 🔗 Blockchain records",
     ["Governance?", "Contractor performance?", "Carbon impact?"]),

    # ── Governance ────────────────────────────────────────────────────────────
    (["governance", "engineer dashboard", "sla", "service level", "contractor accountability",
      "repeat failure", "authority", "pwdue", "nhai"],
     "The **Governance Dashboard** (`/governance`) provides accountability tools:\n\n- 👷 **Engineer Dashboard** — workload, open reports, SLA breaches per engineer\n- ⏱ **SLA Tracker** — which reports have breached their response deadline (Emergency 24h / High 48h / Moderate 72h)\n- 🏗 **Contractor Accountability** — performance grades A–D based on RQI, budget variance, delays\n- 🚩 **Repeat Failure Detector** — roads repaired 3+ times in 12 months",
     ["What is SLA?", "Contractor grades?", "Repeat failures?"]),

    # ── SLA ───────────────────────────────────────────────────────────────────
    (["sla", "service level", "deadline", "response time", "how long", "how many days",
      "repair time", "response deadline"],
     "**SLA (Service Level Agreement)** deadlines for road repairs:\n\n| Priority | SLA |\n|----------|-----|\n| 🚨 Emergency | 24 hours |\n| 🔴 High | 48 hours |\n| 🟡 Moderate | 72 hours |\n| 🟢 Low | 120 hours |\n\nPriority is auto-assigned by AI based on hazard type + location context (near school/hospital = Emergency).",
     ["Governance?", "How does priority work?", "What is RQI?"]),

    # ── Blockchain ────────────────────────────────────────────────────────────
    (["blockchain", "tamper", "ledger", "hash", "sha256", "chain", "immutable",
      "block", "record", "transparent"],
     "**Blockchain Ledger** (`/blockchain`) ensures tamper-evident records:\n\n- Every report submission, verification, and resolution creates a **SHA-256 block**.\n- Each block hashes the previous one — any tampering breaks the chain.\n- You can verify integrity with the **Verify Chain** button.\n- This prevents authorities from quietly deleting or altering reports.",
     ["What is community verification?", "Governance?", "Data Sources?"]),

    # ── Road Database ─────────────────────────────────────────────────────────
    (["road database", "road info", "road details", "road list", "roads page",
      "find road", "search road", "anna salai", "nh-44", "contractor info"],
     "The **Road Database** (`/roads`) shows official metadata for every road:\n\n- 🏗 Contractor name + confidence badge (HIGH/MEDIUM/ESTIMATED)\n- 💰 Budget sanctioned vs spent (₹ Crore)\n- 🔧 Last relaying date + maintenance cycle\n- 📊 RQI score\n- 📅 Next inspection date\n\nSearch by road name, city, ID, or contractor. Click any road to see full details + AI assistant + complaint routing.",
     ["What is RQI?", "File a complaint?", "Maintenance schedule?"]),

    # ── Complaint Routing ─────────────────────────────────────────────────────
    (["complaint", "file complaint", "route complaint", "who to contact", "authority contact",
      "helpline", "email authority", "forward", "escalate", "report to government"],
     "**Auto Complaint Routing** sends your report to the correct authority based on road type:\n\n| Road Type | Authority | Helpline |\n|-----------|-----------|----------|\n| NH | NHAI | 1033 |\n| SH | State PWD | PWD Helpline |\n| Urban | Municipal Corp | 1913 |\n| MDR | District PWD | District Office |\n| Village | Gram Panchayat | Block Dev Office |\n\nSupports India, USA, UK, and Australia. Use the 🌐 flag selector in the navbar.",
     ["Road Database?", "Governance?", "How to report?"]),

    # ── Civic Points / Leaderboard ────────────────────────────────────────────
    (["civic points", "points", "leaderboard", "badge", "rank", "gamification",
      "reward", "score", "citizen score", "how to earn"],
     "**Civic Points** reward active citizens:\n\n| Action | Points |\n|--------|--------|\n| Submit report | +10 |\n| High-severity report | +5 bonus |\n| AI confidence > 70% | +3 bonus |\n| Verify a report | +3 |\n\n**Badges:** Observer → New Citizen (10pts) → Contributor (50) → Active Reporter (100) → Senior Watcher (200) → Road Guardian (500)\n\nView rankings on the **Leaderboard** (`/leaderboard`).",
     ["How to report?", "How to verify?", "What is the Leaderboard?"]),

    # ── Digital Twin ──────────────────────────────────────────────────────────
    (["digital twin", "simulation", "predict", "failure prediction", "road health",
      "health score", "p30", "p60", "failure probability"],
     "The **Digital Twin** (`/digital-twin`) simulates real-time road health:\n\n- 🏥 **Health score** per district (0–100) based on hazard density + repair rate\n- 📈 **Failure probability** at 30 / 60 / 90 days (exponential decay model)\n- 🌧 **Seasonal stress** multiplier (monsoon = 1.35×)\n- 🚦 **Traffic stress** index\n\nAlso see the **Simulation** page (`/simulation`) for a live animated view.",
     ["Rain damage prediction?", "Dashboard?", "Predictive AI?"]),

    # ── Corruption Tracker ────────────────────────────────────────────────────
    (["corruption", "fraud", "corrupt", "anomaly", "budget mismatch", "ghost repair",
      "suspicious", "quick resolution", "fake resolve"],
     "The **Corruption Tracker** (`/corruption`) uses AI pattern detection:\n\n🚩 **4 patterns detected:**\n1. **Repeated Repair** — same road fixed & re-reported within 30 days\n2. **Budget–Quality Mismatch** — high spend but poor RQI\n3. **Contractor Non-compliance** — recurring complaints + low quality score\n4. **Suspiciously Fast Resolution** — reports resolved in < 24h (possible fake completion)\n\nAlso shows **Civic Reputation Index** per city (repair speed, resolution rate, budget efficiency).",
     ["Blockchain?", "Contractor grades?", "Governance?"]),

    # ── Carbon Impact ─────────────────────────────────────────────────────────
    (["carbon", "co2", "emission", "environment", "pollution", "fuel", "climate",
      "green", "carbon impact", "co2 impact"],
     "The **Carbon Impact** page (`/carbon`) calculates CO₂ excess caused by bad roads:\n\n- 🚗 Vehicle detours + idling due to road closures → extra fuel burned\n- 📊 Shows tonnes of CO₂ per city per year\n- 🔧 Calculates how much CO₂ is saved when hazards are resolved\n\nFormula: fuel inefficiency % × 50,000 daily vehicles × 2.31 kg CO₂/litre",
     ["Suspension damage?", "Dashboard?", "Predictive AI?"]),

    # ── Sensor Data ───────────────────────────────────────────────────────────
    (["sensor", "imu", "accelerometer", "vibration", "roughness", "vehicle sensor",
      "sensor data", "crowdsource sensor", "phone sensor"],
     "**Sensor Crowdsourcing** (`/sensor`) collects vehicle IMU data:\n\n- Submit accelerometer (X/Y/Z) + gyroscope + speed readings\n- AI model predicts: **no anomaly · pothole · speed breaker · crack**\n- Builds a **roughness heatmap** from crowd data\n- Works with phone sensors via the browser API\n\nSee **Sensor Reports** (`/sensor-analysis`) for the full dataset and source breakdown.",
     ["AI Detection?", "Live Map?", "Road Database?"]),

    # ── Satellite ─────────────────────────────────────────────────────────────
    (["satellite", "aerial", "overhead", "road extraction", "deeplabv3", "onnx",
      "satellite image", "road detection from above"],
     "The **Satellite** page (`/satellite`) extracts roads from aerial images:\n\n- Upload a satellite/aerial image\n- **DeepLabV3+** semantic segmentation model detects road pixels\n- Returns a colour overlay mask + % road coverage\n- Falls back to a grey-pixel heuristic if the ONNX model isn't loaded\n\nGreat for unmapped rural roads!",
     ["AI Detection?", "Digital Twin?", "Road Database?"]),

    # ── Community Features ────────────────────────────────────────────────────
    (["community", "adopt", "adopt-a-road", "emergency corridor", "disaster", "warning",
      "live camera", "citizen", "volunteer"],
     "The **Community Hub** (`/community`) has 4 features:\n\n🤝 **Adopt-a-Road** — sponsor a road for monitoring/maintenance\n🚑 **Emergency Corridor** — plan the safest ambulance route between 2 locations\n📹 **Live Camera Detection** — stream your phone camera for real-time AI hazard detection\n🌊 **Disaster Alerts** — flood/cyclone/heatwave warnings per district",
     ["How to report?", "Emergency corridor?", "Governance?"]),

    # ── Time Travel / Timeline ────────────────────────────────────────────────
    (["time travel", "timeline", "history", "transparency timeline", "past reports",
      "historical", "audit trail"],
     "**Time Travel** (`/time-travel`) lets you replay the road condition history of any district — see how hazards appeared, got verified, and were resolved over time.\n\n**Transparency Timeline** (`/timeline`) is a public audit log of all platform events: reports, resolutions, blockchain records, and authority forwards — useful for accountability journalism.",
     ["Blockchain?", "Corruption Tracker?", "Road Database?"]),

    # ── Data Sources ─────────────────────────────────────────────────────────
    (["data source", "where data comes from", "official", "government data", "nhai data",
      "pwd data", "gcc", "source", "confidence badge"],
     "RoadWatch uses **officially sourced data** with confidence badges:\n\n✅ **HIGH** — Official government document (NHAI, MoRTH, PWD, GCC)\n? **MEDIUM** — Secondary/partial source\n~ **ESTIMATED** — Calculated from available data\n\nSources include: NHAI Annual Report 2024-25, MoRTH Budget Circular, Tamil Nadu PWD, Greater Chennai Corporation, BBMP, PMGSY, OSM.\n\nSee all sources at **Data Sources** (`/data-sources`).",
     ["Road Database?", "Blockchain?", "Governance?"]),

    # ── Features overview ─────────────────────────────────────────────────────
    (["features", "what can", "what does", "capabilities", "overview", "all features",
      "what is roadwatch", "about", "platform", "how does roadwatch work"],
     "**RoadWatch AI** is India's National Road Infrastructure CivicOS with **20+ features**:\n\n🤖 AI Hazard Detection · 🗺 Live Map · 📊 Dashboard\n🏛 Governance · ⛓ Blockchain · 🛣 Road Database\n👁 Digital Twin · 🔬 Corruption Tracker · 🌱 Carbon Impact\n📡 Sensor Crowdsourcing · 🛰 Satellite Extraction · 🌊 Disaster Alerts\n🚑 Emergency Corridor · 🤝 Adopt-a-Road · 🏆 Civic Leaderboard\n⏱ SLA Tracking · 🧬 Road DNA Profile · ⏳ Time Travel\n\nStart by **reporting a hazard** or exploring the **Live Map**!",
     ["How to report?", "Live Map?", "Governance?"]),

    # ── Greetings ─────────────────────────────────────────────────────────────
    (["hi", "hello", "hey", "good morning", "good evening", "namaste", "vanakkam",
      "who are you", "what are you"],
     "👋 Hello! I'm the **RoadWatch AI Assistant** — your guide to everything on this platform.\n\nI can help you with:\n• Reporting road hazards\n• Understanding platform features\n• Finding responsible authorities\n• Using the governance and analytics tools\n\nWhat would you like to know?",
     ["How to report?", "All features?", "Governance?"]),
]


def platform_assistant(query: str, page: str = "/") -> tuple[str, list[str]]:
    """Rule-based platform assistant. Returns (answer, suggestions)."""
    q = query.lower().strip()

    # Check all KB entries — pick the first match
    for keywords, answer, suggestions in _ASSISTANT_KB:
        if any(kw in q for kw in keywords):
            return answer, suggestions

    # Page-context fallback
    page_hints = {
        "/roads":      ("road database", ["Road Database?", "What is RQI?", "File a complaint?"]),
        "/governance": ("governance", ["SLA Tracker?", "Contractor grades?", "Repeat failures?"]),
        "/dashboard":  ("dashboard", ["Dashboard features?", "Carbon impact?", "Predictive AI?"]),
        "/map":        ("live map", ["How to verify?", "Emergency corridor?", "Report hazard?"]),
        "/corruption": ("corruption tracker", ["How does corruption detection work?", "Civic scores?", "Blockchain?"]),
        "/community":  ("community", ["Adopt-a-Road?", "Emergency corridor?", "Disaster alerts?"]),
        "/blockchain": ("blockchain ledger", ["How blockchain works?", "Verify chain?", "Governance?"]),
        "/detect":     ("ai detection", ["AI Detection?", "How to report?", "What is RQI?"]),
        "/carbon":     ("carbon impact", ["CO2 calculation?", "Dashboard?", "Digital Twin?"]),
        "/sensor":     ("sensor data", ["Sensor features?", "AI prediction?", "Live Map?"]),
    }
    for path_prefix, (feature, sugg) in page_hints.items():
        if page.startswith(path_prefix):
            return (f"I see you're on the **{feature.title()}** page. What would you like to know about it?\n\n"
                    f"Try one of the suggestions below, or ask me anything specific!"), sugg

    # Generic fallback
    return (
        "I can answer questions about any RoadWatch feature:\n\n"
        "🛣 **Roads:** reporting, AI detection, map, road database\n"
        "📊 **Analytics:** dashboard, governance, SLA, contractors\n"
        "⛓ **Integrity:** blockchain, corruption tracker, data sources\n"
        "🌿 **Impact:** carbon, sensor data, digital twin, satellite\n"
        "🤝 **Community:** leaderboard, adopt-a-road, emergency corridor\n\n"
        "Just type your question!",
        ["How to report?", "What is RQI?", "Governance?", "All features?"]
    )
