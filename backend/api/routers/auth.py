"""
Authentication & Clinician Identity Endpoints for MedViTV2 API Gateway.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, get_current_user
from backend.database.models import User
from backend.services.auth_service import auth_service
from backend.api.schemas.auth import (
    UserRegisterRequest, UserLoginRequest, TokenResponse, UserResponse
)

router = APIRouter(prefix="/api/v1/auth", tags=["Clinician Authentication & Security"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="Register Clinician Account")
def register_user(
    req: UserRegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
) -> UserResponse:
    """Registers a new clinician account (role restricted to DOCTOR or ADMIN)."""
    ip_addr = request.client.host if request.client else None
    try:
        user = auth_service.register_user(db=db, req=req, ip_address=ip_addr)
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(ve)
        )
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        license_number=user.license_number,
        is_active=user.is_active,
        created_at=user.created_at
    )


@router.post("/login", response_model=TokenResponse, summary="Authenticate & Issue Bearer JWT")
def login(
    req: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db)
) -> TokenResponse:
    """Authenticates username/email and password; issues HMAC-SHA256 signed Bearer token."""
    ip_addr = request.client.host if request.client else None
    try:
        user, token_resp = auth_service.authenticate_user(
            db=db,
            username_or_email=req.username,
            plain_password=req.password,
            ip_address=ip_addr
        )
    except PermissionError as pe:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(pe),
            headers={"WWW-Authenticate": "Bearer"}
        )
    return token_resp


@router.get("/me", response_model=UserResponse, summary="Get Current Clinician Profile")
def get_current_user_profile(
    current_user: User = Depends(get_current_user)
) -> UserResponse:
    """Returns profile information for the authenticated clinician."""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        license_number=current_user.license_number,
        is_active=current_user.is_active,
        created_at=current_user.created_at
    )
