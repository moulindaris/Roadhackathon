"""
Seed the SQLite database with realistic demo data for Indian cities.
Run once: python seed_data.py
"""

import random
import sqlite3
from datetime import datetime, timedelta

from database import DB_PATH, init_db

HAZARD_TYPES = ["pothole", "speed_breaker", "crack", "waterlogging", "missing_signage"]
SEVERITIES   = ["low", "medium", "high"]
STATUSES     = ["pending", "probable", "verified", "resolved"]

CITY_DATA = {
    "Chennai": {
        "center": (13.0827, 80.2707),
        "districts": ["Adyar", "Velachery", "Tambaram", "Anna Nagar", "T. Nagar",
                       "Mylapore", "Perambur", "Kodambakkam"],
        "budget": 48_50_00_000,
    },
    "Mumbai": {
        "center": (19.0760, 72.8777),
        "districts": ["Andheri", "Bandra", "Dadar", "Kurla", "Thane",
                       "Borivali", "Malad", "Kandivali"],
        "budget": 72_00_00_000,
    },
    "Delhi": {
        "center": (28.6139, 77.2090),
        "districts": ["Connaught Place", "Dwarka", "Rohini", "Janakpuri",
                       "Lajpat Nagar", "Saket", "Pitampura", "Karol Bagh"],
        "budget": 65_00_00_000,
    },
    "Bangalore": {
        "center": (12.9716, 77.5946),
        "districts": ["Koramangala", "Indiranagar", "Whitefield", "Jayanagar",
                       "Malleshwaram", "HSR Layout", "Electronic City", "Hebbal"],
        "budget": 55_00_00_000,
    },
    "Hyderabad": {
        "center": (17.3850, 78.4867),
        "districts": ["Banjara Hills", "Jubilee Hills", "Madhapur", "Gachibowli",
                       "Secunderabad", "Ameerpet", "Kukatpally", "LB Nagar"],
        "budget": 42_00_00_000,
    },
}

DESCRIPTIONS = {
    "pothole": [
        "Large pothole causing vehicle damage on main road",
        "Deep water-filled pothole near bus stop",
        "Multiple potholes spanning entire lane",
        "Pothole causing severe traffic congestion",
        "Road collapsed due to water seepage underneath",
    ],
    "speed_breaker": [
        "Unmarked speed breaker without proper signage",
        "Speed bump without reflective paint causing accidents at night",
        "Excessively high speed breaker damaging vehicle undercarriage",
        "Speed breaker placed in dangerous blind curve",
        "Broken speed breaker with sharp edges",
    ],
    "crack": [
        "Longitudinal cracking along road centerline",
        "Alligator cracking indicating structural failure",
        "Transverse cracks causing bumpy ride",
        "Edge cracks near footpath causing widening",
        "Deep cracks allowing water infiltration to subbase",
    ],
    "waterlogging": [
        "Severe waterlogging after light rain, knee-deep water",
        "Stagnant water blocking pedestrian crossing",
        "Flooded underpass creating traffic hazard",
        "Blocked storm drains causing road flooding",
        "Water accumulation at low-lying junction",
    ],
    "missing_signage": [
        "Stop sign missing at major intersection",
        "Speed limit board missing on highway stretch",
        "Faded pedestrian crossing markings invisible at night",
        "Missing diversion boards during road construction",
        "No entry sign damaged and lying on ground",
    ],
}

ADDRESSES = [
    "Near {} Bus Stand", "Opposite {} Market", "Junction of {} Main Road",
    "Behind {} Metro Station", "Beside {} Park", "In front of {} School",
    "Adjacent to {} Hospital", "At {} Flyover", "Towards {} Railway Station",
]

LANDMARKS = [
    "City Center", "Railway", "Market", "Masjid", "Mandir", "College",
    "Hospital", "Park", "Metro", "Mall", "Junction", "Signal",
]


def random_offset(center, radius=0.05):
    lat = center[0] + random.uniform(-radius, radius)
    lon = center[1] + random.uniform(-radius, radius)
    return round(lat, 6), round(lon, 6)


