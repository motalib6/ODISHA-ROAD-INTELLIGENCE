# MongoDB Database Architecture — Odisha Road Intelligence

This document describes the MongoDB data layer, BSON `$jsonSchema` validation, GeoJSON geospatial indexing, duplicate incident prevention, error handling, RBAC security design, and MongoDB Atlas deployment architecture for the Odisha Road Intelligence backend (`backend/app/database/`).

---

## 1. Core Architecture Overview

- **Driver & Client Management (`app/database/mongodb.py`)**:
  - Uses synchronous **PyMongo** (`MongoClient`) with a lazy singleton client (`get_client()`), database accessor (`get_database()`), and FastAPI dependency (`get_db()`).
  - Configured with `serverSelectionTimeoutMS=5000`, `connectTimeoutMS=5000`, and `retryWrites=True`.
  - Connection strings (`MONGODB_URI`) and passwords are never logged or returned in API responses; `redact_mongodb_uri()` masks credentials (`mongodb://***:***@...`) before any log output.
- **Schema Validation (`app/database/schemas.py`)**:
  - Defines BSON `$jsonSchema` validators (`COLLECTION_VALIDATORS`) for all **10 core collections** (`TARGET_COLLECTIONS`), including `GEOJSON_POINT_SCHEMA` for geospatial coordinates.
- **Non-Destructive Initialization (`app/database/init_db.py`)**:
  - `init_database(db)` creates missing collections without dropping or modifying existing data, applies `$jsonSchema` validators via `collMod` (`validationLevel: "moderate"`, `validationAction: "error"`), and calls `ensure_indexes(db)`.
  - Automatically skips `collMod` when running against `mongomock` (used in unit/integration tests) or environments where `collMod` is unsupported.
  - CLI entrypoint: `python -m app.database.init_db` (supports `--no-validators`).
- **Health Check (`app/api/v1/health.py`)**:
  - `GET /api/v1/health` runs `ping_database(db)`, reporting `status` (`ok` / `degraded`), `database` (`connected` / `disconnected`), `database_name`, `latency_ms`, and `collections` readiness (`ready`, `total`, `present`, `missing`) without exposing secrets.
- **Error Handling (`app/core/exceptions.py`)**:
  - `DatabaseUnavailableException` maps MongoDB unavailability to HTTP `503 Service Unavailable` (`error_code: "DATABASE_UNAVAILABLE"`).
  - Global FastAPI exception handlers catch `ServerSelectionTimeoutError`, `ConnectionFailure`, and `PyMongoError` cleanly without leaking internal URIs or stack traces.

---

## 2. GeoJSON Point Format

All geospatial fields use the standard **GeoJSON Point** structure with `[longitude, latitude]` coordinate ordering (WGS 84):

```json
{
  "type": "Point",
  "coordinates": [85.8245, 20.2995]
}
```

- `type` (`string`, required): Must equal `"Point"`.
- `coordinates` (`array[double|int|decimal]`, required, length 2):
  - Index `0`: **Longitude** (`-180` to `180`, e.g., `85.8245` for Bhubaneswar).
  - Index `1`: **Latitude** (`-90` to `90`, e.g., `20.2995` for Bhubaneswar).
- Indexed with MongoDB `2dsphere` (`pymongo.GEOSPHERE`) to support `$near`, `$geoWithin`, and radius queries.

---

## 3. Collection Schemas (10 Core Collections)

