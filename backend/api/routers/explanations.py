"""
Multi-Branch Grad-CAM & Quad-CAM Explainability Routers for MedViTV2 API Gateway.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, get_optional_current_user
from backend.database.models import User, Case, Prediction, Explanation
from backend.database.repository import CaseRepository
from backend.services.explanation_service import explanation_service
from backend.api.schemas.explanations import ExplanationRequest, ExplanationResponse

router = APIRouter(tags=["Multi-Branch Grad-CAM & Quad-CAM Explainability"])


@router.post(
    "/api/v1/predictions/{prediction_id}/explain",
    response_model=ExplanationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate Multi-Branch Grad-CAM & Quad-CAM Artifacts"
)
async def generate_explanation(
    prediction_id: str,
    req: ExplanationRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> ExplanationResponse:
    """
    Computes isolated class activation maps across Local (DiNA), Global (KAN/E-MHSA),
    and Adaptive Fused pathways for the specified prediction and target class.
    """
    ip_addr = request.client.host if request.client else None
    return explanation_service.generate_explanation(
        db=db,
        prediction_id=prediction_id,
        target_class=req.target_class,
        colormap=req.colormap,
        overlay_alpha=req.overlay_alpha,
        current_user=current_user,
        ip_address=ip_addr
    )


@router.get(
    "/api/v1/explanations/{explanation_id}",
    response_model=ExplanationResponse,
    summary="Get Explanation Metadata"
)
def get_explanation_details(
    explanation_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> ExplanationResponse:
    """Retrieves explanation metadata and artifact access URLs."""
    return explanation_service.get_explanation(db=db, explanation_id=explanation_id, current_user=current_user)


@router.get(
    "/api/v1/explanations/{explanation_id}/artifacts/{artifact_type}",
    summary="Securely Stream Quad-CAM PNG Artifact"
)
def stream_explanation_artifact(
    explanation_id: str,
    artifact_type: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> Response:
    """
    Securely streams the requested PNG artifact (fused, local, global, composite, input).
    Validates identity and resolves paths through the storage manager; blocks path traversal.
    """
    return explanation_service.stream_artifact(
        db=db,
        explanation_id=explanation_id,
        artifact_type=artifact_type,
        current_user=current_user
    )


@router.get(
    "/api/v1/cases/{case_id}/explanations",
    summary="List Explanations for a Case"
)
def list_case_explanations(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """Lists all Multi-Branch Grad-CAM explanation artifacts associated with a case."""
    case = CaseRepository.get_by_id(db, case_id)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Case with ID '{case_id}' was not found"
        )

    results = []
    for pred in case.predictions:
        if pred.explanations:
            resp = explanation_service.get_explanation(db=db, explanation_id=pred.explanations.id, current_user=current_user)
            results.append(resp)

    return {
        "case_id": case_id,
        "explanations": results
    }
