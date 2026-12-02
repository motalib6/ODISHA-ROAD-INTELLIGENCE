# Odisha Road Intelligence — Backend API

FastAPI + PyMongo backend for the **Odisha Road Intelligence** platform, providing JWT authentication with RBAC, AI camera registry, vehicle detection telemetry, traffic congestion classification & prediction, human-in-the-loop accident verification, smart route planning, simulated 108/112 emergency handoff, analytics, and real-time WebSocket streams.

> [!IMPORTANT]
> **108 / 112 Emergency Simulation Notice**: All `/api/v1/emergency/*` endpoints and WebSocket events on the `emergency` channel are **strictly simulated** (`simulated: true`). No real calls, SMS messages, or CAD dispatches are sent to Odisha 108 Ambulance or 112 Emergency Response services.

---

## Architecture Overview

```text
backend/
├── .env.example                 # Environment variable template
├── requirements.txt             # Python dependencies
├── README.md                    # This documentation
├── app/
│   ├── main.py                  # FastAPI app, CORS, lifespan, WebSocket endpoints
│   ├── core/
│   │   ├── config.py            # Pydantic Settings (.env loader)
│   │   ├── exceptions.py        # Structured JSON error handlers
│   │   ├── logging.py           # Application logging setup
│   │   └── security.py          # Bcrypt password hashing, JWT creation/verification, RBAC
│   ├── database/
│   │   ├── mongodb.py           # PyMongo client, get_db dependency, index initialization
│   │   └── seed.py              # Idempotent DEMO seed (users, cameras, traffic; zero fake accidents)
│   ├── models/
│   │   └── domain.py            # Shared enums (UserRole, CameraStatus, CongestionLevel, etc.)
│   ├── schemas/                 # Pydantic v2 request/response models
│   ├── services/                # Business logic & WebSocket event broadcasting
│   └── api/v1/                  # Versioned REST routers (/api/v1/*)
└── tests/                       # Pytest + mongomock integration test suite
```

---

## Setup & Running Locally

### 1. Prerequisites
- Python **3.11+**
- MongoDB (local instance or MongoDB Atlas URI)

### 2. Install Dependencies
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure `.env`
Copy `.env.example` to `.env` and update secrets before running:
```bash
cp .env.example .env
```
Key variables in `.env`:
- `MONGODB_URI`: MongoDB connection string (e.g., `mongodb://localhost:27017`)
- `MONGODB_DB_NAME`: Database name (default: `odisha_road_intelligence`)
- `JWT_SECRET_KEY`: **Must be replaced** with a strong random secret in non-test environments
- `CORS_ORIGINS`: Comma-separated allowed frontend origins (e.g., `http://localhost:5173`)
- `SEED_DEMO_DATA`: `true` to seed DEMO users (`admin`/`admin123`, `operator`/`operator123`) and sample Odisha corridor telemetry on startup

### 4. Start the API Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Interactive API Docs (Swagger / ReDoc)
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

---

## Running Tests

Tests use `mongomock` and FastAPI `TestClient`—no external MongoDB server is required:
```bash
cd backend
pytest -v
```

---

## API Examples (`curl`)

Set `BASE_URL="http://localhost:8000/api/v1"`.

### Health
```bash
curl -s "$BASE_URL/health"
```

### Authentication & Users
```bash
# Admin login
curl -s -X POST "$BASE_URL/auth/admin/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Operator login
curl -s -X POST "$BASE_URL/auth/operator/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"operator","password":"operator123"}'

# Generic login
curl -s -X POST "$BASE_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"operator","password":"operator123"}'

# Export token for subsequent calls
TOKEN="<your-jwt-token>"

# Current user profile
curl -s "$BASE_URL/auth/me" -H "Authorization: Bearer $TOKEN"

# Create user (Admin only)
curl -s -X POST "$BASE_URL/auth/users" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"username":"op_cuttack","full_name":"Priya D.","email":"priya@odisharoad.demo","password":"password123","role":"operator"}'
```

### Cameras
```bash
# List cameras
curl -s "$BASE_URL/cameras?status=online"

# Get single camera
curl -s "$BASE_URL/cameras/CAM-BBSR-001"

# Register camera (Admin only)
curl -s -X POST "$BASE_URL/cameras" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"camera_id":"CAM-CTC-010","name":"Link Road Cuttack","location":{"latitude":20.4625,"longitude":85.8830,"junction_name":"Link Road","corridor":"NH-16 Bhubaneswar-Cuttack","city":"Cuttack","district":"Cuttack"}}'

# Update camera config (Admin only)
curl -s -X PUT "$BASE_URL/cameras/CAM-CTC-010" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"fps":60}'

# Update camera operational status (Admin or Operator)
curl -s -X PATCH "$BASE_URL/cameras/CAM-CTC-010/status" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"maintenance","reason":"Scheduled cleaning"}'
```