### 3.1 `users`
Stores system administrators and traffic desk operators.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `username` | `string` | Yes | Unique login identifier (`minLength: 1`) |
| `email` | `string \| null` | No | Unique when present (sparse index) |
| `full_name` | `string \| null` | No | Display name |
| `hashed_password` | `string` | Yes | Bcrypt/Passlib password hash |
| `role` | `string` | Yes | Enum: `"admin"`, `"operator"` |
| `is_active` | `bool` | Yes | Account active flag |
| `demo_tag` | `string \| null` | No | `"DEMO"` marker for seeded accounts |
| `last_login` | `date \| null` | No | UTC timestamp of last login |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.2 `cameras`
Registry of roadside AI traffic and surveillance cameras across Odisha corridors.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `camera_id` | `string` | Yes | Unique camera code (e.g., `CAM-BBSR-001`) |
| `name` | `string` | Yes | Human-readable camera name |
| `location` | `object` (GeoJSON Point) | Yes | `[longitude, latitude]` |
| `junction_name` | `string \| null` | No | Junction label |
| `corridor` | `string` | Yes | Highway/arterial corridor name |
| `city` | `string \| null` | No | City name |
| `district` | `string \| null` | No | District name |
| `stream_url` | `string \| null` | No | RTSP/video stream URL |
| `status` | `string` | Yes | Enum: `"online"`, `"offline"`, `"maintenance"` |
| `fps` | `int \| null` | No | Frame rate (`>= 1`) |
| `resolution` | `string \| null` | No | e.g., `"1920x1080"` |
| `ai_enabled` | `bool` | No | Whether AI inference is active |
| `tags` | `array[string]` | No | Searchable tags |
| `demo_tag` | `string \| null` | No | `"DEMO"` marker |
| `last_heartbeat` | `date \| null` | No | Latest camera heartbeat (UTC) |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.3 `vehicle_detections`
Per-frame or per-track AI vehicle detection events.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `camera_id` | `string` | Yes | Source camera identifier |
| `vehicle_type` | `string` | Yes | Detected class (e.g., `car`, `truck`, `bus`, `motorcycle`) |
| `track_id` | `int \| string \| null` | No | ByteTrack object tracking ID |
| `confidence` | `double \| int \| decimal` | No | Model confidence (`0.0` to `1.0`) |
| `bbox` | `array[number]` | No | Bounding box `[x1, y1, x2, y2]` |
| `speed_kmh` | `double \| int \| decimal` | No | Estimated speed (`>= 0`) |
| `lane` | `string \| null` | No | Lane identifier |
| `frame_number` | `int \| null` | No | Video frame index (`>= 0`) |
| `timestamp` | `date` | Yes | Detection UTC timestamp |
| `demo_tag` | `string \| null` | No | `"DEMO"` marker |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.4 `traffic_logs`
Aggregated traffic telemetry, vehicle counts, and road occupancy per junction/camera.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `camera_id` | `string` | Yes | Source camera identifier |
| `junction_name` | `string` | Yes | Junction name |
| `vehicle_counts` | `object` | No | Category-wise vehicle counts |
| `road_occupancy` | `double \| int \| decimal` | No | Percentage (`0` to `100`) |
| `avg_speed_kmh` | `double \| int \| decimal` | No | Average corridor speed (`>= 0`) |
| `congestion_level` | `string` | Yes | Enum: `"low"`, `"medium"`, `"high"` |
| `recorded_at` | `date` | Yes | Telemetry capture UTC timestamp |
| `demo_tag` | `string \| null` | No | `"DEMO"` marker |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.5 `traffic_predictions`
Short-horizon congestion forecasts per camera and junction.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `camera_id` | `string` | Yes | Source camera identifier |
| `junction_id` | `string` | Yes | Junction identifier |
| `junction_name` | `string \| null` | No | Junction display name |
| `target_time` | `date` | Yes | Forecast target UTC timestamp |
| `horizon_minutes` | `int` | No | Forecast horizon (`>= 1`) |
| `predicted_congestion` | `string` | Yes | Enum: `"low"`, `"medium"`, `"high"` |
| `predicted_occupancy` | `double \| int \| decimal` | No | Forecast occupancy (`0` to `100`) |
| `predicted_speed_kmh` | `double \| int \| decimal` | No | Forecast speed (`>= 0`) |
| `confidence` | `double \| int \| decimal` | No | Model confidence (`0.0` to `1.0`) |
| `model_version` | `string \| null` | No | Forecasting model identifier |
| `demo_tag` | `string \| null` | No | `"DEMO"` marker |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.6 `accident_incidents`
AI-detected and operator-verified accident incident records.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `incident_id` | `string` | Yes | Unique incident identifier |
| `camera_id` | `string` | Yes | Source camera identifier |
| `location` | `object` (GeoJSON Point) | Yes | `[longitude, latitude]` |
| `incident_type` | `string` | Yes | e.g., `collision`, `rollover`, `pedestrian` |
| `severity` | `string` | No | Enum: `"low"`, `"medium"`, `"high"`, `"critical"` |
| `confidence_score` | `double \| int \| decimal` | Yes | Detection confidence (`0.0` to `1.0`) |
| `evidence_reference` | `string \| null` | No | Path/URI to annotated frame or clip |
| `dedup_key` | `string \| null` | No | Unique time-bucketed deduplication key |
| `detection_timestamp` | `date` | Yes | UTC timestamp of detection |
| `verification_status` | `string` | Yes | Enum: `"pending"`, `"verified"`, `"rejected"` |
| `verified_by` | `string \| null` | No | Operator/admin username |
| `verification_timestamp` | `date \| null` | No | UTC timestamp of verification |
| `rejection_reason` | `string \| null` | No | Reason when rejected |
| `description` | `string \| null` | No | Operator/AI notes |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.7 `routes`
Smart route recommendations and congestion/incident-aware alternatives.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `route_id` | `string \| null` | No | Route identifier |
| `origin` | `string` | Yes | Origin label |
| `destination` | `string` | Yes | Destination label |
| `origin_location` | `object` (GeoJSON Point) | No | Origin `[longitude, latitude]` |
| `destination_location` | `object` (GeoJSON Point) | No | Destination `[longitude, latitude]` |
| `waypoints` | `array[GeoJSON Point]` | No | Ordered route waypoints |
| `distance_km` | `double \| int \| decimal` | No | Total distance (`>= 0`) |
| `estimated_duration_min` | `double \| int \| decimal` | No | ETA in minutes (`>= 0`) |
| `congestion_score` | `double \| int \| decimal` | No | Aggregate congestion score (`>= 0`) |
| `avoided_incidents` | `array[string]` | No | Incident IDs bypassed |
| `geometry` | `object` | No | Route GeoJSON LineString/polyline |
| `demo_tag` | `string \| null` | No | `"DEMO"` marker |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.8 `emergency_events`
Simulated 108/112 emergency dispatch handoff and response lifecycle records.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `event_id` | `string \| null` | No | Unique event identifier (sparse unique index) |
| `incident_id` | `string` | Yes | Linked `accident_incidents.incident_id` |
| `notification_status` | `string` | Yes | Enum: `"pending"`, `"sent"`, `"delivered"`, `"failed"` |
| `response_status` | `string` | Yes | Enum: `"prepared"`, `"handoff_simulated"`, `"dispatched_simulated"`, `"acknowledged"`, `"resolved"` |
| `handoff_type` | `string` | Yes | Dispatch channel (e.g., `"108_112_simulated"`) |
| `simulation_notice` | `string \| null` | No | Pilot simulation disclaimer |
| `dispatch_unit` | `string \| null` | No | Assigned unit identifier |
| `acknowledged_at` | `date \| null` | No | UTC acknowledgement timestamp |
| `resolved_at` | `date \| null` | No | UTC resolution timestamp |
| `notes` | `string \| null` | No | Dispatch notes |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.9 `notifications`
Operator and administrator alerts for incidents, congestion spikes, and system events.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `notification_id` | `string \| null` | No | Notification identifier |
| `recipient_id` | `string` | Yes | Target user ID / username |
| `incident_id` | `string \| null` | No | Optional linked incident ID |
| `title` | `string` | Yes | Short alert title |
| `message` | `string` | Yes | Alert body |
| `severity` | `string` | Yes | Enum: `"info"`, `"warning"`, `"high"`, `"critical"` |
| `channel` | `string \| null` | No | Delivery channel (`websocket`, `in_app`, etc.) |
| `is_read` | `bool` | Yes | Read state flag |
| `read_at` | `date \| null` | No | UTC timestamp when marked read |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

