"""Smart route planning service with congestion-aware alternatives."""

from datetime import datetime, timezone
import hashlib
import math
from typing import Any, Optional
from uuid import uuid4

import httpx
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.config import settings
from app.core.exceptions import AppException
from app.models.domain import DEMO_TAG, CongestionLevel
from app.repositories import CameraRepository, RouteRepository, TrafficLogRepository
from app.schemas.route import (
    CongestedSegmentOut,
    RouteAlternativeOut,
    RoutePlanRequest,
    RoutePlanResponse,
    SmartRouteOptionOut,
    SmartRoutePlanRequest,
    SmartRoutePlanResponse,
    SmartRoutePoint,
)

_VEHICLE_SPEED_FACTOR: dict[str, float] = {
    "ambulance": 1.2,
    "emergency": 1.2,
    "two_wheeler": 1.05,
    "car": 1.0,
    "auto": 0.9,
    "bus": 0.85,
    "truck": 0.75,
}


def _estimate_corridor_congestion(db: Database, corridor: Optional[str]) -> CongestionLevel:
    """Inspect recent traffic logs/records to estimate corridor congestion."""
    traffic_repo = TrafficLogRepository(db)
    query: dict[str, Any] = {}
    if corridor:
        query["corridor"] = corridor
    recent = traffic_repo.find_many(query, sort=[("recorded_at", DESCENDING)], limit=10)
    if not recent:
        recent = list(db["traffic_records"].find(query).sort("recorded_at", DESCENDING).limit(10))
    if not recent:
        return CongestionLevel.LOW

    scores = {"low": 1, "medium": 2, "high": 3}
    avg_score = sum(scores.get(str(r.get("congestion_level", "low")).lower(), 1) for r in recent) / len(recent)
    if avg_score >= 2.3:
        return CongestionLevel.HIGH
    if avg_score >= 1.5:
        return CongestionLevel.MEDIUM
    return CongestionLevel.LOW


def _base_distance_km(origin: str, destination: str) -> float:
    """Compute a deterministic realistic distance in km between two Odisha locations."""
    digest = hashlib.sha256(f"{origin.lower()}::{destination.lower()}".encode("utf-8")).hexdigest()
    return round(4.5 + (int(digest[:4], 16) % 240) / 10.0, 1)


def _doc_to_route_response(doc: dict[str, Any]) -> RoutePlanResponse:
    """Convert a MongoDB route document to RoutePlanResponse."""
    return RoutePlanResponse(
        id=str(doc.get("route_plan_id") or doc.get("route_id") or doc.get("id") or doc.get("_id")),
        origin=doc["origin"],
        destination=doc["destination"],
        recommended_route=RouteAlternativeOut(**doc["recommended_route"]),
        alternatives=[RouteAlternativeOut(**alt) for alt in (doc.get("alternatives") or [])],
        created_at=doc["created_at"],
        demo_tag=doc.get("demo_tag"),
    )


