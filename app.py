"""
RoadWatch AI — Flask Application
"""

import os
import uuid
from datetime import datetime

from flask import Flask, jsonify, render_template, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

import database as db
from model import detect_hazard, compute_gradcam

# ── App setup ─────────────────────────────────────────────────────────────────

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER   = os.path.join(os.path.dirname(__file__), "uploads")
ALLOWED_EXTS    = {"png", "jpg", "jpeg", "webp", "bmp"}
MAX_CONTENT_MB  = 16

app.config["UPLOAD_FOLDER"]    = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_MB * 1024 * 1024
app.secret_key = os.environ.get("SECRET_KEY", "roadwatch-hackathon-2026")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
db.init_db()
db.seed_contractors()
db.seed_roads()
db.seed_data_sources()


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTS


def anon_user():
    uid = request.cookies.get("rw_uid") or f"anon_{uuid.uuid4().hex[:8]}"
    return uid


# ── PWA assets at root ────────────────────────────────────────────────────────

@app.route("/service-worker.js")
def service_worker():
    return send_from_directory("static", "service-worker.js",
                               mimetype="application/javascript")


@app.route("/manifest.json")
def manifest():
    return send_from_directory("static", "manifest.json",
                               mimetype="application/manifest+json")


# ── Page Routes ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    stats = db.get_platform_stats()
    return render_template("index.html", stats=stats)


@app.route("/detect")
def detect_page():
    return render_template("detect.html")


@app.route("/map")
def map_page():
    return render_template("map.html")


@app.route("/dashboard")
def dashboard_page():
    stats    = db.get_platform_stats()
    districts = db.get_district_stats()
    score    = db.compute_road_quality_score()
    return render_template("dashboard.html", stats=stats, districts=districts, score=score)


@app.route("/report")
def report_page():
    return render_template("report.html")


@app.route("/digital-twin")
def digital_twin_page():
    return render_template("digital_twin.html")


@app.route("/corruption")
def corruption_page():
    return render_template("corruption.html")


@app.route("/sensor")
def sensor_page():
    return render_template("sensor.html")


@app.route("/sensor-analysis")
def sensor_analysis_page():
    return render_template("sensor_analysis.html")


@app.route("/community")
def community_page():
    return render_template("community.html")


# ── Static uploads ────────────────────────────────────────────────────────────

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ── API: AI Detection ─────────────────────────────────────────────────────────

@app.route("/api/detect", methods=["POST"])
def api_detect():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]
    if not file or not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type. Use JPG/PNG/WEBP."}), 400

    ext      = file.filename.rsplit(".", 1)[1].lower()
    fname    = f"{uuid.uuid4().hex}.{ext}"
    fpath    = os.path.join(app.config["UPLOAD_FOLDER"], fname)
    file.save(fpath)

    result = detect_hazard(fpath)

    if "error" in result:
        return jsonify(result), 500

    result["image_url"]  = f"/uploads/{fname}"
    result["image_path"] = fpath
    # Compute Grad-CAM heatmap (returns None if model not fine-tuned)
    gradcam_b64 = compute_gradcam(fpath)
    if gradcam_b64:
        result["gradcam_b64"] = gradcam_b64
    return jsonify(result)


# ── API: Submit Report ────────────────────────────────────────────────────────

@app.route("/api/report", methods=["POST"])
def api_submit_report():
    data = {}

    # Support both JSON and multipart form
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form.to_dict()

    required = ["hazard_type", "latitude", "longitude"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"Missing field: {field}"}), 400

    try:
        lat = float(data["latitude"])
        lon = float(data["longitude"])
    except ValueError:
        return jsonify({"error": "Invalid coordinates"}), 400

    fake_check = db.check_fake_complaint({"latitude": lat, "longitude": lon, "user_id": anon_user()})
    if fake_check["is_fake"] and fake_check["confidence"] >= 0.75:
        return jsonify({"error": "Report flagged as potential duplicate/spam", "reasons": fake_check["reasons"]}), 409

    image_path = ""
    if "image" in request.files:
        file = request.files["image"]
        if file and allowed_file(file.filename):
            ext   = file.filename.rsplit(".", 1)[1].lower()
            fname = f"{uuid.uuid4().hex}.{ext}"
            fpath = os.path.join(app.config["UPLOAD_FOLDER"], fname)
            file.save(fpath)

            # Run AI detection on uploaded image
            ai_result = detect_hazard(fpath)
            if "error" not in ai_result:
                data.setdefault("hazard_type", ai_result["hazard_type"])
                data.setdefault("severity",    ai_result["severity"])
                data["confidence"] = ai_result["confidence"] / 100.0
            image_path = fpath

    payload = {
        "hazard_type": data["hazard_type"],
        "severity":    data.get("severity", "medium"),
        "latitude":    lat,
        "longitude":   lon,
        "address":     data.get("address", ""),
        "description": data.get("description", ""),
        "image_path":  image_path,
        "confidence":  float(data.get("confidence", 0.0)),
        "district":    data.get("district", ""),
        "city":        data.get("city", ""),
        "user_id":     anon_user(),
    }

    report_id = db.insert_report(payload)
    db.add_blockchain_record(report_id, "report_submitted", {
        "hazard_type": payload["hazard_type"], "severity": payload["severity"],
        "city": payload.get("city",""), "district": payload.get("district",""),
        "confidence": payload.get("confidence", 0),
    })
    return jsonify({"success": True, "report_id": report_id}), 201


# ── API: List Reports ─────────────────────────────────────────────────────────

@app.route("/api/reports", methods=["GET"])
def api_get_reports():
    filters = {
        "hazard_type": request.args.get("type"),
        "status":      request.args.get("status"),
        "severity":    request.args.get("severity"),
        "city":        request.args.get("city"),
    }
    filters = {k: v for k, v in filters.items() if v}
    reports = db.get_all_reports(filters)
    return jsonify(reports)


