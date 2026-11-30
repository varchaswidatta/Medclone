"""
Doctor Feedback and Clinical Rating Business Service for MedViTV2.
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.database.models import DoctorFeedback, Prediction, User
from backend.database.repository import FeedbackRepository, PredictionRepository, AuditRepository
from backend.api.schemas.feedback import DoctorFeedbackRequest, DoctorFeedbackResponse


class FeedbackService:
    """
    Handles clinician feedback submissions, diagnostic accuracy ratings, and audit logging.
    """

    @staticmethod
    def _to_feedback_response(fb: DoctorFeedback) -> DoctorFeedbackResponse:
        return DoctorFeedbackResponse(
            id=fb.id,
            prediction_id=fb.prediction_id,
            doctor_name=fb.doctor_name,
            agrees_with_ai=fb.agrees_with_ai,
            diagnostic_accuracy_rating=fb.diagnostic_accuracy_rating,
            localization_rating=fb.localization_rating,
            routing_utility_rating=fb.routing_utility_rating,
            clinical_comments=fb.clinical_comments,
            corrected_diagnosis=fb.corrected_diagnosis,
            created_at=fb.created_at
        )

    @classmethod
    def submit_feedback(
        cls,
        db: Session,
        prediction_id: str,
        req: DoctorFeedbackRequest,
        current_user: Optional[User] = None,
        ip_address: Optional[str] = None
    ) -> DoctorFeedbackResponse:
        pred = PredictionRepository.get_by_id(db, prediction_id)
        if not pred:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Prediction with ID '{prediction_id}' was not found"
            )

        doctor_name = current_user.full_name if current_user else "Reviewing Physician"

        fb = FeedbackRepository.create(
            db=db,
            prediction_id=prediction_id,
            user_id=current_user.id if current_user else None,
            doctor_name=doctor_name,
            agrees_with_ai=req.agrees_with_ai,
            accuracy_rating=req.diagnostic_accuracy_rating,
            localization_rating=req.localization_rating,
            routing_rating=req.routing_utility_rating,
            clinical_comments=req.clinical_comments,
            corrected_diagnosis=req.corrected_diagnosis
        )

        AuditRepository.log_event(
            db=db,
            action="FEEDBACK_SUBMITTED",
            resource_type="FEEDBACK",
            resource_id=fb.id,
            user_id=current_user.id if current_user else None,
            details={
                "prediction_id": prediction_id,
                "agrees_with_ai": req.agrees_with_ai,
                "accuracy_rating": req.diagnostic_accuracy_rating
            },
            ip_address=ip_address
        )

        return cls._to_feedback_response(fb)

    @classmethod
    def list_feedback_for_prediction(
        cls,
        db: Session,
        prediction_id: str
    ) -> List[DoctorFeedbackResponse]:
        pred = PredictionRepository.get_by_id(db, prediction_id)
        if not pred:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Prediction with ID '{prediction_id}' was not found"
            )
        entries = pred.feedback_entries or []
        return [cls._to_feedback_response(fb) for fb in entries]


feedback_service = FeedbackService()
