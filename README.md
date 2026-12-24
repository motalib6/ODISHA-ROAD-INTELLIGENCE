# ODISHA ROAD INTELLIGENCE — AI-Powered Intelligent Traffic Management, Accident Detection & Emergency Response

**Code Relay 5.0 · IIT Bhubaneswar · Web2 Track — AI for Bharat**

> **Live demo (free, public):**
> **Explainer video — English (2 min 56 s):** https://drive.google.com/file/d/1NNiGRBLsjCH3PPg6gQcO8BWMgxljAncy/view?usp=drivesdk
>
> **Explainer video — Hindi, female voice (3 min 14 s):** https://drive.google.com/file/d/1dh0FiLzHO9PSoaUMfztMTx1OCN_dS_ed/view?usp=drivesdk
>
> **Related repo (SMARTFLOW ODISHA — GEC Hackathon 2026 PS-03):** https://github.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management

## The problem

In the last 3 years, **18,364 lives were lost on Odisha's roads — around 17 every single day**. Congestion wastes hours, accidents are detected late, and emergency help often arrives after the golden hour. Odisha Road Intelligence is built to change that, starting with a pilot in **Bhubaneswar**.

## The solution

An AI-powered command-centre platform for traffic police and emergency operators:

1. **Real-Time Traffic Monitoring** — CCTV feeds analysed live (YOLOv8 + ByteTrack) for vehicles, congestion and incidents.
2. **Traffic Congestion Prediction** — LSTM + graph model forecasts traffic 15 / 30 / 60 minutes ahead (e.g. Rasulgarh Flyover at 8 km/h).
3. **AI Accident Detection** — accident candidates flagged with confidence (e.g. incident `#ACC-2025-0842`, NH-16 Khandagiri Flyover, CAM-BBSR-042, 94.6%).
4. **Smart Alternative Route Suggestions** — fastest detour + green corridor for ambulances (Route B: Master Canteen → Patia/KIIT, 15.8 km / 22 min).
5. **Emergency Alert & Response Coordination** — **human verification first**, then simulated 108/112 handoff, Unit #14 ambulance (ETA 4 min), AIIMS bed-ready.
6. **Smart Traffic Dashboard** — 9 screens: Overview, Live Monitoring, Camera Network, Congestion Prediction, Accident Detection, Route Planner, Emergency Desk, Analytics, Settings.

> **Safety rule:** no emergency call goes out on AI alone. Every accident candidate is verified by a human operator before any 108/112 dispatch. All emergency endpoints are **simulated** (`simulated: true`) — no real calls, SMS or CAD dispatches are sent.

## Screenshots

UI matches the Stitch Project 1 design "Odisha Road Intelligence System" (dark navy `#081321`, cyan `#12B8D5`, teal `#13B8A6`). Screenshots below are print renders of the design preview (light theme, top of each screen) — all data is **DEMO SIMULATION**, no live CCTV.

### 01 — Intelligent Traffic Overview
![01 Overview](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/01-overview.png)

### 02 — Live Traffic Monitoring
![02 Live Monitoring](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/02-live-monitoring.png)

### 03 — AI Camera Network
![03 Camera Network](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/03-camera-network.png)

### 04 — Traffic Intelligence & Congestion Prediction
![04 Congestion Prediction](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/04-congestion-prediction.png)

### 05 — AI Accident Detection & Verification
![05 Accident Detection](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/05-accident-detection.png)

### 05b — After Verify & Dispatch (Unit #14 en route, Emergency Desk view)
![05b Accident Dispatched](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/05b-accident-dispatched.png)

### 06 — Smart Route Planner
![06 Route Planner](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/06-route-planner.png)

### 07 — Emergency Response Desk
![07 Emergency Desk](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/07-emergency-desk.png)

### 08 — Analytics & Reports
![08 Analytics](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/08-analytics.png)

