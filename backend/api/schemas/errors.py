"""
Standard API Error Envelope Schemas for MedViTV2 Clinical System.
Provides uniform error formatting without exposing stack traces or physical paths.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str = Field(..., description="Machine-readable uppercase error code, e.g. INVALID_IMAGE_FORMAT")
    message: str = Field(..., description="Safe human-readable explanation of the error")
    request_id: Optional[str] = Field(None, description="Correlation ID for request tracing")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Optional structured context details")


class APIErrorEnvelope(BaseModel):
    status: str = Field("error", description="Response status ('error')")
    data: Optional[Any] = Field(None, description="Null data on error")
    error: ErrorDetail = Field(..., description="Structured error details")
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp")
