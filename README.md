# RoadWatch AI

<div align="center">

**India's Decentralised Civic Infrastructure Intelligence Platform**

> "See it. Verify it. Fix it. Before someone gets hurt."

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.x-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![Hackathon](https://img.shields.io/badge/IIT%20Madras-National%20Road%20Safety%202026-FF6B35?style=for-the-badge)](https://iitm.ac.in)

Built for the **National Road Safety Hackathon 2026 — IIT Madras** · RoadWatch Track

</div>

---

## What is RoadWatch AI?

RoadWatch AI is a full-stack civic-tech platform that transforms how India detects, verifies, and repairs road hazards. Citizens upload road photos — our AI instantly classifies the hazard, estimates severity, and pinpoints it on a live map. The community verifies reports. Authorities receive structured intelligence. And we track everything on an immutable blockchain.

**The result:** Roads get fixed faster. Accidents get prevented. Corrupt contractors get caught.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CITIZEN LAYER                                │
│  📱 Mobile Camera  ·  🎤 Voice Report  ·  📡 Vehicle Sensors       │
│  AR Hazard Overlay  ·  GPS Auto-Detect  ·  Community Verification  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  Reports / Images / Sensor Data
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      AI INTELLIGENCE LAYER                          │
│  🧠 MobileNetV3-Small CNN  ·  OpenCV Feature Extraction            │
│  Corruption Detection  ·  Material Recommendation                  │
│  Predictive Failure  ·  Fake Complaint Filter  ·  Carbon Calc      │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  Classified + Prioritised Hazards
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    VERIFICATION & TRUST LAYER                       │
│  🔗 SHA-256 Blockchain Records  ·  Community Consensus Engine      │
│  Civic Reputation Index  ·  Anti-Spam Detection                   │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  Verified + Prioritised Intelligence
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    AUTHORITY INTELLIGENCE LAYER                     │
│  🏛️ Governance Dashboard  ·  Priority Queue  ·  Budget Tracker    │
│  Contractor Accountability  ·  Digital Twin  ·  Repair Plans      │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  SLA Enforcement + Outcome Tracking
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       RESOLUTION LAYER                              │
│  ✅ Resolved Reports  ·  CO₂ Saved  ·  Accidents Prevented        │
│  Public Timeline  ·  Civic Points Awarded  ·  Media Exposure      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Features

### Core Intelligence

| Module | Professional Name | Description |
|--------|------------------|-------------|
| **AI Detection** | **AI Infrastructure Vision Engine** | PyTorch MobileNetV3-Small + OpenCV for 5-class hazard detection with confidence scoring |
| **Live Map** | **Geospatial Intelligence Hub** | Leaflet.js interactive map with live marker updates, clustering, heatmaps, blackspot zones |
| **Governance Dashboard** | **Governance Intelligence Center** | Chart.js analytics — district breakdowns, budget tracking, resolution rates, RQI gauge |
| **Citizen Reporting** | **Civic Intelligence Portal** | GPS-enabled, AI pre-classified submissions with voice input and camera integration |
| **Verification Engine** | **Community Consensus Engine** | Trust-weighted voting — 3 confirms = probable, 5 = verified |
| **Road Quality Index** | **Infrastructure Health Monitor** | Composite 0–100 score derived from hazard density, severity, and resolution rates |
| **Priority Queue** | **Emergency Triage System** | AI-prioritised queue: emergency → high → moderate → low, location-context aware |
| **Blackspot Prediction** | **Accident Risk Predictor** | Grid-based hazard density clustering → top-10 danger zones |

### Advanced AI Systems

| Module | Professional Name | Description |
|--------|------------------|-------------|
| **Digital Twin** | **City Road Digital Twin** | Virtual city model with per-district health scores, maintenance schedules, budget projections |
| **Corruption Detection** | **Governance Integrity Watchdog** | AI-flags repeat repairs, inflated costs, contractor patterns, and non-responsive authorities |
| **Predictive Failure** | **Predictive Infrastructure AI** | Forecasts road failure probability based on hazard age, traffic, monsoon exposure |
| **Material Recommendation** | **Smart Repair Material Engine** | Recommends optimal material (Porous Asphalt, PMB, Cold Mix, etc.) based on CV features |
| **Road Lifespan Calculator** | **Infrastructure Longevity Estimator** | Projects remaining road life by district using repair history and hazard density |
| **AI Repair Plan** | **Intelligent Maintenance Planner** | Generates AI-optimised city-wide repair priority queue with ROI estimates |
| **Rain Damage Prediction** | **Monsoon Impact Forecaster** | Predicts monsoon-period deterioration risk per district |
| **Night Safety Scoring** | **Low-Visibility Safety Analyst** | Scores hazard risk after dark using lighting and signage data |

### Crowdsourcing & Sensors

| Module | Professional Name | Description |
|--------|------------------|-------------|
| **Vehicle Sensor** | **Passive Vibration Crowdsourcing** | DeviceMotion API captures accelerometer data while citizens drive — auto-detects road roughness |
| **AR Hazard Overlay** | **Augmented Reality Hazard Layer** | Real-time camera overlay showing nearby verified hazards with bearing and distance |
| **Voice Reporting** | **Voice-First Report Input** | Web SpeechRecognition API (en-IN) — hands-free hazard description for safety |
| **Road Emotion Map** | **Citizen Sentiment Heatmap** | Aggregates driver frustration signals into an emotional road quality layer |

### Trust & Accountability

| Module | Professional Name | Description |
|--------|------------------|-------------|
| **Blockchain Records** | **Immutable Repair Ledger** | SHA-256 hash-chained audit trail for every report event — tamper-proof public record |
| **Fake Complaint Filter** | **Anti-Spam Intelligence** | ML heuristics detect spam, duplicate, and coordinate-spoofed reports before insertion |
| **Civic Reputation Index** | **Citizen Trust Score Engine** | Ranks citizens by report accuracy, verification participation, and resolution impact |
| **Contractor Rankings** | **Contractor Accountability Board** | Scores contractors on delay, quality, recurrence, and completion rate |
| **Emergency Corridor** | **Ambulance Route Optimizer** | Finds lowest-hazard corridor for emergency vehicles between two points in real-time |
| **Disaster Warnings** | **Infrastructure Disaster Alert** | Auto-generates flood and structural risk warnings from hazard concentration data |
| **Adopt-a-Road** | **Civic Sponsorship Platform** | Enables businesses and citizens to sponsor road segments with maintenance commitments |
| **Carbon Impact** | **CO₂ & Sustainability Tracker** | Quantifies CO₂ savings, fuel efficiency gains, and economic impact from resolved hazards |

---

## Impact Metrics

> Every resolved hazard creates real, measurable outcomes.

| Metric | How We Calculate |
|--------|-----------------|
| **Accidents prevented** | Verified high-severity hazards resolved × 0.23 accident probability factor (NHAI data) |
| **Economic savings** | Suspension damage estimator × city fleet size (₹ per month avoided) |
| **CO₂ reduced** | Fuel inefficiency pct × avg daily vehicle count × 2.31 kg CO₂/litre |
| **Civic score awarded** | 5 pts per report, 10 pts per verification, 25 pts per resolution trigger |

---

## Tech Stack

### Frontend
- HTML5, CSS3, Tailwind CSS (CDN), CSS custom properties (full design token system)
- Leaflet.js + MarkerCluster + Leaflet.heat
- Chart.js 4.x — doughnut, bar, radar charts
- Font Awesome 6, Google Fonts (Inter, Space Grotesk)
- Canvas particle network (90-node animated background)
- Glassmorphism UI with `backdrop-filter` and gradient borders
- IntersectionObserver scroll-reveal animations

### Browser APIs
- **DeviceMotion API** — passive vehicle accelerometer crowdsourcing
- **SpeechRecognition API** — voice reporting (en-IN, continuous)
- **getUserMedia** — live camera for AR overlay and photo capture
- **Geolocation API** — `watchPosition` GPS with real-time marker
- **IntersectionObserver** — animated counters and scroll-reveal

### Backend
- Python 3.10+ · Flask 3.x · Flask-CORS
- SQLite3 with live schema migrations (PRAGMA table_info + ALTER TABLE)
- SHA-256 hash chain for blockchain simulation

### AI / ML
- **PyTorch 2.x** — MobileNetV3-Small pretrained on ImageNet-1K, 5-class road-hazard classifier head
- **OpenCV** — edge density, dark ratio, waterlogging score, brightness analysis
- **torchvision** — standard MobileNetV3 transforms (256→224, ImageNet normalise)
- **PIL / NumPy** — image preprocessing
- **Haversine formula** — AR distance/bearing, alert radius filtering, route safety

---

## Installation

### Prerequisites
- Python 3.10+
- pip

### Setup

```bash
# 1. Clone / navigate to project
cd roadwatch-ai

# 2. Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Linux / Mac
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Seed the database with demo data
python seed_data.py

# 5. Start the server
python app.py
```

Open **http://localhost:5000**

---

## Pages

| URL | Page |
|-----|------|
| `/` | Landing — live statistics, platform overview |
| `/map` | Geospatial Intelligence Hub — live Leaflet map |
| `/detect` | AI Infrastructure Vision Engine — image detection |
| `/report` | Civic Intelligence Portal — citizen report form |
| `/dashboard` | Governance Intelligence Center — authority analytics |
| `/digital-twin` | City Road Digital Twin |
| `/corruption` | Governance Integrity Watchdog |
| `/sensor` | Passive Vibration Crowdsourcing |
| `/community` | Community Consensus Hub |
| `/leaderboard` | Civic Reputation Leaderboard |

---

## API Reference

### Core Reports

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/detect` | Upload image → AI classification + confidence scores |
| `POST` | `/api/report` | Submit hazard report (multipart or JSON) |
| `GET`  | `/api/reports` | List reports — filter by `type`, `status`, `severity`, `city` |
| `GET`  | `/api/reports/<id>` | Single report detail |
| `POST` | `/api/reports/<id>/verify` | Community confirm / reject |
| `POST` | `/api/reports/<id>/resolve` | Mark resolved (authority) |
| `GET`  | `/api/reports/<id>/timeline` | Full repair event timeline |
| `POST` | `/api/reports/<id>/timeline` | Add timeline event |
| `POST` | `/api/reports/<id>/forward` | Forward to authority |

### Analytics & Intelligence

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/stats` | Platform-wide statistics |
| `GET`  | `/api/districts` | District-level breakdown |
| `GET`  | `/api/heatmap` | Heatmap coordinate array |
| `GET`  | `/api/blackspots` | Top-10 hazard density clusters |
| `GET`  | `/api/budget` | City budget allocation vs spend |
| `GET`  | `/api/quality-score` | Road Quality Index (RQI) — `?city=` |
| `GET`  | `/api/priority-queue` | AI-prioritised open hazard queue |
| `GET`  | `/api/predict-damage` | Road damage prediction — `?city=` |
| `GET`  | `/api/alerts` | Proximity hazard alerts — `?lat=&lon=&radius=` |
| `GET`  | `/api/route-safety` | Route safety score — `?waypoints=[[lat,lon],...]` |

### Advanced AI Systems

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/digital-twin` | Digital twin data — `?city=` |
| `POST` | `/api/corruption/detect` | Run corruption flag scan |
| `GET`  | `/api/corruption/flags` | List all corruption flags |
| `GET`  | `/api/suspension-damage` | Vehicle damage estimator — `?city=` |
| `GET`  | `/api/emergency-corridor` | Ambulance corridor — `?lat1=&lon1=&lat2=&lon2=` |
| `GET`  | `/api/road-lifespan` | Road lifespan — `?district=&city=` |
| `POST` | `/api/material-recommendation` | AI material recommendation (JSON body) |
| `GET`  | `/api/rain-damage` | Monsoon damage prediction |
| `GET`  | `/api/night-safety` | Night-time safety scores |
| `GET`  | `/api/carbon-impact` | CO₂ & fuel savings — `?city=` |
| `GET`  | `/api/repair-plan` | AI repair priority plan — `?city=` |

### Crowdsourcing & Community

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/sensor-reading` | Submit accelerometer/vibration data |
| `GET`  | `/api/sensor-heatmap` | Sensor roughness heatmap |
| `GET`  | `/api/emotion-heatmap` | Citizen sentiment heatmap |
| `GET`  | `/api/emotion-stats` | Sentiment statistics |
| `GET`  | `/api/leaderboard` | Civic engagement leaderboard |
| `GET`  | `/api/profile` | Current user profile |
| `GET`  | `/api/civic-scores` | All citizen reputation scores |

### Trust & Accountability

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/blockchain` | Blockchain repair records — `?limit=` |
| `GET`  | `/api/blockchain/verify` | Blockchain integrity verification |
| `POST` | `/api/check-fake` | Anti-spam complaint check |
| `GET`  | `/api/contractors` | Contractor performance rankings |
| `GET`  | `/api/forwards` | Authority forward log |
| `GET`  | `/api/disaster-warnings` | Infrastructure disaster alerts |
| `GET`  | `/api/adopt-roads` | Adopt-a-Road sponsorships |
| `POST` | `/api/adopt-roads` | Register a road sponsorship |
| `GET`  | `/api/drone-scans` | Drone scan requests |
| `POST` | `/api/drone-scans` | Request a drone scan |

---

## Project Structure

```
roadwatch-ai/
├── app.py              # Flask application — 45+ API routes
├── model.py            # PyTorch CNN + OpenCV inference pipeline
├── database.py         # SQLite operations — all DB logic
├── seed_data.py        # Demo data seeder (reports, sensors, users, blockchain)
├── requirements.txt
├── README.md
├── roadwatch.db        # SQLite database (auto-created)
├── templates/
│   ├── base.html            # Layout — navbar, announcement bar, toast container
│   ├── index.html           # Landing page — particle canvas, animated counters
│   ├── detect.html          # AI Vision Engine — upload, AR overlay, voice
│   ├── map.html             # Live Leaflet map — heatmap, clustering, live refresh
│   ├── dashboard.html       # Governance center — Chart.js, KPI grid
│   ├── report.html          # Citizen portal — GPS, camera, suspension estimator
│   ├── digital_twin.html    # City digital twin visualisation
│   ├── corruption.html      # Corruption integrity watchdog
│   ├── sensor.html          # Vehicle sensor crowdsourcing
│   ├── community.html       # Community hub — leaderboard, badges
│   └── leaderboard.html     # Civic reputation rankings
├── static/
│   ├── css/main.css    # Design system — tokens, glassmorphism, animations
│   └── js/
│       ├── main.js     # Core utilities — toasts, counters, navbar, scroll-reveal
│       └── map.js      # Leaflet map — filters, live polling, heatmap, AR
├── models/             # Place trained roadwatch_cnn.pth weights here
└── uploads/            # Citizen-uploaded images (auto-created)
```

---

## AI Model

**Architecture:** `MobileNetV3-Small` (ImageNet-1K pretrained)
- Pretrained inverted-residual backbone — rich visual features without fine-tuning
- Final classifier head replaced: `Linear(1024 → 5)` for road hazard classes
- Input: 224×224 RGB | Output: 5-class softmax + OpenCV heuristic blend

**Inference pipeline:**
1. Official MobileNetV3 transforms (resize→256, center-crop→224, ImageNet normalise)
2. PyTorch forward pass → 5-class probabilities
3. OpenCV heuristics → edge density, dark ratio, waterlogging score, brightness
4. Blend: **45% model / 55% heuristic** (pretrained) → **80% / 20%** (fine-tuned)
5. Deterministic seeding from image MD5 hash (consistent results per image)

**To use fine-tuned weights:** place `roadwatch_cnn.pth` in `/models/` — loads automatically, blend shifts to 80% model.

---

## Hazard Classes

| Class | Description | Material Recommendation |
|-------|-------------|------------------------|
| `pothole` | Surface depression — vehicle damage risk | Cold Mix Asphalt |
| `speed_breaker` | Unmarked/damaged speed control structure | Dense-Graded Bituminous Macadam |
| `crack` | Surface / structural cracking | Micro-Surfacing |
| `waterlogging` | Water accumulation — hydroplaning risk | Porous Asphalt |
| `missing_signage` | Missing / damaged road signs | Retroreflective Signage |

---

## Road Quality Index Formula

```
RQI = 100 − (weighted_hazard_penalty / total_reports × 2) + resolution_bonus

  High severity report   → −8 pts
  Medium severity report → −3 pts
  Resolved report        → +5 pts (bonus)
  Range: 10 – 100
```

---

## Scalability Vision

RoadWatch AI is architected to scale from a single city demo to a national deployment:

- **Stateless Flask API** → swap SQLite for PostgreSQL, deploy behind nginx + gunicorn
- **Sensor microservice** → offload DeviceMotion ingestion to a dedicated time-series store (TimescaleDB)
- **AI inference service** → containerise PyTorch model server (TorchServe / Triton)
- **National integration** → NHAI / MoRTH open data APIs, state PWD authority webhooks
- **Mobile SDKs** → React Native + Flutter wrappers reuse same REST API
- **WhatsApp / Telegram bot** → webhook to `/api/report` + image attachment pipeline
- **Multi-language** → i18n layer for Tamil, Hindi, Telugu, Kannada, Marathi

---

## Deployment

| Platform | Config |
|----------|--------|
| **Render** | `gunicorn app:app` · Free tier · set `SECRET_KEY` env |
| **Railway** | `python app.py` · SQLite volume mount |
| **Fly.io** | Docker + SQLite · Free hobby plan |

```bash
# Production server
pip install gunicorn
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

---

## Roadmap — v2.0

- [ ] PyTorch model fine-tuned on Indian road dataset (IDD, BDD100K subset)
- [ ] Mobile app (React Native) reusing the same REST API
- [ ] PWA offline-first reporting with background sync
- [ ] WhatsApp / Telegram bot integration
- [ ] Authority OAuth login with SLA enforcement and escalation timers
- [ ] NHAI / MoRTH open data API integration
- [ ] TimescaleDB for high-throughput sensor ingestion
- [ ] Multi-language support (Tamil, Hindi, Telugu, Kannada)
- [ ] Public complaint API for third-party civic apps

---

## License

MIT — Built for educational and civic-tech purposes.

---

<div align="center">
  <i>Built with purpose for the National Road Safety Hackathon 2026, IIT Madras.</i><br>
  <i>Every line of code is a vote for safer roads.</i>
</div>
