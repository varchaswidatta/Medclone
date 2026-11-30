"""
FastAPI Dependency Providers for MedViTV2 API Gateway.
Provides database session injection, JWT authentication, and role-based authorization.
"""

from typing import Generator, Optional, Callable
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from backend.database.session import SessionLocal
from backend.database.models import User
from backend.database.repository import UserRepository
from backend.services.auth_service import auth_service

security_scheme = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency yielding a scoped SQLAlchemy session with lifecycle management.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    FastAPI dependency resolving the authenticated clinician from the Bearer token.
    Enforces Phase 4 security standards; raises HTTP 401 on invalid/expired credentials.
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    payload = auth_service.verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, malformed, or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    user = UserRepository.get_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or no longer exists",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Resolves authenticated user if valid token is provided; returns None for guest/anonymous calls.
    """
    if not credentials or not credentials.credentials:
        return None
    payload = auth_service.verify_token(credentials.credentials)
    if not payload:
        return None
    user_id = payload.get("sub")
    return UserRepository.get_by_id(db, user_id)


def require_role(required_role: str) -> Callable[[User], User]:
    """
    FastAPI dependency factory enforcing server-side role-based access control (RBAC).
    Permits the specific role or an ADMIN override.
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_role = current_user.role.upper()
        target_role = required_role.upper()
        if user_role != target_role and user_role != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: requires '{target_role}' role (current: '{user_role}')"
            )
        return current_user

    return role_checker