### 09 — Settings & Administration
![09 Settings](https://raw.githubusercontent.com/motalib6/-motalib-code-Smart-City-Adaptive-Traffic-Emergency-Vehicle-Management/main/screenshots/09-settings.png)

## Architecture — free deployment

```mermaid
flowchart TB
    Users["Users / Judges<br/>Browser · Laptop · Mobile"]
    Vercel["Frontend — Vercel (free)<br/>React 18 + Vite + Tailwind<br/>Leaflet · Recharts · React Router"]
    Render["Backend — Render (free)<br/>FastAPI + Python<br/>REST /api/v1 + WebSocket"]
    Atlas["Database — MongoDB Atlas (free)<br/>users · cameras · traffic<br/>accidents · routes · emergency"]
    OSRM["Maps & Routing<br/>OpenStreetMap + Leaflet<br/>OSRM public demo server"]
    YOLO["AI pipeline<br/>YOLOv8n + OpenCV<br/>ByteTrack · LSTM + GNN"]

    Users --> Vercel
    Vercel --> Render
    Render --> Atlas
    Render --> OSRM
    Render --> YOLO
    Vercel --> OSRM
```

| Component | Platform | Use |
|---|---|---|
| React frontend | Vercel | Website hosting (Hobby, free) |
| FastAPI backend | Render | API hosting (Free tier) |
| Database | MongoDB Atlas | Users, traffic, accidents, routes (Free cluster) |
| Map | OpenStreetMap + Leaflet | Interactive map |
| Routing | OSRM public demo server | Road routes |
| Source code | GitHub | Connect deployments |

## Working flow — how an incident moves through the system

```mermaid
flowchart LR
    CCTV["CCTV cameras<br/>190 nodes, Bhubaneswar"] --> YOLO["YOLOv8 + ByteTrack<br/>vehicle detection"]
    YOLO --> Traffic["Congestion classification<br/>& prediction<br/>LSTM + GNN, T+15/30/60"]
    YOLO --> Accident["Accident candidate<br/>confidence + video evidence"]
    Accident --> Human{"Human operator<br/>verifies?"}
    Human -- "Reject (false positive)" --> Log["Logged + audited"]
    Human -- "Verify" --> Dispatch["Simulated 108/112 handoff<br/>Unit #14 · ETA 4 min"]
    Dispatch --> Corridor["Green corridor +<br/>smart route (Route B)"]
    Corridor --> Desk["Emergency Desk<br/>AIIMS bed-ready · 3.4 min SLA"]
    Traffic --> Desk
    Desk --> Analytics["Analytics & audit ledger"]
```

**Demo incident, end to end:** CAM-BBSR-042 flags `#ACC-2025-0842` on NH-16 Khandagiri Flyover at 94.6% confidence → operator verifies → CAD package sent → 108 ambulance Unit #14 en route (ETA 4 min) → green wave cleared to AIIMS Bhubaneswar → VMS diversion live → audit ledger records the whole chain.

## Project structure

```
ODISHA-ROAD-INTELLIGENCE/
├── frontend/                 # React 18 + Vite + Tailwind (v4.2.0)
│   ├── src/
│   │   ├── pages/            # 9 screens: Overview, LiveTraffic, CameraNetwork,
│   │   │                     # TrafficIntelligence, AccidentDetection, RoutePlanner,
│   │   │                     # EmergencyDesk, AnalyticsReports, Settings
│   │   ├── components/ layouts/ context/ hooks/ services/ data/ assets/ styles/
│   │   ├── App.jsx  main.jsx
│   ├── package.json  vite.config.js  tailwind.config.js
│   └── .env.example          # VITE_API_BASE_URL=http://localhost:8000/api/v1
├── backend/                  # FastAPI + PyMongo (see backend/README.md)
│   ├── app/
│   │   ├── main.py           # FastAPI app, CORS, lifespan, WebSocket endpoints
│   │   ├── core/             # config, security (JWT + RBAC), logging, exceptions
│   │   ├── database/         # PyMongo client, indexes, DEMO seed
│   │   ├── models/ schemas/ services/  # domain enums, Pydantic v2, business logic
│   │   └── api/v1/           # REST routers: auth, cameras, vehicles, traffic,
│   │                         # accidents, routes, emergency, analytics
│   ├── requirements.txt  .env.example  tests/   # pytest + mongomock
├── screens/                  # Design source: 9 screens + official logo
├── yolov8n.pt                # YOLOv8 nano weights
└── .gitignore                # .env, node_modules/, dist/, venv/, __pycache__/
```

## Tech stack

| Layer | Stack |
|---|---|
| Frontend | React 18.3, Vite, Tailwind CSS 3.4, React Router 6, Axios, Leaflet 1.9, Recharts, Lucide icons |
| Backend | FastAPI, Uvicorn, Pydantic v2, PyMongo, python-jose (JWT), passlib/bcrypt |
| AI | Ultralytics YOLOv8n, OpenCV (headless), ByteTrack (`lapx`), NumPy, pandas, scikit-learn |
| Database | MongoDB (Atlas free cluster in production) |
| Realtime | WebSocket channels: `vehicles`, `traffic`, `accidents`, `emergency`, `all` |

## Run locally

```bash
# Backend — Python 3.11+
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env          # set MONGODB_URI, JWT_SECRET_KEY, CORS_ORIGINS
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# Swagger UI: http://localhost:8000/docs

# Frontend — Node
cd frontend
npm install
cp .env.example .env          # VITE_API_BASE_URL=http://localhost:8000/api/v1
npm run dev                   # http://localhost:5173
npm run build                 # production build -> dist/
```

Demo login (seeded when `SEED_DEMO_DATA=true`): `admin` / `admin123`, `operator` / `operator123`. Tests: `cd backend && pytest -v` (uses `mongomock`, no MongoDB server needed).

Full API reference with `curl` examples and the WebSocket guide: [`backend/README.md`](backend/README.md).

## Deploy free (Vercel + Render + Atlas)

1. **MongoDB Atlas** — free account → free cluster → database user (strong password) → Network Access allows the backend (0.0.0.0/0 for a prototype, protected by a strong password + least-privilege user) → copy the Python connection string.
2. **Render backend** — New → Web Service → this repo → Root Directory `backend` → Python, Free instance → Build `pip install -r requirements-render.txt` (light build — full `requirements.txt` pulls ultralytics/torch/opencv and fails/times out on Render free tier) → Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT` → set env vars from `backend/.env.example` (`MONGODB_URI`, `MONGODB_DB_NAME`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, `SEED_DEMO_DATA`) → test `/health` and `/docs`.
3. **Vercel frontend** — Import this repo → Root Directory `frontend` → Framework Vite → Build `npm run build`, Output `dist` → env var `VITE_API_BASE_URL=https://YOUR-BACKEND.onrender.com` → deploy → add the Vercel domain to backend `CORS_ORIGINS` and redeploy the backend.
4. **Verify on the public URL** — login, dashboard, cameras, traffic intelligence, accident verify/reject, route planner, emergency desk, WebSocket updates, MongoDB persistence after a backend restart. Confirm DEMO data is visibly labelled.

### Free-tier limitations (honest)

| Feature | What to expect |
|---|---|
| Dashboard, login, routes, demo | Suitable |
| Render free | Sleeps after 15 min idle, ~1 min to wake; filesystem is temporary — don't store uploaded videos there |
| YOLO video processing | Needs testing — YOLOv8 + OpenCV may be too heavy for a free Render instance; deploy and verify API/database/dashboard first, test video separately |
| 24/7 live CCTV | Not guaranteed on free tiers |
| OSRM public demo server | Fine for a prototype, not a production routing service |

## Team

Code Relay 5.0 · IIT Bhubaneswar · Team — Nisha Parween (lead), Sk Motalib, and team. Built on the SMARTFLOW ODISHA project (GEC Hackathon 2026 PS-03).

## Environment variables & API keys

**No API key is required to run the demo.** Routing (OSRM) and geocoding
(Nominatim) are free OpenStreetMap services. Keys only unlock optional
features, and every integration shows **"Not configured"** in Settings until
its key is set.

> **Never paste a real key in chat, git, or a screenshot.** Keys live only in
> `.env` / `.env.local` (git-ignored) or the hosting dashboard. Anything with
> the `VITE_` prefix is public in the browser — secret keys (AI, SMS, payment,
> database) stay in the **backend** `.env` only.

| Variable | Where | Needed for | Free option |
|---|---|---|---|
| `VITE_API_BASE_URL` | frontend | Deployed backend URL (empty = OSRM + demo data) | Render/Railway free tier |
| `VITE_MAP_TILE_URL` | frontend | Custom map tiles | OpenStreetMap (default, free) |
| `VITE_TRAFFIC_API_KEY` | frontend | Live traffic layer (restrict by domain) | TomTom / HERE free tier |
| `TRAFFIC_API_KEY` | backend | Live traffic (server-side, preferred) | TomTom / HERE free tier |
| `SMS_API_KEY` | backend | SMS alerts | Fast2SMS (India) / Twilio trial |
| `AI_API_KEY` | backend | AI chat / summarisation | Gemini free tier (AI Studio) |
| `MONGODB_URI` / `DATABASE_URL` | backend | Database | MongoDB Atlas / Neon / Supabase free tier |
| `JWT_SECRET_KEY` | backend | Auth token signing | Generate locally, never share |

Setup:

```bash
cp frontend/.env.example frontend/.env.local   # frontend (optional)
cp backend/.env.example backend/.env           # backend (optional)
```

**Vercel:** Project → Settings → Environment Variables → add
`VITE_API_BASE_URL` (only after the backend is deployed) → Redeploy.
Leave it unset for the current live demo so routing stays on free OSRM.


### Render deploy fix (light build)

The full `backend/requirements.txt` includes ultralytics + torch + OpenCV +
pandas + scikit-learn, which is too heavy for Render's free tier (build
timeout / out of memory) and previously also crashed app import when those
packages were absent. Now:

- `backend/requirements-render.txt` — light deps only (FastAPI, uvicorn,
  pymongo, auth, httpx). ML imports are optional/lazy in code; video/accident
  ML endpoints return `503 ML_NOT_AVAILABLE` on the light build, everything
  else (auth, cameras, rule-based traffic baseline, OSRM routes, emergency
  demo, analytics) runs normally.
- `render.yaml` (repo root) — Blueprint: rootDir `backend`, build
  `pip install -r requirements-render.txt`, start
  `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`,
  Python 3.12.7, secret env vars as `sync: false` placeholders.
- **If your Render service was created manually**, `render.yaml` does not
  auto-apply — set Root Directory `backend`, Build Command
  `pip install -r requirements-render.txt`, Start Command as above, and
  Health Check Path `/health` in the Render dashboard, then Manual Deploy.
- ML features (YOLO video/accident detection, sklearn predictor) need a
  bigger instance with full `requirements.txt`.