### 3.10 `audit_logs`
Append-only audit trail for security-sensitive and operational actions.

| Field | BSON Type | Required | Notes |
| --- | --- | --- | --- |
| `actor_id` | `string` | Yes | Username or service account ID |
| `actor_role` | `string \| null` | No | Role at time of action |
| `action` | `string` | Yes | Action verb (e.g., `incident.verify`, `camera.update`) |
| `resource_type` | `string` | Yes | Target entity type |
| `resource_id` | `string` | Yes | Target entity identifier |
| `status` | `string \| null` | No | Outcome (`success`, `denied`, `failed`) |
| `details` | `object` | No | Structured metadata (no secrets) |
| `ip_address` | `string \| null` | No | Client IP address |
| `created_at` | `date` | Yes | UTC creation timestamp |
| `updated_at` | `date \| null` | No | UTC last update timestamp |

---

## 4. Index Strategy

All indexes are created idempotently by `ensure_indexes(db)` in `app/database/mongodb.py`:

| Collection | Index Specification | Options | Purpose |
| --- | --- | --- | --- |
| `users` | `username` (ASC) | `unique=True` | Fast login & uniqueness |
| `users` | `email` (ASC) | `unique=True, sparse=True` | Unique optional email |
| `users` | `role` (ASC) | — | Role-based queries |
| `cameras` | `camera_id` (ASC) | `unique=True` | Camera lookup |
| `cameras` | `location` (`2dsphere`) | `partialFilterExpression={"location.type": "Point"}` | Geospatial proximity queries |
| `cameras` | `status` (ASC) | — | Active/offline filtering |
| `cameras` | `corridor` (ASC) | — | Corridor grouping |
| `vehicle_detections` | `(camera_id ASC, timestamp DESC)` | — | Time-series per camera |
| `vehicle_detections` | `vehicle_type` (ASC) | — | Vehicle class aggregation |
| `vehicle_detections` | `track_id` (ASC) | `sparse=True` | Track-level lookup |
| `traffic_logs` | `(camera_id ASC, recorded_at DESC)` | — | Latest camera telemetry |
| `traffic_logs` | `congestion_level` (ASC) | — | Congestion filtering |
| `traffic_logs` | `junction_name` (ASC) | — | Junction queries |
| `traffic_predictions` | `(camera_id ASC, target_time DESC)` | — | Camera forecast lookup |
| `traffic_predictions` | `(junction_id ASC, target_time DESC)` | — | Junction forecast lookup |
| `accident_incidents` | `incident_id` (ASC) | `unique=True` | Primary incident lookup |
| `accident_incidents` | `location` (`2dsphere`) | `partialFilterExpression={"location.type": "Point"}` | Geospatial incident search |
| `accident_incidents` | `(verification_status ASC, detection_timestamp DESC)` | — | Operator verification queue |
| `accident_incidents` | `(camera_id ASC, incident_type ASC, detection_timestamp DESC)` | — | Time-window duplicate checks |
| `accident_incidents` | `dedup_key` (ASC) | `unique=True, sparse=True` | Atomic duplicate prevention |
| `routes` | `(origin ASC, destination ASC, created_at DESC)` | — | Cached/recent route lookup |
| `routes` | `origin_location` (`2dsphere`) | `sparse=True` | Spatial origin queries |
| `routes` | `destination_location` (`2dsphere`) | `sparse=True` | Spatial destination queries |
| `emergency_events` | `event_id` (ASC) | `unique=True, sparse=True` | Unique dispatch event ID |
| `emergency_events` | `(incident_id ASC, created_at DESC)` | — | Events per incident |
| `emergency_events` | `response_status` (ASC) | — | Dispatch status board |
| `emergency_events` | `notification_status` (ASC) | — | Delivery monitoring |
| `notifications` | `(recipient_id ASC, is_read ASC, created_at DESC)` | — | Unread inbox queries |
| `notifications` | `incident_id` (ASC) | `sparse=True` | Incident alert lookup |
| `notifications` | `severity` (ASC) | — | Priority filtering |
| `audit_logs` | `(actor_id ASC, created_at DESC)` | — | User activity history |
| `audit_logs` | `(resource_type ASC, resource_id ASC)` | — | Entity audit trail |
| `audit_logs` | `action` (ASC) | — | Action-type filtering |