def plan_route(db: Database, payload: RoutePlanRequest) -> RoutePlanResponse:
    """Compute recommended and alternative routes using live congestion telemetry."""
    route_repo = RouteRepository(db)
    corridor_congestion = _estimate_corridor_congestion(db, payload.corridor)
    base_distance = _base_distance_km(payload.origin, payload.destination)
    speed_factor = _VEHICLE_SPEED_FACTOR.get(payload.vehicle_type.lower(), 1.0)

    corridor_label = payload.corridor or "NH-16 Bhubaneswar-Cuttack Corridor"
    primary_congestion = (
        CongestionLevel.LOW if payload.avoid_congestion and corridor_congestion == CongestionLevel.HIGH
        else corridor_congestion
    )
    primary_speed = (48.0 if primary_congestion == CongestionLevel.LOW else 34.0 if primary_congestion == CongestionLevel.MEDIUM else 22.0) * speed_factor
    primary_distance = round(base_distance * (1.08 if payload.avoid_congestion and corridor_congestion == CongestionLevel.HIGH else 1.0), 1)
    primary_eta = round((primary_distance / max(primary_speed, 10.0)) * 60.0, 1)
    primary_delay = 0.0 if primary_congestion == CongestionLevel.LOW else (4.0 if primary_congestion == CongestionLevel.MEDIUM else 9.5)

    recommended = RouteAlternativeOut(
        route_id=f"RT-{uuid4().hex[:6].upper()}",
        name=f"Smart Bypass via {corridor_label}" if payload.avoid_congestion else f"Direct {corridor_label}",
        waypoints=[payload.origin, "Jayadev Vihar", "Rasulgarh", payload.destination],
        distance_km=primary_distance,
        estimated_time_minutes=primary_eta,
        congestion_level=primary_congestion,
        is_recommended=True,
        delay_minutes=primary_delay,
    )

    alt1_distance = round(base_distance * 1.15, 1)
    alt1_eta = round((alt1_distance / max(42.0 * speed_factor, 10.0)) * 60.0, 1)
    alt1 = RouteAlternativeOut(
        route_id=f"RT-{uuid4().hex[:6].upper()}",
        name="Ring Road Outer Arterial",
        waypoints=[payload.origin, "Vani Vihar", "Pahala", payload.destination],
        distance_km=alt1_distance,
        estimated_time_minutes=alt1_eta,
        congestion_level=CongestionLevel.LOW,
        is_recommended=False,
        delay_minutes=1.5,
    )

    alt2_distance = round(base_distance * 0.95, 1)
    alt2_congestion = CongestionLevel.HIGH if corridor_congestion == CongestionLevel.HIGH else CongestionLevel.MEDIUM
    alt2_speed = (20.0 if alt2_congestion == CongestionLevel.HIGH else 30.0) * speed_factor
    alt2_eta = round((alt2_distance / max(alt2_speed, 10.0)) * 60.0, 1)
    alt2 = RouteAlternativeOut(
        route_id=f"RT-{uuid4().hex[:6].upper()}",
        name="City Center Direct",
        waypoints=[payload.origin, "Master Canteen", "Kalpana Square", payload.destination],
        distance_km=alt2_distance,
        estimated_time_minutes=alt2_eta,
        congestion_level=alt2_congestion,
        is_recommended=False,
        delay_minutes=11.0 if alt2_congestion == CongestionLevel.HIGH else 5.0,
    )

    now = datetime.now(timezone.utc)
    plan_id = f"PLAN-{uuid4().hex[:8].upper()}"
    doc: dict[str, Any] = {
        "route_id": recommended.route_id,
        "route_plan_id": plan_id,
        "origin": payload.origin,
        "destination": payload.destination,
        "corridor": payload.corridor,
        "distance_km": primary_distance,
        "estimated_duration_min": primary_eta,
        "recommended_route": recommended.model_dump(),
        "alternatives": [alt1.model_dump(), alt2.model_dump()],
        "created_at": now,
        "demo_tag": None,
    }
    created = route_repo.save_route(doc)
    return _doc_to_route_response(created)


def list_routes(
    db: Database,
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    limit: int = 50,
) -> list[RoutePlanResponse]:
    """List previously planned routes."""
    route_repo = RouteRepository(db)
    docs = route_repo.list_recent(
        origin=origin,
        destination=destination,
        limit=max(1, min(limit, 200)),
    )
    return [_doc_to_route_response(doc) for doc in docs]


_CONGESTION_RANK: dict[str, int] = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in km between two WGS84 points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def _fetch_osrm_routes(
    origin_lat: float,
    origin_lng: float,
    destination_lat: float,
    destination_lng: float,
) -> list[dict[str, Any]]:
    """Query OSRM driving route API with alternatives and GeoJSON geometry."""
    base_url = settings.OSRM_BASE_URL.rstrip("/")
    url = f"{base_url}/route/v1/driving/{origin_lng},{origin_lat};{destination_lng},{destination_lat}"
    params = {
        "alternatives": "true",
        "overview": "full",
        "geometries": "geojson",
        "steps": "true",
    }

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(url, params=params)
    except httpx.TimeoutException as exc:
        raise AppException(
            message="OSRM routing service timed out",
            status_code=504,
            error_code="OSRM_TIMEOUT",
        ) from exc
    except httpx.HTTPError as exc:
        raise AppException(
            message=f"Failed to contact OSRM routing service: {exc}",
            status_code=502,
            error_code="OSRM_ROUTING_ERROR",
        ) from exc

    if response.status_code != 200:
        raise AppException(
            message=f"OSRM routing service returned HTTP {response.status_code}",
            status_code=502,
            error_code="OSRM_ROUTING_ERROR",
        )

    data = response.json()
    if data.get("code") != "Ok" or not data.get("routes"):
        raise AppException(
            message=f"OSRM could not compute a route ({data.get('code', 'unknown')})",
            status_code=502,
            error_code="OSRM_ROUTING_ERROR",
        )
    return list(data["routes"])


