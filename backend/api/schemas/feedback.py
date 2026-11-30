"""
Doctor Review and Feedback Schemas for MedViTV2 Clinical System.
"""

from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime


class DoctorFeedbackRequest(BaseModel):
    agrees_with_ai: bool = Field(..., description="Clinician agreement flag with AI prediction")
    diagnostic_accuracy_rating: int = Field(5, ge=1, le=5, description="Diagnostic accuracy rating (1..5 stars)")
    localization_rating: int = Field(5, ge=1, le=5, description="Grad-CAM localization quality (1..5 stars)")
    routing_utility_rating: int = Field(5, ge=1, le=5, description="Routing telemetry clinical utility (1..5 stars)")
    clinical_comments: Optional[str] = Field(None, description="Qualitative clinician commentary")
    corrected_diagnosis: Optional[str] = Field(None, description="Corrected clinical diagnosis if disagreeing")


class DoctorFeedbackResponse(BaseModel):
    id: str = Field(..., description="Feedback UUID")
    prediction_id: str = Field(..., description="Associated Prediction UUID")
    doctor_name: str = Field(..., description="Reviewing clinician name")
    agrees_with_ai: bool = Field(..., description="Agreement flag")
    diagnostic_accuracy_rating: int = Field(..., description="Diagnostic accuracy score")
    localization_rating: int = Field(..., description="Localization quality score")
    routing_utility_rating: int = Field(..., description="Routing utility score")
    clinical_comments: Optional[str] = Field(None, description="Clinician comments")
    corrected_diagnosis: Optional[str] = Field(None, description="Corrected diagnosis")
    created_at: datetime = Field(..., description="Submission UTC timestamp")