def random_date(days_back=90):
    delta = timedelta(
        days=random.randint(0, days_back),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return (datetime.now() - delta).strftime("%Y-%m-%d %H:%M:%S")


def generate_reports(n=120):
    reports = []
    cities = list(CITY_DATA.keys())

    for _ in range(n):
        city_name = random.choice(cities)
        city = CITY_DATA[city_name]
        district = random.choice(city["districts"])
        lat, lon = random_offset(city["center"])

        hazard = random.choice(HAZARD_TYPES)
        severity = random.choices(SEVERITIES, weights=[30, 45, 25])[0]
        status = random.choices(STATUSES, weights=[20, 25, 35, 20])[0]

        verify_map = {"pending": 0, "probable": 3, "verified": 5, "resolved": 7}
        verify_count = verify_map[status] + random.randint(0, 3)
        reject_count = random.randint(0, 2)

        landmark = random.choice(LANDMARKS)
        address = random.choice(ADDRESSES).format(landmark) + f", {district}, {city_name}"
        description = random.choice(DESCRIPTIONS[hazard])

        confidence = round(random.uniform(0.55, 0.97), 2)
        civic_pts = 10 if status in ("verified", "resolved") else 5

        created = random_date(90)
        resolved_at = None
        if status == "resolved":
            created_dt = datetime.strptime(created, "%Y-%m-%d %H:%M:%S")
            resolved_at = (created_dt + timedelta(days=random.randint(3, 30))).strftime("%Y-%m-%d %H:%M:%S")

        reports.append({
            "hazard_type":   hazard,
            "severity":      severity,
            "latitude":      lat,
            "longitude":     lon,
            "address":       address,
            "description":   description,
            "confidence":    confidence,
            "verify_count":  verify_count,
            "reject_count":  reject_count,
            "status":        status,
            "district":      district,
            "city":          city_name,
            "user_id":       f"citizen_{random.randint(100, 999)}",
            "civic_points":  civic_pts,
            "created_at":    created,
            "resolved_at":   resolved_at,
        })

    return reports


def seed_districts():
    rows = []
    for city_name, city in CITY_DATA.items():
        for district in city["districts"]:
            budget = round(city["budget"] / len(city["districts"]) * random.uniform(0.7, 1.3))
            spent  = round(budget * random.uniform(0.3, 0.8))
            rqi    = round(random.uniform(42, 88), 1)
            rows.append((district, city_name, "India", rqi, budget, spent))
    return rows


SPONSOR_NAMES = [
    "Infosys Foundation", "TCS CSR", "Wipro Cares", "HDFC Bank", "Tata Motors",
    "Mahindra Rise", "Bajaj Auto", "Hero MotoCorp", "Bosch India", "Maruti Foundation",
]

ROAD_NAMES = [
    "Anna Salai", "MG Road", "NH-44 Service Road", "Rajiv Gandhi Salai",
    "Old Mahabalipuram Road", "Outer Ring Road", "EPIP Zone Road",
    "Hosur Road", "Airport Road", "SH-17 Bypass",
]

CONTRACTOR_NAMES = [
    "GreenBuild Infra Pvt Ltd", "RoadTech Solutions", "BharathWays Construction",
    "PavePro India Ltd", "NationalHighway Contractors", "SmartPave Systems",
    "JK Infrastructure", "Delhi Road Works", "Mumbai Roadbuilders",
    "Chennai Highway Corp",
]

FLAG_TYPES = ["recurring_repair", "cost_inflation", "non_responsive", "quality_defect", "timeline_breach"]
FLAG_DESCRIPTIONS = {
    "recurring_repair": "Same pothole repaired 3 times in 6 months — suspected substandard material use",
    "cost_inflation": "Repair cost 4x higher than market rate for similar work in neighbouring district",
    "non_responsive": "Authority notified 30+ days ago — no acknowledgement or action taken",
    "quality_defect": "Road surface deteriorated within 2 months of repair — poor compaction suspected",
    "timeline_breach": "Repair timeline exceeded SLA by 45 days with no escalation",
}


def seed_sensor_readings(conn, reports):
    """Seed realistic accelerometer/vibration data for vehicle sensor crowdsourcing."""
    readings = []
    for r in random.sample(reports, min(80, len(reports))):
        n = random.randint(3, 12)
        for _ in range(n):
            lat_off = random.uniform(-0.003, 0.003)
            lon_off = random.uniform(-0.003, 0.003)
            roughness = random.uniform(0.1, 0.95)
            if r["severity"] == "high":
                roughness = max(roughness, 0.55)
            readings.append((
                f"citizen_{random.randint(100, 999)}",
                r["latitude"] + lat_off,
                r["longitude"] + lon_off,
                round(random.uniform(0.1, 9.8), 3),   # vibration
                round(random.uniform(-2.0, 2.0), 3),  # accel_x
                round(random.uniform(-2.0, 2.0), 3),  # accel_y
                round(random.uniform(8.5, 10.5), 3),  # accel_z
                round(random.uniform(10, 60), 1),     # speed_kmh
                round(roughness, 3),
                random_date(60),
            ))
    conn.executemany("""
        INSERT INTO sensor_readings
        (user_id, latitude, longitude, vibration, accel_x, accel_y, accel_z,
         speed_kmh, roughness, created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    """, readings)
    return len(readings)


def seed_adopt_roads(conn):
    rows = []
    for city_name, city in CITY_DATA.items():
        district = random.choice(city["districts"])
        lat, lon = random_offset(city["center"], 0.03)
        sponsor  = random.choice(SPONSOR_NAMES)
        road     = random.choice(ROAD_NAMES)
        scope    = random.choice(["monitoring", "repair", "full_maintenance"])
        start    = random_date(180)
        rows.append((sponsor, road, district, city_name, lat, lon, scope, start, "active"))
    conn.executemany("""
        INSERT INTO adopt_roads (sponsor, road_name, district, city, lat, lon, scope, start_date, status)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, rows)
    return len(rows)


def seed_blockchain_records(conn, n_reports):
    prev_hash = "0" * 64
    rows = []
    for report_id in range(1, n_reports + 1):
        import hashlib, json as _json
        event = random.choice(["report_submitted", "community_verified", "authority_forwarded", "repair_completed"])
        data  = _json.dumps({"hazard_type": random.choice(["pothole","crack","waterlogging"]),
                              "city": random.choice(list(CITY_DATA.keys()))})
        block_hash = hashlib.sha256(f"{report_id}{event}{data}{prev_hash}".encode()).hexdigest()
        rows.append((report_id, event, data, prev_hash, block_hash, random_date(90)))
        prev_hash = block_hash
    conn.executemany("""
        INSERT INTO blockchain_records (report_id, event_type, data_json, prev_hash, block_hash, created_at)
        VALUES (?,?,?,?,?,?)
    """, rows)
    return len(rows)


def seed_contractors(conn):
    rows = []
    for i, name in enumerate(CONTRACTOR_NAMES):
        city = list(CITY_DATA.keys())[i % len(CITY_DATA)]
        assigned  = random.randint(10, 50)
        completed = random.randint(int(assigned * 0.5), assigned)
        rows.append((
            name, city, assigned, completed,
            round(random.uniform(2, 30), 1),   # avg_delay_days
            round(random.uniform(45, 95), 1),  # quality_score
            random.randint(0, 8),              # complaints_recur
            random_date(30),
        ))
    conn.executemany("""
        INSERT OR IGNORE INTO contractors
        (name, city, total_assigned, completed, avg_delay_days, quality_score, complaints_recur, last_active)
        VALUES (?,?,?,?,?,?,?,?)
    """, rows)
    return len(rows)


def seed_corruption_flags(conn):
    rows = []
    for city_name, city in CITY_DATA.items():
        n = random.randint(1, 3)
        for _ in range(n):
            district = random.choice(city["districts"])
            flag_type = random.choice(FLAG_TYPES)
            rows.append((
                flag_type,
                district,
                city_name,
                FLAG_DESCRIPTIONS[flag_type],
                random.choice(["low", "medium", "high"]),
                f"Report IDs: {random.randint(1,40)}, {random.randint(1,40)}",
                random.choice(["open", "under_review"]),
                random_date(60),
            ))
    conn.executemany("""
        INSERT INTO corruption_flags
        (flag_type, district, city, description, severity, evidence, status, detected_at)
        VALUES (?,?,?,?,?,?,?,?)
    """, rows)
    return len(rows)


def seed_civic_scores(conn):
    cities = list(CITY_DATA.keys())
    rows = []
    for city in cities:
        rows.append((
            city,
            round(random.uniform(40, 90), 1),
            round(random.uniform(40, 90), 1),
            round(random.uniform(40, 90), 1),
            round(random.uniform(40, 90), 1),
            round(random.uniform(40, 90), 1),
            0,
        ))
    # Rank by overall score
    rows.sort(key=lambda r: r[5], reverse=True)
    rows = [(r[0], r[1], r[2], r[3], r[4], r[5], i + 1) for i, r in enumerate(rows)]
    conn.executemany("""
        INSERT OR REPLACE INTO civic_scores
        (city, repair_speed_score, complaint_score, budget_score, quality_score, overall_score, rank)
        VALUES (?,?,?,?,?,?,?)
    """, rows)
    return len(rows)


def run():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()

    # Clear existing data (all seeded tables)
    for tbl in ("reports", "districts", "users", "sensor_readings", "adopt_roads",
                "blockchain_records", "corruption_flags", "civic_scores",
                "disaster_warnings", "contractors"):
        cur.execute(f"DELETE FROM {tbl}")

    # Insert reports
    reports = generate_reports(120)
    cur.executemany("""
        INSERT INTO reports
        (hazard_type, severity, latitude, longitude, address, description,
         confidence, verify_count, reject_count, status, district, city,
         user_id, civic_points, created_at, resolved_at)
        VALUES
        (:hazard_type,:severity,:latitude,:longitude,:address,:description,
         :confidence,:verify_count,:reject_count,:status,:district,:city,
         :user_id,:civic_points,:created_at,:resolved_at)
    """, reports)
    conn.commit()

    # Insert districts
    districts = seed_districts()
    cur.executemany("""
        INSERT OR REPLACE INTO districts
        (name, city, state, road_quality_index, budget_allocated, budget_spent)
        VALUES (?,?,?,?,?,?)
    """, districts)

    # Insert sample users
    users = [
        (f"citizen_{i}", f"Citizen {i}",
         random.randint(60, 200),
         random.randint(1, 30),
         random.randint(0, 20),
         random.randint(50, 500))
        for i in range(100, 200)
    ]
    cur.executemany("""
        INSERT OR REPLACE INTO users
        (id, name, trust_score, reports_count, verified_count, civic_points)
        VALUES (?,?,?,?,?,?)
    """, users)

    conn.commit()

    n_sensors     = seed_sensor_readings(conn, reports)
    n_adopt       = seed_adopt_roads(conn)
    n_blockchain  = seed_blockchain_records(conn, len(reports))
    n_contractors = seed_contractors(conn)
    n_corruption  = seed_corruption_flags(conn)
    n_civic       = seed_civic_scores(conn)

    conn.commit()
    conn.close()

    print(f"[OK] Seeded:")
    print(f"     {len(reports):>4} reports")
    print(f"     {len(districts):>4} districts")
    print(f"     {len(users):>4} users")
    print(f"     {n_sensors:>4} sensor readings")
    print(f"     {n_adopt:>4} adopt-a-road entries")
    print(f"     {n_blockchain:>4} blockchain records")
    print(f"     {n_contractors:>4} contractors")
    print(f"     {n_corruption:>4} corruption flags")
    print(f"     {n_civic:>4} civic score entries")


if __name__ == "__main__":
    run()
