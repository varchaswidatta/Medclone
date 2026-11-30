"""
Audit Log Schemas for MedViTV2 Administrative Review.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class AuditLogResponse(BaseModel):
    id: str = Field(..., description="Audit Log UUID")
    action: str = Field(..., description="Action name, e.g. CASE_CREATED, PREDICTION_EXECUTED")
    resource_type: str = Field(..., description="Affected resource type (CASE, UPLOAD, PREDICTION, EXPLANATION, AUTH)")
    resource_id: Optional[str] = Field(None, description="Resource UUID")
    user_id: Optional[str] = Field(None, description="Initiating User UUID")
    details: Optional[Dict[str, Any]] = Field(None, description="Sanitized event details")
    ip_address: Optional[str] = Field(None, description="Client IP address")
    timestamp: datetime = Field(..., description="Event timestamp")


class AuditLogListResponse(BaseModel):
    status: str = "success"
    data: List[AuditLogResponse] = Field(..., description="Audit log entries")
    total: int = Field(..., description="Total matching logs")
    limit: int = Field(..., description="Page limit")
    offset: int = Field(..., description="Page offset")
