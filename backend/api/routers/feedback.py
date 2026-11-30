"""
Doctor Review and Clinical Feedback Routers for MedViTV2 API Gateway.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, get_optional_current_user
from backend.database.models import User, Case
from backend.database.repository import CaseRepository
from backend.services.feedback_service import feedback_service
from backend.api.schemas.feedback import DoctorFeedbackRequest, DoctorFeedbackResponse

router = APIRouter(tags=["Doctor Review & Clinical Feedback"])


@router.post(
    "/api/v1/predictions/{prediction_id}/feedback",
    response_model=DoctorFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Clinician Review for Prediction"
)
def submit_prediction_feedback(
    prediction_id: str,
    req: DoctorFeedbackRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> DoctorFeedbackResponse:
    """Records clinician agreement, diagnostic rating, and qualitative comments."""
    ip_addr = request.client.host if request.client else None
    return feedback_service.submit_feedback(
        db=db,
        prediction_id=prediction_id,
        req=req,
        current_user=current_user,
        ip_address=ip_addr
    )


@router.post(
    "/api/v1/cases/{case_id}/feedback",
    response_model=DoctorFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Clinician Review Bound to Case"
)
def submit_case_feedback(
    case_id: str,
    req: DoctorFeedbackRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> DoctorFeedbackResponse:
    """Finds the primary prediction on a case and attaches the clinician review."""
    case = CaseRepository.get_by_id(db, case_id)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Case with ID '{case_id}' was not found"
        )
    if not case.predictions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Case '{case_id}' has no prediction records to attach feedback to"
        )

    pred_id = case.predictions[0].id
    ip_addr = request.client.host if request.client else None
    return feedback_service.submit_feedback(
        db=db,
        prediction_id=pred_id,
        req=req,
        current_user=current_user,
        ip_address=ip_addr
    )


@router.get(
    "/api/v1/predictions/{prediction_id}/feedback",
    response_model=List[DoctorFeedbackResponse],
    summary="List Feedback for Prediction"
)
def list_prediction_feedback(
    prediction_id: str,
    db: Session = Depends(get_db)
) -> List[DoctorFeedbackResponse]:
    """Retrieves all clinician feedback entries submitted for a prediction."""
    return feedback_service.list_feedback_for_prediction(db=db, prediction_id=prediction_id)


@router.get(
    "/api/v1/cases/{case_id}/feedback",
    response_model=List[DoctorFeedbackResponse],
    summary="List Feedback for Case"
)
def list_case_feedback(
    case_id: str,
    db: Session = Depends(get_db)
) -> List[DoctorFeedbackResponse]:
    """Retrieves all feedback entries recorded across all predictions in a case."""
    case = CaseRepository.get_by_id(db, case_id)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Case with ID '{case_id}' was not found"
        )

    all_fb = []
    for pred in case.predictions:
        all_fb.extend(feedback_service.list_feedback_for_prediction(db=db, prediction_id=pred.id))
    return all_fb
