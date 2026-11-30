"""
Case Management & Unified Analysis Routers for MedViTV2 API Gateway.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query, Request
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, get_current_user, get_optional_current_user
from backend.database.models import User
from backend.services.case_service import case_service
from backend.services.upload_service import upload_service
from backend.services.prediction_service import prediction_service
from backend.services.explanation_service import explanation_service
from backend.api.schemas.cases import (
    CaseCreateRequest, CaseUpdateRequest, CaseResponse, CaseListResponse
)

router = APIRouter(prefix="/api/v1/cases", tags=["Case Management & Clinical Studies"])


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED, summary="Create Clinical Case")
def create_case(
    req: CaseCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> CaseResponse:
    """Creates a new de-identified clinical study case record."""
    ip_addr = request.client.host if request.client else None
    return case_service.create_case(db=db, req=req, current_user=current_user, ip_address=ip_addr)


@router.get("", response_model=CaseListResponse, summary="List Clinical Cases")
def list_cases(
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status (ACTIVE, REVIEWED, ARCHIVED)"),
    limit: int = Query(50, ge=1, le=200, description="Page limit"),
    offset: int = Query(0, ge=0, description="Page offset"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> CaseListResponse:
    """Queries paginated clinical study registry cases."""
    return case_service.list_cases(db=db, case_status=status_filter, limit=limit, offset=offset, current_user=current_user)


@router.get("/{case_id}", response_model=CaseResponse, summary="Get Case Details")
def get_case(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> CaseResponse:
    """Retrieves full case details and linked historical records."""
    return case_service.get_case(db=db, case_id=case_id, current_user=current_user)


@router.patch("/{case_id}/status", response_model=CaseResponse, summary="Update Case Status")
def update_case_status(
    case_id: str,
    req: CaseUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> CaseResponse:
    """Updates clinical study status (e.g. ACTIVE -> REVIEWED -> ARCHIVED)."""
    ip_addr = request.client.host if request.client else None
    return case_service.update_case_status(db=db, case_id=case_id, req=req, current_user=current_user, ip_address=ip_addr)


@router.post("/analyze", summary="Unified Single-Transaction Ingestion, Prediction & Explainability")
async def analyze_case_unified(
    request: Request,
    file: UploadFile = File(..., description="Medical image file (PNG, JPEG, TIFF, DICOM, NIfTI) <= 50MB"),
    benchmark_name: str = Form("pneumoniamnist", description="Explicit benchmark identifier from registry"),
    patient_id: str = Form("ANON-CASE", description="De-identified patient/case ID"),
    anatomical_site: str = Form("Thorax", description="Anatomical site"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """
    Phase 4 Unified Pipeline:
    1. Creates Case record.
    2. Ingests & standardizes image (Stage 3).
    3. Forward inference through frozen model (Stage 2).
    4. Computes Multi-Branch Grad-CAM (Stage 4).
    5. Returns complete structured diagnostic envelope.
    """
    ip_addr = request.client.host if request.client else None

    # 1. Create Case
    case_req = CaseCreateRequest(
        patient_synthetic_id=patient_id,
        modality="Radiography" if "mnist" in benchmark_name or "xray" in benchmark_name else "Imaging",
        body_part=anatomical_site
    )
    case_resp = case_service.create_case(db=db, req=case_req, current_user=current_user, ip_address=ip_addr)

    # 2. Upload & Ingestion
    upload_resp, _ = await upload_service.process_upload(
        db=db,
        file=file,
        case_id=case_resp.id,
        patient_id=patient_id,
        benchmark_name=benchmark_name,
        current_user=current_user,
        ip_address=ip_addr
    )

    # 3. Predict (Stage 2)
    pred_resp = prediction_service.execute_prediction(
        db=db,
        upload_id=upload_resp.id,
        benchmark_name=benchmark_name,
        current_user=current_user,
        ip_address=ip_addr
    )

    # 4. Explain (Stage 4)
    explain_resp = explanation_service.generate_explanation(
        db=db,
        prediction_id=pred_resp.id,
        target_class=pred_resp.predicted_class_index,
        colormap="turbo",
        overlay_alpha=0.5,
        current_user=current_user,
        ip_address=ip_addr
    )

    return {
        "status": "success",
        "data": {
            "case_id": case_resp.id,
            "patient_id": patient_id,
            "benchmark": benchmark_name,
            "model_version": pred_resp.model_version,
            "prediction": {
                "predicted_class_index": pred_resp.predicted_class_index,
                "predicted_class_name": pred_resp.predicted_class_name,
                "confidence_score": pred_resp.confidence_score,
                "probabilities": pred_resp.probabilities
            },
            "quality_telemetry": pred_resp.quality_telemetry.__dict__ if pred_resp.quality_telemetry else None,
            "routing_telemetry": pred_resp.routing_telemetry.__dict__ if pred_resp.routing_telemetry else None,
            "explainability": explain_resp.visuals_base64,
            "explanation_id": explain_resp.id,
            "prediction_id": pred_resp.id,
            "upload_id": upload_resp.id,
            "created_at": pred_resp.created_at.isoformat()
        },
        "error": None,
        "timestamp": pred_resp.created_at.isoformat()
    }
