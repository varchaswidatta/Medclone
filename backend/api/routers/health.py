"""
Health, Liveness, and Readiness Probe Routers for MedViTV2 API.
"""

import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.api.dependencies import get_db
from backend.storage.storage_manager import storage_manager
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY
from backend.api.schemas.health import HealthResponse, LivenessResponse, ReadinessResponse

router = APIRouter(tags=["System Health & Diagnostics"])


@router.get("/health", response_model=HealthResponse, summary="System Health Status")
@router.get("/api/health", response_model=HealthResponse, summary="API Health Status (Legacy Alias)")
@router.get("/api/v1/health", response_model=HealthResponse, summary="API v1 Health Status")
def get_health() -> HealthResponse:
    """Returns general health status of the MedViTV2 application service."""
    return HealthResponse(
        status="online",
        model="MedViTV2-Adaptive",
        version="2.1.0",
        timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    )


@router.get("/health/live", response_model=LivenessResponse, summary="Process Liveness Probe")
def get_liveness() -> LivenessResponse:
    """Kubernetes / container liveness probe verifying the FastAPI worker is executing."""
    return LivenessResponse(
        status="alive",
        timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    )


@router.get("/health/ready", response_model=ReadinessResponse, summary="Readiness Probe")
def get_readiness(db: Session = Depends(get_db)) -> ReadinessResponse:
    """
    Readiness probe validating operational status of:
    1. Relational Database connectivity.
    2. Physical Storage roots.
    3. Flagship Checkpoint (PneumoniaMNIST) file existence.
    """
    # 1. Test database connection
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    # 2. Test storage operational
    try:
        storage_ok = storage_manager.uploads_dir.exists() and storage_manager.explanations_dir.exists()
    except Exception:
        storage_ok = False

    # 3. Test flagship checkpoint
    flagship_meta = CHECKPOINT_REGISTRY.get("pneumoniamnist")
    checkpoint_ok = flagship_meta.absolute_path.exists() if flagship_meta else False

    if not (db_ok and storage_ok and checkpoint_ok):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service dependencies not fully ready (database, storage, or flagship checkpoint unavailable)"
        )

    return ReadinessResponse(
        status="ready",
        database_connected=db_ok,
        storage_operational=storage_ok,
        flagship_checkpoint_verified=checkpoint_ok,
        default_benchmark="pneumoniamnist",
        timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    )
