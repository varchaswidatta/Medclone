"""
ML Prediction and Feature Routing Telemetry Routers for MedViTV2 API Gateway.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, get_optional_current_user
from backend.database.models import User
from backend.services.prediction_service import prediction_service
from backend.api.schemas.predictions import (
    PredictionRequest, PredictionResponse, RoutingTelemetryResponse, QualityTelemetryResponse
)

router = APIRouter(tags=["ML Prediction & Feature Routing Telemetry"])


@router.post(
    "/api/v1/uploads/{upload_id}/predict",
    response_model=PredictionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute Frozen ML Inference on Upload"
)
async def predict_upload(
    upload_id: str,
    req: PredictionRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> PredictionResponse:
    """
    Executes deterministic forward inference on a pre-ingested image using the specified benchmark model.
    Extracts class probabilities, adaptive routing weights (alpha, beta), and quality norms.
    """
    ip_addr = request.client.host if request.client else None
    return prediction_service.execute_prediction(
        db=db,
        upload_id=upload_id,
        benchmark_name=req.benchmark_name,
        current_user=current_user,
        ip_address=ip_addr
    )


@router.get(
    "/api/v1/predictions/{prediction_id}",
    response_model=PredictionResponse,
    summary="Get Prediction Result"
)
def get_prediction(
    prediction_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> PredictionResponse:
    """Retrieves full prediction record and diagnostic finding details."""
    return prediction_service.get_prediction(db=db, prediction_id=prediction_id, current_user=current_user)


@router.get(
    "/api/v1/predictions/{prediction_id}/telemetry",
    summary="Get Routing & Degradation Quality Telemetry"
)
def get_prediction_telemetry(
    prediction_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """Retrieves isolated input-adaptive local-global routing weights and image quality metrics."""
    pred_resp = prediction_service.get_prediction(db=db, prediction_id=prediction_id, current_user=current_user)
    return {
        "prediction_id": pred_resp.id,
        "routing_telemetry": pred_resp.routing_telemetry,
        "quality_telemetry": pred_resp.quality_telemetry
    }
