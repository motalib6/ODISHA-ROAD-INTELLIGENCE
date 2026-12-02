"""Live traffic congestion classification and prediction endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query, status
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import CongestionLevel, UserRole
from app.schemas.traffic import (
    JunctionTrafficStats,
    PredictionRecordCreate,
    PredictionRecordOut,
    TrafficClassificationIn,
    TrafficIntelligencePredictRequest,
    TrafficIntelligencePredictResponse,
    TrafficRecordOut,
)
from app.services import traffic_service

router = APIRouter(prefix="/traffic", tags=["Traffic"])


@router.post(
    "/records",
    response_model=TrafficRecordOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record and classify traffic congestion",
)
async def create_traffic_record(
    payload: TrafficClassificationIn,
    _user: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value, UserRole.OPERATOR.value])),
    db: Database = Depends(get_db),
) -> TrafficRecordOut:
    """Classify Low/Medium/High congestion, persist record, and broadcast on 'traffic' WS channel."""
    record = traffic_service.record_traffic(db, payload)
    await traffic_service.broadcast_traffic_update(
        "traffic.record_created",
        record.model_dump(mode="json"),
    )
    return record


@router.get("/live", response_model=list[TrafficRecordOut], summary="Get live traffic telemetry")
def get_live_traffic(
    corridor: Optional[str] = Query(default=None),
    congestion_level: Optional[CongestionLevel] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[TrafficRecordOut]:
    """Return recent traffic telemetry records for live corridor monitoring."""
    return traffic_service.get_live_traffic(
        db=db,
        corridor=corridor,
        congestion_level=congestion_level,
        limit=limit,
        skip=skip,
    )


@router.get("/junctions", response_model=list[JunctionTrafficStats], summary="Get junction-wise traffic stats")
def get_junction_stats(
    corridor: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
) -> list[JunctionTrafficStats]:
    """Return aggregated live traffic congestion stats grouped by junction."""
    return traffic_service.get_junction_stats(db=db, corridor=corridor)


@router.post(
    "/predictions",
    response_model=PredictionRecordOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a congestion prediction record",
)
async def create_prediction(
    payload: PredictionRecordCreate,
    _user: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value, UserRole.OPERATOR.value])),
    db: Database = Depends(get_db),
) -> PredictionRecordOut:
    """Persist a short-term congestion prediction and broadcast on 'traffic' WS channel."""
    record = traffic_service.create_prediction(db, payload)
    await traffic_service.broadcast_traffic_update(
        "traffic.prediction_created",
        record.model_dump(mode="json"),
    )
    return record


@router.get("/predictions", response_model=list[PredictionRecordOut], summary="List congestion predictions")
def list_predictions(
    junction_name: Optional[str] = Query(default=None),
    corridor: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[PredictionRecordOut]:
    """List congestion prediction records."""
    return traffic_service.list_predictions(
        db=db,
        junction_name=junction_name,
        corridor=corridor,
        limit=limit,
        skip=skip,
    )


@router.post(
    "/intelligence/predict",
    response_model=TrafficIntelligencePredictResponse,
    status_code=status.HTTP_200_OK,
    summary="Run Traffic Intelligence congestion classification and short-term prediction",
)
async def predict_traffic_intelligence(
    payload: TrafficIntelligencePredictRequest,
    db: Database = Depends(get_db),
) -> TrafficIntelligencePredictResponse:
    """Classify current congestion and predict short-term congestion using the pluggable engine."""
    result = traffic_service.predict_traffic_intelligence(db=db, payload=payload)
    await traffic_service.broadcast_traffic_update(
        "traffic.intelligence_predicted",
        result.model_dump(mode="json"),
    )
    return result


@router.get(
    "/intelligence/predictions",
    response_model=list[TrafficIntelligencePredictResponse],
    summary="List Traffic Intelligence congestion predictions",
)
def list_intelligence_predictions(
    junction_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[TrafficIntelligencePredictResponse]:
    """List persisted Traffic Intelligence congestion predictions."""
    return traffic_service.list_intelligence_predictions(
        db=db,
        junction_id=junction_id,
        limit=limit,
        skip=skip,
    )