@app.route("/api/reports/<int:report_id>", methods=["GET"])
def api_get_report(report_id):
    report = db.get_report_by_id(report_id)
    if not report:
        return jsonify({"error": "Not found"}), 404
    return jsonify(report)


# ── API: Verify Report ────────────────────────────────────────────────────────

@app.route("/api/reports/<int:report_id>/verify", methods=["POST"])
def api_verify_report(report_id):
    body   = request.get_json() or {}
    action = body.get("action")
    if action not in ("confirm", "reject"):
        return jsonify({"error": "action must be 'confirm' or 'reject'"}), 400

    user_id = anon_user()
    result  = db.verify_report(report_id, action, user_id)

    if "error" in result:
        return jsonify(result), 409

    # Fetch updated report
    report = db.get_report_by_id(report_id)
    return jsonify({
        "success": True,
        "new_status":    report["status"],
        "verify_count":  report["verify_count"],
        "reject_count":  report["reject_count"],
    })


# ── API: Statistics ───────────────────────────────────────────────────────────

@app.route("/api/stats", methods=["GET"])
def api_stats():
    stats = db.get_platform_stats()
    score = db.compute_road_quality_score()
    stats["road_quality_score"] = score
    return jsonify(stats)


@app.route("/api/districts", methods=["GET"])
def api_districts():
    data = db.get_district_stats()
    return jsonify(data)


@app.route("/api/heatmap", methods=["GET"])
def api_heatmap():
    data = db.get_heatmap_data()
    return jsonify(data)


@app.route("/api/budget", methods=["GET"])
def api_budget():
    conn = db.get_db()
    # District-level budget from seeded data
    rows = conn.execute("""
        SELECT city,
               SUM(budget_allocated) / 1e7 AS allocated_cr,
               SUM(budget_spent)     / 1e7 AS spent_cr
        FROM districts
        WHERE city != ''
        GROUP BY city
        ORDER BY allocated_cr DESC
    """).fetchall()
    dist_data = [dict(r) for r in rows]

    # Road-level budget summary (higher accuracy, sourced)
    road_rows = conn.execute("""
        SELECT city, road_type,
               COUNT(*) as road_count,
               SUM(budget_sanctioned) / 1e7 AS sanctioned_cr,
               SUM(budget_spent)      / 1e7 AS spent_cr,
               GROUP_CONCAT(DISTINCT budget_source) AS sources,
               GROUP_CONCAT(DISTINCT budget_confidence) AS confidence_levels,
               MAX(budget_last_updated) AS last_updated
        FROM roads
        WHERE city != ''
        GROUP BY city
        ORDER BY sanctioned_cr DESC
    """).fetchall()
    conn.close()

    road_data = []
    for r in road_rows:
        d = dict(r)
        sources = list(set(d.get("sources", "").split(","))) if d.get("sources") else []
        confs   = list(set(d.get("confidence_levels", "").split(","))) if d.get("confidence_levels") else []
        overall_conf = "HIGH" if all(c.strip() == "HIGH" for c in confs) else \
                       "MEDIUM" if "HIGH" in confs or "MEDIUM" in confs else "ESTIMATED"
        d["sources"]           = sources
        d["overall_confidence"] = overall_conf
        d["last_updated"]      = d.get("last_updated") or "Not recorded"
        road_data.append(d)

    return jsonify({
        "district_level": dist_data,
        "road_level":     road_data,
        "metadata": {
            "sources": [
                "NHAI Annual Report 2024-25",
                "MoRTH Budget Circular 2024",
                "Tamil Nadu PWD Budget 2022-24",
                "Greater Chennai Corporation Budget 2023-24",
                "District Road Fund allocations",
                "PMGSY Rural Roads Fund",
            ],
            "confidence_note": "HIGH = official government document; MEDIUM = secondary source; ESTIMATED = calculated from available data",
            "last_system_update": "Jan 2026",
        }
    })


@app.route("/api/blackspots", methods=["GET"])
def api_blackspots():
    """Return top-10 latitude/longitude clusters with highest hazard density."""
    reports = db.get_all_reports({"status": "verified"}) + db.get_all_reports({"status": "probable"})

    # Simple grid-based clustering (0.002° ≈ 200m)
    grid: dict = {}
    for r in reports:
        gk = (round(r["latitude"] / 0.002) * 0.002, round(r["longitude"] / 0.002) * 0.002)
        if gk not in grid:
            grid[gk] = {"lat": gk[0], "lon": gk[1], "count": 0, "high": 0, "types": set()}
        grid[gk]["count"] += 1
        if r["severity"] == "high":
            grid[gk]["high"] += 1
        grid[gk]["types"].add(r["hazard_type"])

    spots = sorted(grid.values(), key=lambda x: x["count"] * 2 + x["high"], reverse=True)[:10]
    for s in spots:
        s["types"] = list(s["types"])

    return jsonify(spots)


@app.route("/api/drone-scans", methods=["GET"])
def api_get_drone_scans():
    return jsonify(db.get_drone_scans())


@app.route("/api/drone-scans", methods=["POST"])
def api_request_drone_scan():
    data = request.get_json() or {}
    try:
        lat = float(data["lat"])
        lon = float(data["lon"])
    except (KeyError, ValueError):
        return jsonify({"error": "lat and lon required"}), 400
    radius = float(data.get("radius_m", 500))
    name   = data.get("name", "Citizen Scan Request")
    scan_id = db.request_drone_scan(lat, lon, radius, name, anon_user())
    return jsonify({"success": True, "scan_id": scan_id}), 201


@app.route("/api/reports/<int:report_id>/forward", methods=["POST"])
def api_forward_report(report_id):
    report = db.get_report_by_id(report_id)
    if not report:
        return jsonify({"error": "Not found"}), 404
    result = db.forward_to_authority(
        report_id, report["hazard_type"],
        report.get("district", ""), report.get("city", "")
    )
    return jsonify({"success": True, **result})


@app.route("/api/contractors", methods=["GET"])
def api_contractors():
    return jsonify(db.get_contractor_rankings())


