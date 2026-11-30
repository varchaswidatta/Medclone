"""
Authentication and User Account Schemas for MedViTV2 Clinical System.
Restricted strictly to Phase 4 approved roles: DOCTOR and ADMIN.
"""

from typing import Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="Unique username")
    email: str = Field(..., min_length=5, max_length=255, description="Clinician email address")
    password: str = Field(..., min_length=8, description="Account password (min 8 characters)")
    full_name: str = Field(..., min_length=2, max_length=150, description="Full clinician name")
    role: Literal["DOCTOR", "ADMIN"] = Field("DOCTOR", description="Phase 4 approved role (DOCTOR or ADMIN)")
    license_number: Optional[str] = Field(None, description="Medical/Veterinary license number")


class UserLoginRequest(BaseModel):
    username: str = Field(..., description="Username or email")
    password: str = Field(..., description="Account password")


class TokenResponse(BaseModel):
    access_token: str = Field(..., description="Signed Bearer JWT token")
    token_type: str = Field("bearer", description="Token type")
    expires_in_seconds: int = Field(..., description="Token lifespan in seconds")
    user_id: str = Field(..., description="User UUID")
    username: str = Field(..., description="Username")
    role: str = Field(..., description="User role (DOCTOR or ADMIN)")


class UserResponse(BaseModel):
    id: str = Field(..., description="User UUID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    full_name: str = Field(..., description="Full clinician name")
    role: str = Field(..., description="Role (DOCTOR or ADMIN)")
    license_number: Optional[str] = Field(None, description="License number")
    is_active: bool = Field(True, description="Account active status")
    created_at: datetime = Field(..., description="Account creation timestamp")