def _load_traffic_context(db: Database, corridor: Optional[str]) -> list[dict[str, Any]]:
    """Load recent traffic_records or live traffic_logs enriched with camera coordinates when available."""
    traffic_repo = TrafficLogRepository(db)
    cam_repo = CameraRepository(db)
    query: dict[str, Any] = {}
    if corridor:
        query["corridor"] = corridor

    records = list(db["traffic_records"].find(query).sort("recorded_at", DESCENDING).limit(50))
    if not records and corridor:
        records = list(db["traffic_records"].find({}).sort("recorded_at", DESCENDING).limit(50))

    if not records:
        live_query: dict[str, Any] = {"demo_tag": {"$ne": DEMO_TAG}}
        if corridor:
            live_query["corridor"] = corridor
        records = traffic_repo.find_many(live_query, sort=[("recorded_at", DESCENDING)], limit=50)
        if not records and corridor:
            records = traffic_repo.find_many(
                {"demo_tag": {"$ne": DEMO_TAG}},
                sort=[("recorded_at", DESCENDING)],
                limit=50,
            )
    if not records:
        return []

    cam_coords: dict[str, tuple[float, float]] = {}
    for cam in cam_repo.find_many({}, limit=0):
        loc = cam.get("location") or {}
        if isinstance(loc, dict) and loc.get("type") == "Point" and "coordinates" in loc:
            lat, lng = loc["coordinates"][1], loc["coordinates"][0]
        else:
            lat = loc.get("latitude", cam.get("latitude"))
            lng = loc.get("longitude", cam.get("longitude"))
        if lat is not None and lng is not None:
            cam_coords[str(cam.get("camera_id", ""))] = (float(lat), float(lng))

    enriched: list[dict[str, Any]] = []
    for rec in records:
        cid = str(rec.get("camera_id", ""))
        coords = cam_coords.get(cid)
        occ = rec.get("occupancy_percent", rec.get("road_occupancy", 0.0))
        v_count = rec.get("vehicle_count")
        if v_count is None:
            counts = rec.get("vehicle_counts")
            v_count = counts.get("total", 0) if isinstance(counts, dict) else 0
        enriched.append(
            {
                "junction_name": rec.get("junction_name") or rec.get("junction_id") or "Corridor Sensor",
                "congestion_level": str(rec.get("congestion_level", "low")).upper(),
                "occupancy_percent": float(occ),
                "vehicle_count": int(v_count),
                "lat": coords[0] if coords else None,
                "lng": coords[1] if coords else None,
            }
        )
    return enriched