@app.route("/api/forwards", methods=["GET"])
def api_all_forwards():
    return jsonify(db.get_all_forwards())


@app.route("/api/route-safety", methods=["GET"])
def api_route_safety():
    """
    Score a route (list of lat/lon waypoints) by how many verified/high hazards
    fall within 150 m of the path.  Returns a safety score 0–100 and nearby hazards.
    """
    import math, json as _json

    raw = request.args.get("waypoints", "")
    if not raw:
        return jsonify({"error": "waypoints param required as JSON array [[lat,lon],...]"}), 400
    try:
        waypoints = _json.loads(raw)
    except Exception:
        return jsonify({"error": "Invalid waypoints JSON"}), 400

    def point_to_segment_dist(px, py, ax, ay, bx, by):
        """Minimum distance (degrees) from point P to segment AB."""
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            return math.hypot(px - ax, py - ay)
        t = max(0, min(1, ((px - ax)*dx + (py - ay)*dy) / (dx*dx + dy*dy)))
        return math.hypot(px - ax - t*dx, py - ay - t*dy)

    THRESHOLD_DEG = 150 / 111_000   # ~150 m in degrees

    reports = db.get_all_reports({"status": "verified"}) + \
              db.get_all_reports({"status": "probable"})

    nearby = []
    for r in reports:
        rlat, rlon = r["latitude"], r["longitude"]
        for i in range(len(waypoints) - 1):
            a, b = waypoints[i], waypoints[i + 1]
            dist = point_to_segment_dist(rlat, rlon, a[0], a[1], b[0], b[1])
            if dist <= THRESHOLD_DEG:
                r["route_dist_m"] = round(dist * 111_000)
                nearby.append(r)
                break

    penalty = sum(8 if r["severity"] == "high" else 3 for r in nearby)
    score   = max(0, min(100, 100 - penalty))

    if score >= 75:
        verdict = "safe"
        advice  = "Route looks clear. No major hazards detected."
    elif score >= 50:
        verdict = "caution"
        advice  = "Some hazards on this route. Drive carefully."
    else:
        verdict = "dangerous"
        advice  = "Multiple high-severity hazards on this route. Consider an alternate path."

    return jsonify({
        "score":    score,
        "verdict":  verdict,
        "advice":   advice,
        "hazards":  nearby[:8],
        "total_hazards": len(nearby),
    })