*(Legacy collections `traffic_occupancy`, `traffic_records`, `prediction_records`, `accidents`, and `emergency_records` also retain their existing indexes in `ensure_indexes()` for backward compatibility.)*

---

## 5. Duplicate Incident Prevention Strategy

AI video pipelines can emit repeated detections for the same physical collision across consecutive frames. Duplicate incidents are prevented using a two-layer strategy on `accident_incidents`:

1. **Time-Window Query Guard**: Using the compound index `(camera_id ASC, incident_type ASC, detection_timestamp DESC)`, the repository/service checks for an existing non-rejected incident on the same camera and incident type within a configurable cooldown window (e.g., 60–300 seconds) before creating a new record.
2. **Atomic `dedup_key` Unique Index**: When a `dedup_key` (for example, `f"{camera_id}:{incident_type}:{time_bucket}"`) is supplied, the unique sparse index on `dedup_key` guarantees at the database level that concurrent workers cannot insert duplicate incidents for the same bucket (`DuplicateKeyError` -> `ConflictException` or idempotent return).

---

## 6. Security & RBAC Design

- **Application-Level RBAC**:
  - `users.role` restricts accounts to `"admin"` or `"operator"`.
  - Passwords are stored exclusively as salted hashes (`hashed_password`); plaintext passwords are never persisted or returned.
  - Sensitive state changes (incident verification/rejection, emergency handoff, camera configuration) are recorded in the append-only `audit_logs` collection.