### Vehicles & Occupancy
```bash
# Record vehicle detection (Admin or Operator)
curl -s -X POST "$BASE_URL/vehicles/detections" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"camera_id":"CAM-BBSR-001","junction_name":"Jayadev Vihar","corridor":"NH-16 Bhubaneswar-Cuttack","vehicle_type":"car","count":12,"confidence":0.95,"speed_kmh":38.5}'

# List detections & category counts
curl -s "$BASE_URL/vehicles/detections?camera_id=CAM-BBSR-001"
curl -s "$BASE_URL/vehicles/counts"
curl -s "$BASE_URL/vehicles/cameras/CAM-BBSR-001/stats"

# Record & list lane occupancy
curl -s -X POST "$BASE_URL/vehicles/occupancy" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"camera_id":"CAM-BBSR-001","junction_name":"Jayadev Vihar","lane_id":"L1","occupancy_percent":62.0,"queue_length_m":95.0}'
curl -s "$BASE_URL/vehicles/occupancy?camera_id=CAM-BBSR-001"
```

### Traffic & Predictions
```bash
# Record & classify traffic congestion (Admin or Operator)
curl -s -X POST "$BASE_URL/traffic/records" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"camera_id":"CAM-BBSR-001","junction_name":"Jayadev Vihar","corridor":"NH-16 Bhubaneswar-Cuttack","vehicle_count":88,"average_speed_kmh":16.5,"occupancy_percent":82.0}'

# Live traffic & junction stats
curl -s "$BASE_URL/traffic/live?congestion_level=high"
curl -s "$BASE_URL/traffic/junctions"

# Create & list congestion predictions
curl -s -X POST "$BASE_URL/traffic/predictions" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"junction_name":"Jayadev Vihar","corridor":"NH-16 Bhubaneswar-Cuttack","horizon_minutes":30,"predicted_congestion":"high","predicted_speed_kmh":18.0,"predicted_volume":105,"confidence":0.88,"factors":["evening_peak"]}'
curl -s "$BASE_URL/traffic/predictions"
```

### Accidents (AI Engine or Explicit Test Events Only)
```bash
# Create accident candidate (Admin or Operator)
curl -s -X POST "$BASE_URL/accidents" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"camera_id":"CAM-BBSR-001","source":"ai_engine","is_test_event":false,"confidence":0.94,"video_evidence_ref":"s3://odisha-evidence/clip-001.mp4","gps_location":{"latitude":20.2995,"longitude":85.8245,"address":"Jayadev Vihar NH-16"},"junction_name":"Jayadev Vihar","severity":"high"}'

# List & inspect accidents
curl -s "$BASE_URL/accidents" -H "Authorization: Bearer $TOKEN"
curl -s "$BASE_URL/accidents/INC-1234ABCD" -H "Authorization: Bearer $TOKEN"

# Verify or reject incident
curl -s -X POST "$BASE_URL/accidents/INC-1234ABCD/verify" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"notes":"Confirmed on CCTV"}'

curl -s -X POST "$BASE_URL/accidents/INC-1234ABCD/reject" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"notes":"False positive","reason":"shadow"}'
```

### Smart Routes
```bash
curl -s -X POST "$BASE_URL/routes/plan" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"origin":"Jayadev Vihar","destination":"Cuttack Badambadi","avoid_congestion":true,"vehicle_type":"car"}'

curl -s "$BASE_URL/routes" -H "Authorization: Bearer $TOKEN"
```

### Emergency Desk (Simulated 108/112)
```bash
# Prepare simulated handoff from a verified incident
curl -s -X POST "$BASE_URL/emergency/prepare" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"incident_id":"INC-1234ABCD","service_type":"108/112","priority":"critical"}'

# Dispatch simulated handoff
curl -s -X POST "$BASE_URL/emergency/dispatch" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"emergency_id":"EMG-1234ABCD","service_code":"108/112","unit_assigned":"AMB-108-BBSR-01"}'

# Update simulated status & view queue
curl -s -X PATCH "$BASE_URL/emergency/EMG-1234ABCD/status" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"resolved","notes":"Simulated desk resolved"}'

curl -s "$BASE_URL/emergency/queue" -H "Authorization: Bearer $TOKEN"
```

### Analytics
```bash
curl -s "$BASE_URL/analytics" -H "Authorization: Bearer $TOKEN"
curl -s "$BASE_URL/analytics/daily" -H "Authorization: Bearer $TOKEN"
curl -s "$BASE_URL/analytics/weekly" -H "Authorization: Bearer $TOKEN"
curl -s "$BASE_URL/analytics/incidents" -H "Authorization: Bearer $TOKEN"
curl -s "$BASE_URL/analytics/cameras" -H "Authorization: Bearer $TOKEN"
```

---

## WebSocket Guide

Real-time updates are streamed over WebSockets:
- **All channels**: `ws://localhost:8000/api/v1/ws`
- **Specific channel**: `ws://localhost:8000/api/v1/ws/{channel}` where `{channel}` is one of:
  - `vehicles` (vehicle detections & lane occupancy)
  - `traffic` (live traffic records & congestion predictions)
  - `accidents` (new AI/test accident candidates & verification/rejection updates)
  - `emergency` (simulated 108/112 handoff & status updates)
  - `all` (receives events from all channels)

### Message Format
On connect, the server sends:
```json
{
  "channel": "traffic",
  "event_type": "connection.established",
  "payload": { "status": "connected", "channel": "traffic" }
}
```
Send `"ping"` as plain text to receive `{"channel": "...", "event_type": "pong", "payload": {}}`.
