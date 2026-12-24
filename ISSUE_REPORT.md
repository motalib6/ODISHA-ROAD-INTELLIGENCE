# Odisha Road Intelligence — Issue Report & Production Roadmap

E2E tested 24 Dec 2026 against the live Vercel deployment
(https://odisha-road-intelligence-frontend.vercel.app/). Fixes applied the same day.

## PPT feature checklist vs implemented

| PPT feature | Status | Notes |
|---|---|---|
| Vehicle monitoring | Working demo | Camera network UI with seeded camera/junction data; no real CCTV feed connected yet. |
| Accident detection | Partial (demo) | Detection/verification UI with simulated incidents; YOLO model file exists in repo but no live inference service is deployed. |
| Traffic prediction | Partial (demo) | Traffic Intelligence page shows simulated forecasts, now labelled as a simulated prototype — not a trained LSTM/GNN. |
| Emergency coordination | Working demo | Emergency desk UI, dispatch queue and green-wave visuals on seeded data. |
| Smart emergency route | Working (live routing) | Route Planner now returns real routes/distance/duration from OpenStreetMap/OSRM in production. No live-traffic congestion layer yet. |
| 108/112 alert after human verification | Missing (by design, for now) | Verification UI exists; no real alert is sent. Real 108/112 integration must go through official ERSS/state channels — never fake an emergency alert. |

## Issues found in E2E testing and fixes applied

1. **Deep links returned Vercel 404** (e.g. direct load of `/traffic-intelligence`).
   Fix: added `frontend/vercel.json` with an SPA rewrite to `/index.html`.
2. **Route Planner broken in production** ("timed out after 12000ms", 0 routes) because
   the frontend defaulted to `http://localhost:8000` with no backend deployed.
   Fix: when `VITE_API_BASE_URL` is not configured, the planner uses live OSRM
   routing (real OpenStreetMap road network, alternatives, distance, duration),
   labelled "Live routing: OpenStreetMap / OSRM" with an explicit
   "no live traffic data" notice. Nominatim geocoding helper added.
3. **Scroll position retained on navigation** — pages opened mid/bottom.
   Fix: `ScrollToTop` on route change in `App.jsx`.
4. **Global search was decorative.** Fix: search now shows matching
   pages/junctions, Enter/click navigates, and "No results" is shown honestly.
   Corridor selector is context-only over the demo dataset and now says so.
5. **Horizontal overflow** (camera filter bar, settings tabs, live-traffic
   telemetry grid, emergency desk). Fix: flex-wrap / overflow-x-auto /
   min-w-0 + break-words on the affected bars and grids.
6. **Stale seed dates** (analytics Nov–1 Dec 2026). Fix: relative labels
   ("Last 30 Days", "Week 1…This week", "Recent … (demo)").
7. **Honesty labels.** DEMO SIMULATION banners kept. "LSTM + GNN v2.4
   (TensorRT)" and similar claims softened to simulated-prototype wording.
   OSRM route data is real and labelled live; congestion is explicitly
   "No live traffic data" instead of invented levels.

## What remains for production level

1. **Real CCTV ingestion** — RTSP/ONVIF streams from authorised cameras,
   edge buffering, privacy masking, uptime monitoring per camera.
2. **YOLO inference service** — deploy the detection model behind an API
   (GPU/edge), labelled validation set, precision/recall reporting,
   human verification before any alert.
3. **Real traffic data** — licensed traffic API or probe data for live
   congestion; until then congestion must stay labelled unavailable/demo.
4. **Backend deployment + database** — deploy `backend/` (e.g. Render/Fly),
   set `VITE_API_BASE_URL` in Vercel, Postgres for incidents/routes/audit log.
5. **Auth & RBAC** — operator login, roles (viewer/operator/admin),
   audit trail for verification and dispatch actions.
6. **108/112 integration** — only via official ERSS / state emergency
   channels with written authorisation; sandbox testing first.
7. **Monitoring & quality** — error tracking, uptime checks, API latency
   dashboards, automated tests + CI on every push, staging environment.
8. **Data governance** — retention policy for video/incident data,
   access logs, compliance with Indian IT/DPDP requirements.

## Honesty statement

This is a prototype. Except for OSRM routing (real OpenStreetMap data),
dashboard numbers, camera feeds, predictions and incidents are seeded
demo data and are labelled as such in the UI. Nothing in this app
currently contacts 108/112 or any emergency service.