- **Database Credential Hygiene**:
  - `MONGODB_URI` is injected via environment variables (`Settings.MONGODB_URI`), never hardcoded in source control.
  - `redact_mongodb_uri()` strips `username:password@` before any error logging.
  - API health and error responses never include connection strings, hostnames, or raw PyMongo driver messages.
- **Least-Privilege Database User**:
  - In production, the application connects using a dedicated MongoDB user granted `readWrite` on `odisha_road_intelligence` only (no `dbAdminAnyDatabase` or `clusterAdmin` privileges for runtime traffic; schema/index migrations via `init_db.py` can use an elevated migration role during deployment).

---

## 7. MongoDB Atlas Connection Architecture

For production deployment on **MongoDB Atlas**:

- **Connection String**: Use `mongodb+srv://<app_user>:<password>@<cluster-host>/odisha_road_intelligence?retryWrites=true&w=majority&tls=true` via the `MONGODB_URI` environment variable.
- **TLS & Network Security**:
  - TLS 1.2+ is enforced by `mongodb+srv://`.
  - Restrict Atlas IP Access List to the backend VPC/egress IPs (or use VPC Peering / AWS PrivateLink in `ap-south-1` Mumbai for low-latency Odisha traffic).
- **Connection Pooling & Timeouts**:
  - PyMongo's `MongoClient` maintains a thread-safe connection pool per worker process (`serverSelectionTimeoutMS=5000`, `connectTimeoutMS=5000`, `retryWrites=True`).
- **Deployment Lifecycle**:
  1. Run `python -m app.database.init_db` during release/migration to create any new collections, apply `$jsonSchema` validators via `collMod`, and build indexes.
  2. Start FastAPI (`uvicorn app.main:app`), which verifies indexes in `lifespan` and exposes readiness via `GET /api/v1/health`.