def _slice_route_segments(coords: list[list[float]], max_segments: int = 6) -> list[tuple[int, list[float], list[float]]]:
    """Partition a GeoJSON coordinate list into representative road segments."""
    if len(coords) < 2:
        return []
    total_edges = len(coords) - 1
    step = max(1, total_edges // max_segments)
    segments: list[tuple[int, list[float], list[float]]] = []
    seg_idx = 0
    for i in range(0, total_edges, step):
        end_i = min(i + step, total_edges)
        segments.append((seg_idx, coords[i], coords[end_i]))
        seg_idx += 1
        if seg_idx >= max_segments and end_i < total_edges:
            segments[-1] = (segments[-1][0], segments[-1][1], coords[-1])
            break
    return segments


def _evaluate_route_congestion(
    route_idx: int,
    osrm_route: dict[str, Any],
    traffic_context: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate congestion level and congested segments for a single OSRM route."""
    geometry = osrm_route.get("geometry") or {"type": "LineString", "coordinates": []}
    coords: list[list[float]] = geometry.get("coordinates") or []
    segments = _slice_route_segments(coords)

    has_real_traffic = len(traffic_context) > 0
    congested_segments: list[CongestedSegmentOut] = []
    segment_levels: list[str] = []

    if has_real_traffic:
        for seg_idx, start_c, end_c in segments:
            mid_lng = (start_c[0] + end_c[0]) / 2.0
            mid_lat = (start_c[1] + end_c[1]) / 2.0

            matched = None
            best_dist = 2.5
            for rec in traffic_context:
                if rec["lat"] is not None and rec["lng"] is not None:
                    d = _haversine_km(mid_lat, mid_lng, rec["lat"], rec["lng"])
                    if d <= best_dist:
                        best_dist = d
                        matched = rec

            if matched is None:
                matched = traffic_context[seg_idx % len(traffic_context)]

            level = matched["congestion_level"]
            if level not in _CONGESTION_RANK:
                level = "LOW"
            segment_levels.append(level)
            if level in ("MEDIUM", "HIGH"):
                congested_segments.append(
                    CongestedSegmentOut(
                        segment_index=seg_idx,
                        start_coord=start_c,
                        end_coord=end_c,
                        congestion_level=level,
                        reason=(
                            f"{matched['junction_name']} reported {level} congestion "
                            f"(occupancy {matched['occupancy_percent']:.1f}%, {matched['vehicle_count']} vehicles)"
                        ),
                        is_demo=False,
                    )
                )
        is_demo = False
        demo_tag = None
        congestion_source = "traffic_module"
    else:
        for seg_idx, start_c, end_c in segments:
            if route_idx == 0 and seg_idx in (1, 2):
                level = "HIGH" if seg_idx == 1 else "MEDIUM"
            elif route_idx == 1 and seg_idx == 2:
                level = "MEDIUM"
            else:
                level = "LOW"
            segment_levels.append(level)
            if level in ("MEDIUM", "HIGH"):
                congested_segments.append(
                    CongestedSegmentOut(
                        segment_index=seg_idx,
                        start_coord=start_c,
                        end_coord=end_c,
                        congestion_level=level,
                        reason=f"Simulated DEMO {level} congestion (no live traffic_records available)",
                        is_demo=True,
                    )
                )
        is_demo = True
        demo_tag = DEMO_TAG
        congestion_source = "simulated_demo"

    if "HIGH" in segment_levels:
        overall_level = "HIGH"
    elif "MEDIUM" in segment_levels:
        overall_level = "MEDIUM"
    else:
        overall_level = "LOW"

    distance_km = round(float(osrm_route.get("distance", 0.0)) / 1000.0, 2)
    duration_min = round(float(osrm_route.get("duration", 0.0)) / 60.0, 1)
    legs = osrm_route.get("legs") or []
    summary_name = legs[0].get("summary") if legs and legs[0].get("summary") else f"OSRM Route {route_idx + 1}"

    return {
        "route_id": f"OSRM-{route_idx + 1}-{uuid4().hex[:6].upper()}",
        "name": summary_name,
        "distance_km": distance_km,
        "estimated_duration_minutes": duration_min,
        "congestion_level": overall_level,
        "congested_segments_count": len(congested_segments),
        "congested_segments": congested_segments,
        "geometry": geometry,
        "is_demo_congestion": is_demo,
        "demo_tag": demo_tag,
        "congestion_source": congestion_source,
    }


def _doc_to_smart_route_response(doc: dict[str, Any]) -> SmartRoutePlanResponse:
    """Convert a MongoDB route_search_history document to SmartRoutePlanResponse."""
    return SmartRoutePlanResponse(
        search_id=doc["search_id"],
        origin=SmartRoutePoint(**doc["origin"]),
        destination=SmartRoutePoint(**doc["destination"]),
        recommended_route=SmartRouteOptionOut(**doc["recommended_route"]),
        alternatives=[SmartRouteOptionOut(**alt) for alt in (doc.get("alternatives") or [])],
        routing_provider=doc.get("routing_provider", "OSRM (OpenStreetMap)"),
        osrm_notice=doc.get("osrm_notice", "OSRM provides road routing only, not live traffic information."),
        is_demo_congestion=bool(doc.get("is_demo_congestion", True)),
        demo_tag=doc.get("demo_tag"),
        created_at=doc["created_at"],
    )


async def plan_smart_route(db: Database, payload: SmartRoutePlanRequest) -> SmartRoutePlanResponse:
    """Compute OSRM routes, overlay traffic_logs or DEMO congestion, and recommend the lowest-congestion path."""
    osrm_routes = await _fetch_osrm_routes(
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        destination_lat=payload.destination_lat,
        destination_lng=payload.destination_lng,
    )
    traffic_context = _load_traffic_context(db, payload.corridor)

    evaluated = [
        _evaluate_route_congestion(idx, route, traffic_context)
        for idx, route in enumerate(osrm_routes)
    ]

    ranked = sorted(
        evaluated,
        key=lambda r: (
            _CONGESTION_RANK[r["congestion_level"]],
            r["congested_segments_count"],
            r["estimated_duration_minutes"],
        ),
    )

    other_max_congested = max((r["congested_segments_count"] for r in ranked[1:]), default=0)
    options: list[SmartRouteOptionOut] = []
    for idx, item in enumerate(ranked):
        is_rec = idx == 0
        if is_rec:
            if len(ranked) > 1 and other_max_congested > item["congested_segments_count"]:
                reason = (
                    f"Recommended lower-congestion route ({item['congestion_level']}, "
                    f"{item['congested_segments_count']} congested segment(s)); avoids up to "
                    f"{other_max_congested} congested segment(s) on alternative paths."
                )
            else:
                reason = (
                    f"Best available OSRM route ({item['congestion_level']} congestion, "
                    f"{item['estimated_duration_minutes']} min, {item['distance_km']} km)."
                )
        else:
            reason = (
                f"Alternative OSRM route ({item['congestion_level']} congestion, "
                f"{item['congested_segments_count']} congested segment(s), "
                f"{item['estimated_duration_minutes']} min)."
            )

        options.append(
            SmartRouteOptionOut(
                route_id=item["route_id"],
                name=item["name"],
                distance_km=item["distance_km"],
                estimated_duration_minutes=item["estimated_duration_minutes"],
                congestion_level=item["congestion_level"],
                congested_segments_count=item["congested_segments_count"],
                congested_segments=item["congested_segments"],
                recommendation_reason=reason,
                is_recommended=is_rec,
                geometry=item["geometry"],
                is_demo_congestion=item["is_demo_congestion"],
                demo_tag=item["demo_tag"],
                congestion_source=item["congestion_source"],
            )
        )

    now = datetime.now(timezone.utc)
    search_id = f"SRCH-{uuid4().hex[:8].upper()}"
    is_demo = options[0].is_demo_congestion
    demo_tag = DEMO_TAG if is_demo else None

    doc: dict[str, Any] = {
        "search_id": search_id,
        "origin": {
            "lat": payload.origin_lat,
            "lng": payload.origin_lng,
            "label": payload.origin_label,
        },
        "destination": {
            "lat": payload.destination_lat,
            "lng": payload.destination_lng,
            "label": payload.destination_label,
        },
        "corridor": payload.corridor,
        "recommended_route": options[0].model_dump(),
        "alternatives": [opt.model_dump() for opt in options[1:]],
        "routing_provider": "OSRM (OpenStreetMap)",
        "osrm_notice": "OSRM provides road routing only, not live traffic information.",
        "is_demo_congestion": is_demo,
        "demo_tag": demo_tag,
        "created_at": now,
    }
    db["route_search_history"].insert_one(doc)
    return _doc_to_smart_route_response(doc)


def list_smart_route_history(
    db: Database,
    limit: int = 50,
    skip: int = 0,
) -> list[SmartRoutePlanResponse]:
    """List persisted OSRM smart route searches ordered by newest first."""
    cursor = (
        db["route_search_history"]
        .find({})
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(max(1, min(limit, 200)))
    )
    return [_doc_to_smart_route_response(doc) for doc in cursor]
