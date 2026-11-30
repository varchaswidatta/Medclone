"""
Audit Trail & Administrative Review Routers for MedViTV2 API Gateway.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, require_role, get_optional_current_user
from backend.database.models import User
from backend.services.audit_service import audit_service
from backend.api.schemas.audit import AuditLogListResponse

router = APIRouter(prefix="/api/v1/audit", tags=["Audit Trail & Administrative Review"])


@router.get(
    "/logs",
    response_model=AuditLogListResponse,
    summary="Query System Audit Trail"
)
def get_audit_logs(
    action_type: Optional[str] = Query(None, alias="action", description="Filter by event action (e.g. CASE_CREATED, PREDICTION_EXECUTED)"),
    resource_type: Optional[str] = Query(None, alias="resource", description="Filter by resource (CASE, UPLOAD, PREDICTION, EXPLANATION, AUTH)"),
    limit: int = Query(100, ge=1, le=500, description="Page limit"),
    offset: int = Query(0, ge=0, description="Page offset"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> AuditLogListResponse:
    """Queries immutable system audit trail logs for administrative review and security monitoring."""
    return audit_service.list_logs(
        db=db,
        action_type=action_type,
        resource_type=resource_type,
        limit=limit,
        offset=offset
    )
