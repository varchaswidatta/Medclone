"""
Pydantic Schemas Package for MedViTV2 API Gateway.
"""

from backend.api.schemas.errors import ErrorDetail, APIErrorEnvelope
from backend.api.schemas.auth import (
    UserRegisterRequest, UserLoginRequest, TokenResponse, UserResponse
)
from backend.api.schemas.cases import (
    CaseCreateRequest, CaseUpdateRequest, CaseResponse, CaseListResponse
)
from backend.api.schemas.uploads import UploadResponse
from backend.api.schemas.predictions import (
    PredictionRequest, PredictionResponse, RoutingTelemetryResponse,
    QualityTelemetryResponse, ModelBenchmarkInfo
)
from backend.api.schemas.explanations import ExplanationRequest, ExplanationResponse
from backend.api.schemas.feedback import DoctorFeedbackRequest, DoctorFeedbackResponse
from backend.api.schemas.audit import AuditLogResponse, AuditLogListResponse
from backend.api.schemas.health import HealthResponse, LivenessResponse, ReadinessResponse

__all__ = [
    "ErrorDetail", "APIErrorEnvelope",
    "UserRegisterRequest", "UserLoginRequest", "TokenResponse", "UserResponse",
    "CaseCreateRequest", "CaseUpdateRequest", "CaseResponse", "CaseListResponse",
    "UploadResponse",
    "PredictionRequest", "PredictionResponse", "RoutingTelemetryResponse",
    "QualityTelemetryResponse", "ModelBenchmarkInfo",
    "ExplanationRequest", "ExplanationResponse",
    "DoctorFeedbackRequest", "DoctorFeedbackResponse",
    "AuditLogResponse", "AuditLogListResponse",
    "HealthResponse", "LivenessResponse", "ReadinessResponse"
]
