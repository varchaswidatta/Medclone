"""
Case Management Business Service for MedViTV2 Clinical Platform.
"""

from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.database.models import Case, User
from backend.database.repository import CaseRepository, AuditRepository
from backend.api.schemas.cases import CaseCreateRequest, CaseUpdateRequest, CaseResponse, CaseListResponse


class CaseService:
    """
    Orchestrates clinical study creation, query pagination, and status transitions.
    """

    @staticmethod
    def _to_case_response(case: Case) -> CaseResponse:
        uploads_count = len(case.uploads) if case.uploads else 0
        predictions_count = len(case.predictions) if case.predictions else 0
        return CaseResponse(
            id=case.id,
            patient_synthetic_id=case.patient_synthetic_id,
            modality=case.modality,
            body_part=case.body_part,
            patient_age=case.patient_age,
            patient_sex=case.patient_sex,
            clinical_notes=case.clinical_notes,
            status=case.status,
            created_by=case.created_by,
            created_at=case.created_at,
            updated_at=case.updated_at,
            uploads_count=uploads_count,
            predictions_count=predictions_count
        )

    @classmethod
    def create_case(
        cls,
        db: Session,
        req: CaseCreateRequest,
        current_user: Optional[User] = None,
        ip_address: Optional[str] = None
    ) -> CaseResponse:
        case = CaseRepository.create(
            db=db,
            patient_synthetic_id=req.patient_synthetic_id,
            modality=req.modality,
            body_part=req.body_part,
            patient_age=req.patient_age,
            patient_sex=req.patient_sex,
            clinical_notes=req.clinical_notes,
            created_by=current_user.id if current_user else None
        )

        AuditRepository.log_event(
            db=db,
            action="CASE_CREATED",
            resource_type="CASE",
            resource_id=case.id,
            user_id=current_user.id if current_user else None,
            details={"patient_synthetic_id": case.patient_synthetic_id, "modality": case.modality},
            ip_address=ip_address
        )
        return cls._to_case_response(case)

    @classmethod
    def get_case(
        cls,
        db: Session,
        case_id: str,
        current_user: Optional[User] = None
    ) -> CaseResponse:
        case = CaseRepository.get_by_id(db, case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case with ID '{case_id}' was not found"
            )
        return cls._to_case_response(case)

    @classmethod
    def list_cases(
        cls,
        db: Session,
        case_status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        current_user: Optional[User] = None
    ) -> CaseListResponse:
        cases = CaseRepository.list_cases(db, status=case_status, limit=limit, offset=offset)
        total_query = db.query(Case)
        if case_status:
            total_query = total_query.filter(Case.status == case_status)
        total = total_query.count()

        return CaseListResponse(
            status="success",
            data=[cls._to_case_response(c) for c in cases],
            total=total,
            limit=limit,
            offset=offset
        )

    @classmethod
    def update_case_status(
        cls,
        db: Session,
        case_id: str,
        req: CaseUpdateRequest,
        current_user: Optional[User] = None,
        ip_address: Optional[str] = None
    ) -> CaseResponse:
        case = CaseRepository.get_by_id(db, case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case with ID '{case_id}' was not found"
            )

        if req.status:
            case.status = req.status
        if req.clinical_notes is not None:
            case.clinical_notes = req.clinical_notes

        db.commit()
        db.refresh(case)

        AuditRepository.log_event(
            db=db,
            action="CASE_UPDATED",
            resource_type="CASE",
            resource_id=case.id,
            user_id=current_user.id if current_user else None,
            details={"status": case.status},
            ip_address=ip_address
        )
        return cls._to_case_response(case)


case_service = CaseService()