@app.route("/api/alerts", methods=["GET"])
def api_alerts():
    """Return verified/high-severity reports within radius metres of a lat/lon."""
    try:
        lat    = float(request.args.get("lat", 0))
        lon    = float(request.args.get("lon", 0))
        radius = float(request.args.get("radius", 2000))   # metres, default 2 km
    except ValueError:
        return jsonify({"error": "Invalid coordinates"}), 400

    import math

    def haversine(lat1, lon1, lat2, lon2):
        R = 6_371_000  # Earth radius in metres
        φ1, φ2 = math.radians(lat1), math.radians(lat2)
        dφ = math.radians(lat2 - lat1)
        dλ = math.radians(lon2 - lon1)
        a = math.sin(dφ/2)**2 + math.cos(φ1)*math.cos(φ2)*math.sin(dλ/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    reports = db.get_all_reports({"status": "verified"}) + \
              db.get_all_reports({"status": "probable"}) + \
              db.get_all_reports({"severity": "high"})

    seen = set()
    nearby = []
    for r in reports:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        dist = haversine(lat, lon, r["latitude"], r["longitude"])
        if dist <= radius:
            r["distance_m"] = round(dist)
            nearby.append(r)

    nearby.sort(key=lambda x: (x["distance_m"], x["severity"] != "high"))
    return jsonify(nearby[:10])


@app.route("/api/leaderboard", methods=["GET"])
def api_leaderboard():
    limit = int(request.args.get("limit", 20))
    return jsonify(db.get_leaderboard(limit))


@app.route("/api/profile", methods=["GET"])
def api_profile():
    user_id = anon_user()
    return jsonify(db.get_user_profile(user_id))


@app.route("/leaderboard")
def leaderboard_page():
    return render_template("leaderboard.html")


@app.route("/command")
def command_page():
    stats = db.get_platform_stats()
    return render_template("command.html", stats=stats)


@app.route("/simulation")
def simulation_page():
    return render_template("simulation.html")


@app.route("/road-dna")
def road_dna_page():
    return render_template("road_dna.html")


@app.route("/blockchain")
def blockchain_page():
    return render_template("blockchain.html")


@app.route("/carbon")
def carbon_page():
    return render_template("carbon.html")


@app.route("/time-travel")
def time_travel_page():
    return render_template("time_travel.html")


@app.route("/timeline")
def timeline_page():
    return render_template("timeline.html")


@app.route("/roads")
def roads_page():
    return render_template("roads.html")


@app.route("/road/<road_id>")
def road_page(road_id):
    road    = db.get_road(road_id)
    history = db.get_road_history(road_id) if road else []
    return render_template("road.html", road=road, history=history, road_id=road_id)


@app.route("/api/priority-queue", methods=["GET"])
def api_priority_queue():
    """Returns open reports sorted by AI priority: emergency first."""
    conn = db.get_db()
    rows = conn.execute("""
        SELECT id, hazard_type, severity, priority, address, city, district,
               created_at, verify_count, confidence
        FROM reports
        WHERE status != 'resolved'
        ORDER BY
            CASE priority
                WHEN 'emergency' THEN 1
                WHEN 'high'      THEN 2
                WHEN 'moderate'  THEN 3
                ELSE 4
            END,
            CASE severity
                WHEN 'high'   THEN 1
                WHEN 'medium' THEN 2
                ELSE 3
            END,
            created_at ASC
        LIMIT 20
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/predict-damage", methods=["GET"])
def api_predict_damage():
    city = request.args.get("city")
    predictions = db.predict_road_damage(city)
    return jsonify(predictions)


@app.route("/api/quality-score", methods=["GET"])
def api_quality_score():
    city = request.args.get("city")
    score = db.compute_road_quality_score(city)
    return jsonify({"score": score, "city": city or "all"})


# ── API: Resolve report (governance sim) ─────────────────────────────────────

@app.route("/api/reports/<int:report_id>/resolve", methods=["POST"])
def api_resolve_report(report_id):
    body = request.get_json(silent=True) or {}
    note = body.get("note", "Repair completed by authority")
    conn = db.get_db()
    conn.execute(
        "UPDATE reports SET status='resolved', resolved_at=? WHERE id=?",
        (datetime.utcnow().isoformat(), report_id)
    )
    conn.commit()
    conn.close()
    db.add_timeline_event(report_id, "resolved", note, created_by="authority")
    return jsonify({"success": True, "report_id": report_id, "status": "resolved"})


@app.route("/api/reports/<int:report_id>/timeline", methods=["GET"])
def api_get_timeline(report_id):
    events = db.get_timeline(report_id)
    return jsonify(events)


@app.route("/api/reports/<int:report_id>/timeline", methods=["POST"])
def api_add_timeline_event(report_id):
    body  = request.get_json() or {}
    etype = body.get("event_type")
    if not etype:
        return jsonify({"error": "event_type required"}), 400
    db.add_timeline_event(
        report_id, etype,
        note=body.get("note", ""),
        image_path=body.get("image_path", ""),
        created_by=anon_user()
    )
    return jsonify({"success": True}), 201


# ── Feature 1: Digital Twin ───────────────────────────────────────────────────

@app.route("/api/digital-twin", methods=["GET"])
def api_digital_twin():
    city = request.args.get("city")
    return jsonify(db.get_digital_twin(city))


# ── Feature 2: AI Corruption Detection ────────────────────────────────────────

@app.route("/api/corruption/detect", methods=["POST"])
def api_detect_corruption():
    flags = db.detect_corruption()
    return jsonify({"flags": flags, "total": len(flags)})

@app.route("/api/corruption/flags", methods=["GET"])
def api_corruption_flags():
    return jsonify(db.get_corruption_flags())


# ── Feature 3: Suspension Damage Estimator ────────────────────────────────────

@app.route("/api/suspension-damage", methods=["GET"])
def api_suspension_damage():
    city = request.args.get("city")
    return jsonify(db.estimate_suspension_damage(city))


# ── Feature 5: Emergency Corridor ─────────────────────────────────────────────

_CITY_COORDS = {
    "chennai":   (13.0827, 80.2707), "madurai":   (9.9252, 78.1198),
    "mumbai":    (19.0760, 72.8777), "delhi":      (28.6139, 77.2090),
    "bangalore": (12.9716, 77.5946), "hyderabad": (17.3850, 78.4867),
    "coimbatore":(11.0168, 76.9558), "trichy":    (10.7905, 78.7047),
    "kolkata":   (22.5726, 88.3639), "pune":      (18.5204, 73.8567),
    "sivakasi":  (9.4500,  77.8000), "virudhunagar":(9.5846, 77.9597),
}

def _parse_location(text: str) -> tuple[float, float]:
    """Try lat,lon parse; fall back to city name lookup; final fallback Chennai."""
    t = text.strip()
    if "," in t:
        parts = t.split(",", 1)
        try:
            return float(parts[0]), float(parts[1])
        except ValueError:
            pass
    key = t.lower().replace(" ", "")
    for city, coords in _CITY_COORDS.items():
        if key in city or city in key:
            return coords
    return (13.0827, 80.2707)  # Chennai default

@app.route("/api/emergency-corridor", methods=["POST"])
def api_emergency_corridor_post():
    """POST version accepting {from, to, vehicle_type} text for community page."""
    import math
    data = request.get_json() or {}
    from_loc = data.get("from", "")
    to_loc   = data.get("to", "")
    if not from_loc or not to_loc:
        return jsonify({"error": "from and to locations required"}), 400

    lat1, lon1 = _parse_location(from_loc)
    lat2, lon2 = _parse_location(to_loc)

    waypoints = [[lat1, lon1], [lat2, lon2]]

    def _dist(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            return math.hypot(px - ax, py - ay)
        t = max(0, min(1, ((px-ax)*dx + (py-ay)*dy) / (dx*dx + dy*dy)))
        return math.hypot(px - ax - t*dx, py - ay - t*dy)

    THRESHOLD_DEG = 150 / 111_000
    reports = db.get_all_reports({"status": "verified"}) + db.get_all_reports({"status": "probable"})
    nearby = []
    for r in reports:
        for i in range(len(waypoints) - 1):
            a, b = waypoints[i], waypoints[i + 1]
            if _dist(r["latitude"], r["longitude"], a[0], a[1], b[0], b[1]) <= THRESHOLD_DEG:
                nearby.append(r); break

    penalty   = sum(8 if r["severity"] == "high" else 3 for r in nearby)
    score     = max(0, min(100, 100 - penalty))
    haz_level = "high" if score < 50 else ("medium" if score < 75 else "low")
    dist_km   = round(math.hypot((lat2-lat1)*111, (lon2-lon1)*95), 1)
    speed_kmh = 40 if haz_level == "high" else 60
    eta_min   = round(dist_km / speed_kmh * 60)

    return jsonify({
        "estimated_time":   f"{eta_min} min",
        "distance_km":      dist_km,
        "hazard_level":     haz_level,
        "passability":      score,
        "waypoints":        [from_loc, to_loc],
        "route_coords":     [[lat1, lon1], [lat2, lon2]],
        "corridor_safety":  {"score": score, "verdict": "safe" if score >= 75 else "caution" if score >= 50 else "dangerous", "total_hazards": len(nearby)},
        "total_hazards":    len(nearby),
        "recommendation":   "Clear corridor — proceed" if score >= 60 else "Hazards detected — use caution",
    })


@app.route("/api/emergency-corridor", methods=["GET"])
def api_emergency_corridor():
    """Return the safest route corridor between two points for emergency vehicles."""
    import math
    try:
        lat1 = float(request.args["lat1"]); lon1 = float(request.args["lon1"])
        lat2 = float(request.args["lat2"]); lon2 = float(request.args["lon2"])
    except (KeyError, ValueError):
        return jsonify({"error": "lat1 lon1 lat2 lon2 required"}), 400

    waypoints = [[lat1, lon1], [lat2, lon2]]

    def _point_to_seg_dist(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            return math.hypot(px - ax, py - ay)
        t = max(0, min(1, ((px - ax)*dx + (py - ay)*dy) / (dx*dx + dy*dy)))
        return math.hypot(px - ax - t*dx, py - ay - t*dy)

    THRESHOLD_DEG = 150 / 111_000
    reports = db.get_all_reports({"status": "verified"}) + \
              db.get_all_reports({"status": "probable"})
    nearby = []
    for r in reports:
        rlat, rlon = r["latitude"], r["longitude"]
        for i in range(len(waypoints) - 1):
            a, b = waypoints[i], waypoints[i + 1]
            if _point_to_seg_dist(rlat, rlon, a[0], a[1], b[0], b[1]) <= THRESHOLD_DEG:
                nearby.append(r); break

    penalty = sum(8 if r["severity"] == "high" else 3 for r in nearby)
    score   = max(0, min(100, 100 - penalty))
    verdict = "safe" if score >= 75 else ("caution" if score >= 50 else "dangerous")
    safety  = {"score": score, "verdict": verdict, "total_hazards": len(nearby)}

    return jsonify({
        "from": [lat1, lon1], "to": [lat2, lon2],
        "corridor_safety": safety,
        "recommendation": "Use this corridor — least damaged route" if score >= 60
                          else "High hazard route — notify traffic control",
        "alert_type": "ambulance_corridor",
    })


# ── Feature 6: Blockchain Records ─────────────────────────────────────────────

@app.route("/api/blockchain", methods=["GET"])
def api_blockchain_records():
    return jsonify(db.get_blockchain_records(int(request.args.get("limit", 20))))

@app.route("/api/blockchain/verify", methods=["GET"])
def api_blockchain_verify():
    return jsonify(db.verify_blockchain())


# ── Feature 7: Road Lifespan Calculator ───────────────────────────────────────

@app.route("/api/road-lifespan", methods=["GET"])
def api_road_lifespan():
    district = request.args.get("district", "")
    city     = request.args.get("city", "")
    if district and city:
        return jsonify(db.estimate_road_lifespan(district, city))
    # No params → return summary for all seeded districts
    conn = db.get_db()
    rows = conn.execute("SELECT DISTINCT name, city FROM districts WHERE name != '' AND city != ''").fetchall()
    conn.close()
    estimates = [db.estimate_road_lifespan(r["name"], r["city"]) for r in rows]
    return jsonify({"districts": estimates})


# ── Feature 8: Material Recommendation ────────────────────────────────────────

@app.route("/api/material-recommendation", methods=["POST"])
def api_material_rec():
    body = request.get_json() or {}
    cv   = body.get("cv_features", {})
    ht   = body.get("hazard_type", "pothole")
    return jsonify(db.recommend_material(cv, ht))


# ── Feature 9: Vehicle Sensor Crowdsourcing ────────────────────────────────────

@app.route("/api/sensor-reading", methods=["POST"])
def api_submit_sensor():
    data = request.get_json() or {}
    try:
        data["latitude"]  = float(data["latitude"])
        data["longitude"] = float(data["longitude"])
    except (KeyError, ValueError):
        return jsonify({"error": "latitude and longitude required"}), 400
    data["user_id"] = anon_user()
    rid = db.submit_sensor_reading(data)
    return jsonify({"success": True, "id": rid}), 201

@app.route("/api/sensor-heatmap", methods=["GET"])
def api_sensor_heatmap():
    return jsonify(db.get_sensor_heatmap())


@app.route("/api/sensor-dataset", methods=["GET"])
def api_sensor_dataset():
    """Returns downsampled IMU+GPS points and anomaly reports from sensor imports."""
    source = request.args.get("source", "all")
    conn = db.get_db()
    cur  = conn.cursor()

    # Sensor readings (downsampled IMU path)
    if source == "all":
        cur.execute("""
            SELECT user_id as source, latitude, longitude, vibration,
                   accel_x, accel_y, accel_z, speed_kmh, roughness, created_at
            FROM sensor_readings WHERE user_id LIKE 'sensor_%'
            ORDER BY id
        """)
    else:
        cur.execute("""
            SELECT user_id as source, latitude, longitude, vibration,
                   accel_x, accel_y, accel_z, speed_kmh, roughness, created_at
            FROM sensor_readings WHERE user_id=?
            ORDER BY id
        """, (source,))
    readings = [dict(r) for r in cur.fetchall()]

    # Labeled anomaly reports from sensor import
    cur.execute("""
        SELECT id, hazard_type, severity, latitude, longitude,
               description, confidence, user_id as source, created_at
        FROM reports WHERE user_id LIKE 'sensor_%'
        ORDER BY id
    """)
    anomalies = [dict(r) for r in cur.fetchall()]

    # Stats per source
    cur.execute("""
        SELECT user_id as source,
               COUNT(*) as total,
               AVG(roughness) as avg_roughness,
               MAX(roughness) as max_roughness,
               AVG(speed_kmh) as avg_speed
        FROM sensor_readings WHERE user_id LIKE 'sensor_%'
        GROUP BY user_id
    """)
    source_stats = [dict(r) for r in cur.fetchall()]

    conn.close()
    return jsonify({
        "readings":     readings,
        "anomalies":    anomalies,
        "source_stats": source_stats,
        "total_readings": len(readings),
        "total_anomalies": len(anomalies),
    })


# ── Sensor AI: live prediction ───────────────────────────────────────────────

import pickle as _pkl
import numpy as _np
import json as _json

_SENSOR_MODEL      = None
_SENSOR_MODEL_META = None
_SENSOR_MODEL_PATH = os.path.join(os.path.dirname(__file__), "sensor_model.pkl")
_SENSOR_META_PATH  = os.path.join(os.path.dirname(__file__), "sensor_model_meta.json")

def _load_sensor_model():
    global _SENSOR_MODEL, _SENSOR_MODEL_META
    if _SENSOR_MODEL is None and os.path.exists(_SENSOR_MODEL_PATH):
        with open(_SENSOR_MODEL_PATH, "rb") as f:
            _SENSOR_MODEL = _pkl.load(f)
        with open(_SENSOR_META_PATH) as f:
            _SENSOR_MODEL_META = _json.load(f)
    return _SENSOR_MODEL, _SENSOR_MODEL_META


@app.route("/api/sensor-predict", methods=["POST"])
def api_sensor_predict():
    """
    Accepts a JSON window of IMU samples and returns predicted anomaly class.

    Body (all arrays of equal length, min 20 samples):
      accel_x, accel_y, accel_z  — m/s²
      gyro_x, gyro_y, gyro_z     — rad/s
      speed_kmh                  — km/h scalar

    Returns:
      class: no_anomaly | pothole | speed_breaker | crack
      confidence: 0.0–1.0
      probabilities: { class: prob, ... }
    """
    model, meta = _load_sensor_model()
    if model is None:
        return jsonify({"error": "Sensor model not loaded. Run train_sensor_model.py first."}), 503

    data = request.get_json() or {}
    try:
        ax = _np.array(data["accel_x"], dtype=float)
        ay = _np.array(data["accel_y"], dtype=float)
        az = _np.array(data["accel_z"], dtype=float)
        gx = _np.array(data.get("gyro_x", [0] * len(ax)), dtype=float)
        gy = _np.array(data.get("gyro_y", [0] * len(ax)), dtype=float)
        gz = _np.array(data.get("gyro_z", [0] * len(ax)), dtype=float)
        speed = float(data.get("speed_kmh", 30.0))
    except (KeyError, ValueError, TypeError) as e:
        return jsonify({"error": f"Invalid input: {e}"}), 400

    if len(ax) < 5:
        return jsonify({"error": "Need at least 5 samples"}), 400

    mag  = _np.sqrt(ax**2 + ay**2 + az**2)
    feat = _np.array([[
        ax.mean(), ax.std(), ax.max(),
        ay.mean(), ay.std(), ay.max(),
        az.mean(), az.std(), az.max(),
        gx.mean(), gx.std(),
        gy.mean(), gy.std(),
        gz.mean(), gz.std(),
        mag.mean(), mag.max(),
        speed,
    ]])

    pred  = int(model.predict(feat)[0])
    proba = model.predict_proba(feat)[0]
    names = meta["class_names"]

    return jsonify({
        "class":         names[pred],
        "class_id":      pred,
        "confidence":    round(float(proba[pred]), 4),
        "probabilities": {names[i]: round(float(p), 4) for i, p in enumerate(proba)},
        "model_accuracy": meta.get("accuracy"),
    })


@app.route("/api/sensor-model-info", methods=["GET"])
def api_sensor_model_info():
    _, meta = _load_sensor_model()
    if meta is None:
        return jsonify({"loaded": False}), 404
    return jsonify({"loaded": True, **meta})


# ── Feature 10: Road Emotion Map ──────────────────────────────────────────────

@app.route("/api/emotion-heatmap", methods=["GET"])
def api_emotion_heatmap():
    return jsonify(db.get_road_emotion_heatmap())

@app.route("/api/emotion-stats", methods=["GET"])
def api_emotion_stats():
    return jsonify(db.get_emotion_stats())


# ── Feature 11: Rain Damage Prediction ────────────────────────────────────────

@app.route("/api/rain-damage", methods=["GET"])
def api_rain_damage():
    return jsonify(db.predict_rain_damage())


# ── Feature 13: Night Safety ──────────────────────────────────────────────────

@app.route("/api/night-safety", methods=["GET"])
def api_night_safety():
    return jsonify(db.get_night_safety_scores())


# ── Feature 14: Carbon Impact ─────────────────────────────────────────────────

@app.route("/api/carbon-impact", methods=["GET"])
def api_carbon_impact():
    city = request.args.get("city")
    return jsonify(db.compute_carbon_impact(city))


# ── Feature 15: AI Repair Plan ────────────────────────────────────────────────

@app.route("/api/repair-plan", methods=["GET"])
def api_repair_plan():
    city = request.args.get("city")
    return jsonify(db.generate_repair_plan(city))


# ── Feature 17: Adopt-a-Road ──────────────────────────────────────────────────

@app.route("/api/adopt-roads", methods=["GET"])
def api_get_adopt_roads():
    return jsonify(db.get_adopt_roads())

@app.route("/api/adopt-roads", methods=["POST"])
def api_adopt_road():
    data = request.get_json() or {}
    if not data.get("sponsor") and data.get("adopter_name"):
        data["sponsor"] = data["adopter_name"]
    if not data.get("sponsor") or not data.get("road_name"):
        return jsonify({"error": "sponsor and road_name required"}), 400
    rid = db.add_adopt_road(data)
    return jsonify({"success": True, "id": rid}), 201


# ── Feature 18: Disaster Warnings ─────────────────────────────────────────────

@app.route("/api/disaster-warnings", methods=["GET"])
def api_disaster_warnings():
    db.generate_disaster_warnings()   # regenerate on each call
    return jsonify(db.get_disaster_warnings())


# ── Feature 19: Fake Complaint Detection ──────────────────────────────────────

@app.route("/api/check-fake", methods=["POST"])
def api_check_fake():
    data = request.get_json() or {}
    try:
        data["latitude"]  = float(data.get("latitude", 0))
        data["longitude"] = float(data.get("longitude", 0))
    except ValueError:
        pass
    data["user_id"] = anon_user()
    return jsonify(db.check_fake_complaint(data))


# ── Roads API ─────────────────────────────────────────────────────────────────

@app.route("/api/road-info", methods=["GET"])
def api_road_info():
    try:
        lat = float(request.args.get("lat", ""))
        lon = float(request.args.get("lon", ""))
    except (TypeError, ValueError):
        return jsonify({"error": "lat and lon query params required"}), 400
    road = db.get_nearest_road_info(lat, lon)
    if not road:
        return jsonify({"error": "No roads in database"}), 404
    return jsonify(road)


@app.route("/api/roads", methods=["GET"])
def api_roads():
    road_type = request.args.get("type")
    city      = request.args.get("city")
    search    = request.args.get("search")
    return jsonify(db.get_roads(road_type, city, search))


@app.route("/api/roads/<road_id>", methods=["GET"])
def api_road_detail(road_id):
    road = db.get_road(road_id)
    if not road:
        return jsonify({"error": "Road not found"}), 404
    history = db.get_road_history(road_id)
    return jsonify({**road, "history": history})


@app.route("/api/route-complaint", methods=["POST"])
def api_route_complaint():
    data      = request.get_json() or {}
    road_type = data.get("road_type", "Urban")
    country   = data.get("country", "India")
    return jsonify(db.route_complaint(road_type, country))


@app.route("/api/road-chat", methods=["POST"])
def api_road_chat():
    data    = request.get_json() or {}
    query   = data.get("query", "").strip()
    road_id = data.get("road_id", "")
    if not query:
        return jsonify({"error": "query required"}), 400
    answer = db.road_chat(query, road_id)
    # Surface draft payloads as structured JSON rather than raw string
    if answer.startswith("__DRAFT__:"):
        import json as _json
        try:
            draft = _json.loads(answer[len("__DRAFT__:"):])
            return jsonify({"answer": answer, "draft": draft, "road_id": road_id})
        except Exception:
            pass
    return jsonify({"answer": answer, "road_id": road_id})


@app.route("/api/draft-complaint", methods=["POST"])
def api_draft_complaint():
    data    = request.get_json() or {}
    text    = data.get("text", "").strip()
    road_id = data.get("road_id", "")
    if not text:
        return jsonify({"error": "text required"}), 400
    draft = db.draft_complaint(text, road_id)
    return jsonify(draft)


# ── Tier 4: Governance ────────────────────────────────────────────────────────

@app.route("/governance")
def governance_page():
    return render_template("governance.html")


@app.route("/api/engineer-dashboard", methods=["GET"])
def api_engineer_dashboard():
    return jsonify(db.get_engineer_dashboard())


@app.route("/api/sla", methods=["GET"])
def api_sla():
    limit = int(request.args.get("limit", 50))
    return jsonify(db.get_sla_status(limit))


@app.route("/api/contractor-accountability", methods=["GET"])
def api_contractor_accountability():
    return jsonify(db.get_contractor_accountability())


@app.route("/api/repeat-failures", methods=["GET"])
def api_repeat_failures():
    return jsonify(db.get_repeat_failures())


# ── Tier 5: Data Integration ──────────────────────────────────────────────────

@app.route("/api/roads/geojson", methods=["GET"])
def api_roads_geojson():
    road_type = request.args.get("type")
    return jsonify(db.get_roads_geojson(road_type))


@app.route("/api/maintenance-schedule", methods=["GET"])
def api_maintenance_schedule():
    return jsonify(db.get_maintenance_schedule())


@app.route("/api/data-sources", methods=["GET"])
def api_data_sources():
    return jsonify(db.get_data_sources())


@app.route("/data-sources")
def data_sources_page():
    return render_template("data_sources.html")


# ── Feature 20: Civic Reputation Index ────────────────────────────────────────

@app.route("/api/civic-scores", methods=["GET"])
def api_civic_scores():
    return jsonify(db.compute_civic_scores())


# ── Surface Type Classifier ──────────────────────────────────────────────────

_SURFACE_MODEL      = None
_SURFACE_MODEL_META = None
_SURFACE_MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "surface_model.pth")
_SURFACE_META_PATH  = os.path.join(os.path.dirname(__file__), "models", "surface_model_meta.json")

def _load_surface_model():
    global _SURFACE_MODEL, _SURFACE_MODEL_META
    if _SURFACE_MODEL is None and os.path.exists(_SURFACE_MODEL_PATH):
        try:
            import torch
            from surface_model import SurfaceCNN, SURFACE_CLASSES
            m = SurfaceCNN()
            m.load_state_dict(torch.load(_SURFACE_MODEL_PATH, map_location="cpu"))
            m.eval()
            _SURFACE_MODEL = m
            if os.path.exists(_SURFACE_META_PATH):
                with open(_SURFACE_META_PATH) as f:
                    _SURFACE_MODEL_META = _json.load(f)
        except Exception as e:
            app.logger.warning(f"Surface model load failed: {e}")
    return _SURFACE_MODEL, _SURFACE_MODEL_META


@app.route("/api/surface-type", methods=["POST"])
def api_surface_type():
    """
    Classifies road surface type from an IMU window.

    Body (arrays of equal length):
      accel_x, accel_y, accel_z  — m/s²
      gyro_x, gyro_y, gyro_z     — rad/s (optional)
      speed_kmh                  — km/h scalar (optional, default 30)

    Returns:
      surface_type : asphalt | cobblestone | unpaved
      confidence   : 0.0–1.0
      probabilities: { surface_type: prob }
      model_used   : surface_cnn | heuristic
    """
    data = request.get_json() or {}
    try:
        ax = _np.array(data["accel_x"], dtype=float)
        ay = _np.array(data["accel_y"], dtype=float)
        az = _np.array(data["accel_z"], dtype=float)
        gx = _np.array(data.get("gyro_x", [0.0] * len(ax)), dtype=float)
        gy = _np.array(data.get("gyro_y", [0.0] * len(ax)), dtype=float)
        gz = _np.array(data.get("gyro_z", [0.0] * len(ax)), dtype=float)
        speed = float(data.get("speed_kmh", 30.0))
    except (KeyError, ValueError, TypeError) as e:
        return jsonify({"error": f"Invalid input: {e}"}), 400

    model, meta = _load_surface_model()

    if model is not None:
        import torch
        from surface_model import SURFACE_CLASSES
        WINDOW = meta.get("window_size", 300) if meta else 300
        # Build (7, WINDOW) tensor — pad or trim
        arr = _np.stack([ax, ay, az, gx, gy, gz, speed * _np.ones(len(ax))], axis=0).astype(_np.float32)
        if arr.shape[1] < WINDOW:
            pad = _np.zeros((7, WINDOW - arr.shape[1]), dtype=_np.float32)
            arr = _np.concatenate([arr, pad], axis=1)
        arr = arr[:, :WINDOW]
        # Normalize
        mu    = arr.mean(axis=1, keepdims=True)
        sigma = arr.std(axis=1, keepdims=True) + 1e-8
        arr   = (arr - mu) / sigma
        x     = torch.tensor(arr[None], dtype=torch.float32)
        with torch.no_grad():
            logits = model(x)[0]
            probs  = torch.softmax(logits, dim=0).numpy()
        idx   = int(probs.argmax())
        names = SURFACE_CLASSES
        return jsonify({
            "surface_type":  names[idx],
            "confidence":    round(float(probs[idx]), 4),
            "probabilities": {names[i]: round(float(p), 4) for i, p in enumerate(probs)},
            "model_used":    "surface_cnn",
            "model_accuracy": meta.get("best_val_acc") if meta else None,
        })

    # Fallback: heuristic
    from surface_model import heuristic_surface, SURFACE_META
    surface, conf, probs = heuristic_surface(ax, ay, az, speed)
    return jsonify({
        "surface_type":  surface,
        "confidence":    conf,
        "probabilities": probs,
        "model_used":    "heuristic",
        "meta":          SURFACE_META[surface],
    })


@app.route("/api/surface-model-info", methods=["GET"])
def api_surface_model_info():
    _, meta = _load_surface_model()
    from surface_model import SURFACE_CLASSES, SURFACE_META
    if meta is None:
        return jsonify({
            "loaded": False,
            "fallback": "heuristic",
            "class_names": SURFACE_CLASSES,
            "surface_meta": SURFACE_META,
        })
    return jsonify({"loaded": True, **meta, "surface_meta": SURFACE_META})


# ── Satellite Road Extraction ─────────────────────────────────────────────────

@app.route("/satellite")
def satellite_page():
    return render_template("satellite.html")


@app.route("/api/satellite-extract", methods=["POST"])
def api_satellite_extract():
    """
    Runs DeepLabV3+ road extraction on an uploaded satellite image.
    Returns base64-encoded road mask overlay if model is available,
    otherwise returns a demo response with heuristic road density.
    """
    import base64, io as _io
    from PIL import Image as _PILImage

    if "image" not in request.files:
        return jsonify({"error": "No image file"}), 400
    f = request.files["image"]
    if not allowed_file(f.filename):
        return jsonify({"error": "Invalid file type"}), 400

    img_bytes = f.read()
    img = _PILImage.open(_io.BytesIO(img_bytes)).convert("RGB")
    W, H = img.size
    img_resized = img.resize((512, 512))

    onnx_path = os.path.join(os.path.dirname(__file__), "models", "deeplabv3_roads.onnx")

    if os.path.exists(onnx_path):
        try:
            import onnxruntime as ort
            sess   = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
            inp    = _np.array(img_resized, dtype=_np.float32) / 255.0
            mean   = _np.array([0.485, 0.456, 0.406], dtype=_np.float32)
            std    = _np.array([0.229, 0.224, 0.225], dtype=_np.float32)
            inp    = ((inp - mean) / std).transpose(2, 0, 1)[None]
            out    = sess.run(None, {sess.get_inputs()[0].name: inp})[0]
            mask   = (out[0, 1] > out[0, 0]).astype(_np.uint8) * 255
            mask_img = _PILImage.fromarray(mask).resize((W, H))
            buf = _io.BytesIO()
            mask_img.save(buf, format="PNG")
            mask_b64 = base64.b64encode(buf.getvalue()).decode()
            road_pct  = round(float((mask == 255).mean()) * 100, 1)
            return jsonify({
                "mask_b64":    mask_b64,
                "road_pct":    road_pct,
                "model_used":  "deeplabv3_onnx",
                "width": W, "height": H,
            })
        except Exception as e:
            app.logger.warning(f"ONNX road extraction failed: {e}")

    # Heuristic fallback — estimate road density from grey pixel ratio
    img_arr   = _np.array(img_resized.convert("L"), dtype=_np.float32)
    grey_mask = ((img_arr > 80) & (img_arr < 180)).astype(_np.uint8) * 255
    road_pct  = round(float((grey_mask > 0).mean()) * 100, 1)
    mask_img  = _PILImage.fromarray(grey_mask).resize((W, H))
    buf = _io.BytesIO()
    mask_img.save(buf, format="PNG")
    mask_b64 = base64.b64encode(buf.getvalue()).decode()
    return jsonify({
        "mask_b64":   mask_b64,
        "road_pct":   road_pct,
        "model_used": "heuristic_grey",
        "note":       "Upload models/deeplabv3_roads.onnx for DeepLabV3+ inference",
        "width": W, "height": H,
    })


# ── Global AI Assistant ───────────────────────────────────────────────────────

@app.route("/api/assistant", methods=["POST"])
def api_assistant():
    data  = request.get_json() or {}
    query = data.get("query", "").strip()
    page  = data.get("page", "/")
    if not query:
        return jsonify({"error": "query required"}), 400
    answer, suggestions = db.platform_assistant(query, page)
    return jsonify({"answer": answer, "suggestions": suggestions})


# ── Run ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
