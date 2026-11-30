"""
Audit Log Query and Administrative Business Service for MedViTV2.
"""

from typing import Optional, List
from sqlalchemy.orm import Session

from backend.database.models import AuditLog
from backend.database.repository import AuditRepository
from backend.api.schemas.audit import AuditLogResponse, AuditLogListResponse


class AuditService:
    """
    Provides secure audit trail queries for administrative review.
    """

    @staticmethod
    def _to_audit_response(log: AuditLog) -> AuditLogResponse:
        return AuditLogResponse(
            id=log.id,
            action=log.action,
            resource_type=log.resource_type,
            resource_id=log.resource_id,
            user_id=log.user_id,
            details=log.details_json,
            ip_address=log.ip_address,
            timestamp=log.timestamp
        )

    @classmethod
    def list_logs(
        cls,
        db: Session,
        action_type: Optional[str] = None,
        resource_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> AuditLogListResponse:
        query = db.query(AuditLog).order_by(AuditLog.timestamp.desc())
        if action_type:
            query = query.filter(AuditLog.action == action_type)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)

        total = query.count()
        logs = query.offset(offset).limit(limit).all()

        return AuditLogListResponse(
            status="success",
            data=[cls._to_audit_response(l) for l in logs],
            total=total,
            limit=limit,
            offset=offset
        )


audit_service = AuditService()
