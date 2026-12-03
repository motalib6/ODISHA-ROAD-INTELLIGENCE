"""Traffic, incident, and camera analytics aggregation service."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from pymongo.database import Database

from app.models.domain import CameraStatus, CongestionLevel, DEMO_TAG, IncidentStatus
from app.repositories import (
    AccidentIncidentRepository,
    CameraRepository,
    TrafficLogRepository,
    VehicleDetectionRepository,
)
from app.schemas.analytics import (
    CameraAnalyticsOut,
    DailyTrafficStatsOut,
    IncidentAnalyticsOut,
    WeeklyTrafficReportOut,
)
from app.schemas.vehicle import VehicleCategoryCounts


def _to_utc_date_str(dt: Any) -> str:
    """Normalize a datetime or ISO string to YYYY-MM-DD."""
    if isinstance(dt, datetime):
        return dt.strftime("%Y-%m-%d")
    if isinstance(dt, str) and len(dt) >= 10:
        return dt[:10]
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _peak_congestion(levels: list[str]) -> CongestionLevel:
    """Return the highest congestion level present in a list."""
    if any(str(lvl).lower() == CongestionLevel.HIGH.value for lvl in levels):
        return CongestionLevel.HIGH
    if any(str(lvl).lower() == CongestionLevel.MEDIUM.value for lvl in levels):
        return CongestionLevel.MEDIUM
    return CongestionLevel.LOW


def _extract_traffic_vehicle_count(doc: dict[str, Any]) -> int:
    if doc.get("vehicle_count") is not None:
        return int(doc["vehicle_count"])
    counts = doc.get("vehicle_counts")
    if isinstance(counts, dict):
        if counts.get("total") is not None:
            return int(counts["total"])
        return sum(int(v) for v in counts.values() if isinstance(v, (int, float)))
    return 0


def _load_traffic_docs(db: Database, corridor: Optional[str] = None) -> list[dict[str, Any]]:
    query: dict[str, Any] = {}
    if corridor:
        query["corridor"] = corridor
    docs = TrafficLogRepository(db).find_many(query, limit=0)
    if not docs:
        docs = list(db["traffic_records"].find(query))
    return docs


def _aggregate_vehicle_categories(detections: list[dict[str, Any]]) -> VehicleCategoryCounts:
    """Aggregate vehicle category counts from detection documents."""
    totals = {
        "cars": 0,
        "two_wheelers": 0,
        "buses": 0,
        "trucks": 0,
        "autos": 0,
        "emergency_vehicles": 0,
    }
    type_map = {
        "car": "cars",
        "cars": "cars",
        "two_wheeler": "two_wheelers",
        "two_wheelers": "two_wheelers",
        "bike": "two_wheelers",
        "bus": "buses",
        "buses": "buses",
        "truck": "trucks",
        "trucks": "trucks",
        "auto": "autos",
        "autos": "autos",
        "emergency": "emergency_vehicles",
        "emergency_vehicles": "emergency_vehicles",
    }

    for det in detections:
        cat_counts = det.get("category_counts")
        if isinstance(cat_counts, dict):
            for key in totals:
                totals[key] += int(cat_counts.get(key, 0))
        else:
            mapped = type_map.get(str(det.get("vehicle_type", "")).lower())
            if mapped:
                totals[mapped] += int(det.get("count", 1))

    grand_total = sum(totals.values())
    return VehicleCategoryCounts(**totals, total=grand_total)


def get_daily_traffic_stats(
    db: Database,
    target_date: Optional[str] = None,
    corridor: Optional[str] = None,
) -> DailyTrafficStatsOut:
    """Compute daily aggregated traffic metrics."""
    date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    query: dict[str, Any] = {}
    if corridor:
        query["corridor"] = corridor

    records = [
        r for r in _load_traffic_docs(db, corridor=corridor)
        if _to_utc_date_str(r.get("recorded_at") or r.get("timestamp")) == date_str
    ]
    detections = [
        d for d in VehicleDetectionRepository(db).find_many(query, limit=0)
        if _to_utc_date_str(d.get("detected_at") or d.get("timestamp")) == date_str
    ]

    total_from_records = sum(_extract_traffic_vehicle_count(r) for r in records)
    category_breakdown = _aggregate_vehicle_categories(detections)
    total_vehicles = max(total_from_records, category_breakdown.total)

    speeds = [
        float(r.get("average_speed_kmh", r.get("avg_speed_kmh")))
        for r in records
        if r.get("average_speed_kmh") is not None or r.get("avg_speed_kmh") is not None
    ]
    if not speeds:
        speeds = [float(d["speed_kmh"]) for d in detections if d.get("speed_kmh") is not None]
    avg_speed = round(sum(speeds) / len(speeds), 2) if speeds else 0.0

    peak_level = _peak_congestion([str(r.get("congestion_level", "low")) for r in records])

    hour_buckets: dict[str, int] = defaultdict(int)
    for r in records:
        dt = r.get("recorded_at") or r.get("timestamp")
        if isinstance(dt, datetime):
            hour_buckets[dt.strftime("%H:00")] += _extract_traffic_vehicle_count(r)
    peak_hour = max(hour_buckets, key=hour_buckets.get) if hour_buckets else None

    has_demo = any(r.get("demo_tag") == DEMO_TAG for r in records) or any(
        d.get("demo_tag") == DEMO_TAG for d in detections
    )

    return DailyTrafficStatsOut(
        date=date_str,
        corridor=corridor,
        total_vehicles=total_vehicles,
        average_speed_kmh=avg_speed,
        peak_congestion_level=peak_level,
        peak_hour=peak_hour,
        category_breakdown=category_breakdown,
        demo_tag=DEMO_TAG if has_demo else None,
    )


def get_weekly_traffic_report(
    db: Database,
    corridor: Optional[str] = None,
) -> WeeklyTrafficReportOut:
    """Compute a 7-day traffic summary report."""
    today = datetime.now(timezone.utc).date()
    week_start_date = today - timedelta(days=6)

    daily_stats = [
        get_daily_traffic_stats(
            db,
            target_date=(week_start_date + timedelta(days=offset)).strftime("%Y-%m-%d"),
            corridor=corridor,
        )
        for offset in range(7)
    ]

    total_vehicles = sum(day.total_vehicles for day in daily_stats)
    avg_daily = round(total_vehicles / 7.0, 2)
    active_speeds = [day.average_speed_kmh for day in daily_stats if day.average_speed_kmh > 0]
    avg_speed = round(sum(active_speeds) / len(active_speeds), 2) if active_speeds else 0.0

    junction_volumes: dict[str, int] = defaultdict(int)
    for rec in _load_traffic_docs(db, corridor=corridor):
        junction = rec.get("junction_name")
        if junction:
            junction_volumes[str(junction)] += _extract_traffic_vehicle_count(rec)
    busiest_junction = max(junction_volumes, key=junction_volumes.get) if junction_volumes else None

    has_demo = any(day.demo_tag == DEMO_TAG for day in daily_stats)
    return WeeklyTrafficReportOut(
        week_start=week_start_date.strftime("%Y-%m-%d"),
        week_end=today.strftime("%Y-%m-%d"),
        total_vehicles=total_vehicles,
        average_daily_vehicles=avg_daily,
        average_speed_kmh=avg_speed,
        daily_stats=daily_stats,
        busiest_junction=busiest_junction,
        demo_tag=DEMO_TAG if has_demo else None,
    )


def get_incident_analytics(db: Database) -> IncidentAnalyticsOut:
    """Compute accident candidate verification and confidence analytics."""
    accidents = AccidentIncidentRepository(db).find_many({}, limit=0)
    if not accidents:
        accidents = list(db["accidents"].find({}))
    total = len(accidents)
    status_counts = Counter(
        str(doc.get("verification_status") or doc.get("status") or IncidentStatus.PENDING.value).lower()
        for doc in accidents
    )
    camera_counts = Counter(str(doc.get("camera_id", "unknown")) for doc in accidents)

    confidences = [
        float(doc.get("confidence_score", doc.get("confidence")))
        for doc in accidents
        if doc.get("confidence_score") is not None or doc.get("confidence") is not None
    ]
    avg_conf = round(sum(confidences) / len(confidences), 4) if confidences else 0.0

    return IncidentAnalyticsOut(
        total_incidents=total,
        pending_count=status_counts.get(IncidentStatus.PENDING.value, 0),
        verified_count=status_counts.get(IncidentStatus.VERIFIED.value, 0),
        rejected_count=status_counts.get(IncidentStatus.REJECTED.value, 0),
        average_confidence=avg_conf,
        by_camera=dict(camera_counts),
        by_status=dict(status_counts),
    )


def get_camera_analytics(db: Database) -> CameraAnalyticsOut:
    """Compute camera network health and corridor distribution analytics."""
    cameras = CameraRepository(db).find_many({}, limit=0)
    total = len(cameras)
    status_counts = Counter(str(doc.get("status", CameraStatus.ONLINE.value)).lower() for doc in cameras)

    corridor_counts: Counter[str] = Counter()
    for cam in cameras:
        location = cam.get("location") or {}
        corridor = cam.get("corridor") or (location.get("corridor") if isinstance(location, dict) else None) or "Unassigned"
        corridor_counts[str(corridor)] += 1

    online_count = status_counts.get(CameraStatus.ONLINE.value, 0)
    uptime_pct = round((online_count / total) * 100.0, 2) if total > 0 else 0.0

    return CameraAnalyticsOut(
        total_cameras=total,
        online_count=online_count,
        offline_count=status_counts.get(CameraStatus.OFFLINE.value, 0),
        maintenance_count=status_counts.get(CameraStatus.MAINTENANCE.value, 0),
        uptime_percentage=uptime_pct,
        by_corridor=dict(corridor_counts),
    )


def get_analytics_overview(db: Database, corridor: Optional[str] = None) -> dict[str, Any]:
    """Return combined daily, weekly, incident, and camera analytics."""
    return {
        "daily": get_daily_traffic_stats(db, corridor=corridor).model_dump(mode="json"),
        "weekly": get_weekly_traffic_report(db, corridor=corridor).model_dump(mode="json"),
        "incidents": get_incident_analytics(db).model_dump(mode="json"),
        "cameras": get_camera_analytics(db).model_dump(mode="json"),
    }
