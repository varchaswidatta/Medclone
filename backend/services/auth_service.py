"""
Authentication and Cryptographic Security Service for MedViTV2.
Provides zero-dependency PBKDF2 password hashing and HMAC-SHA256 signed JWT tokens.
"""

import os
import json
import time
import hmac
import hashlib
import secrets
import base64
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session

from backend.database.models import User
from backend.database.repository import UserRepository, AuditRepository
from backend.api.schemas.auth import UserRegisterRequest, TokenResponse, UserResponse


JWT_SECRET = os.getenv("JWT_SECRET", "medvitv2-clinical-local-secret-key-2026-prod-gate")
JWT_ALGORITHM = "HS256"
DEFAULT_TOKEN_EXPIRY_SECONDS = int(os.getenv("JWT_EXPIRY_SECONDS", "86400"))  # 24 hours
PBKDF2_ITERATIONS = 100_000


class AuthService:
    """
    Handles secure password hashing, token lifecycle, and clinician authentication.
    Restricted to Phase 4 approved roles: DOCTOR and ADMIN.
    """

    @staticmethod
    def hash_password(password: str) -> str:
        """Hashes a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
        salt = secrets.token_hex(16)
        key = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            PBKDF2_ITERATIONS
        )
        return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${key.hex()}"

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verifies a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
        if not hashed_password or not hashed_password.startswith("pbkdf2_sha256$"):
            return False
        parts = hashed_password.split("$")
        if len(parts) != 4:
            return False
        iterations = int(parts[1])
        salt = parts[2]
        expected_hex = parts[3]
        calculated_key = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations
        )
        return hmac.compare_digest(calculated_key.hex(), expected_hex)

    @classmethod
    def create_access_token(
        cls,
        user_id: str,
        username: str,
        role: str,
        expires_in_seconds: int = DEFAULT_TOKEN_EXPIRY_SECONDS
    ) -> str:
        """Creates a signed HMAC-SHA256 Bearer JWT token."""
        header = {"alg": JWT_ALGORITHM, "typ": "JWT"}
        now = int(time.time())
        payload = {
            "sub": user_id,
            "username": username,
            "role": role,
            "iat": now,
            "exp": now + expires_in_seconds
        }
        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        signature_input = f"{header_b64}.{payload_b64}".encode()
        sig = hmac.new(JWT_SECRET.encode(), signature_input, hashlib.sha256).digest()
        sig_b64 = base64.urlsafe_b64encode(sig).decode().rstrip("=")
        return f"{header_b64}.{payload_b64}.{sig_b64}"

    @classmethod
    def verify_token(cls, token: str) -> Optional[Dict[str, Any]]:
        """Verifies a signed token and returns the payload if valid and not expired."""
        try:
            parts = token.strip().split(".")
            if len(parts) != 3:
                return None
            header_b64, payload_b64, sig_b64 = parts

            # Pad base64 strings
            def pad(s: str) -> str:
                return s + "=" * ((4 - len(s) % 4) % 4)

            # Verify signature
            signature_input = f"{header_b64}.{payload_b64}".encode()
            expected_sig = hmac.new(JWT_SECRET.encode(), signature_input, hashlib.sha256).digest()
            provided_sig = base64.urlsafe_b64decode(pad(sig_b64))
            if not hmac.compare_digest(expected_sig, provided_sig):
                return None

            payload = json.loads(base64.urlsafe_b64decode(pad(payload_b64)).decode())
            now = int(time.time())
            if payload.get("exp", 0) < now:
                return None  # Expired
            return payload
        except Exception:
            return None

    @classmethod
    def register_user(cls, db: Session, req: UserRegisterRequest, ip_address: Optional[str] = None) -> User:
        """Registers a new clinician in the database."""
        # Check existing username
        if UserRepository.get_by_username(db, req.username):
            raise ValueError(f"Username '{req.username}' is already registered")
        # Check existing email
        existing_email = db.query(User).filter(User.email == req.email).first()
        if existing_email:
            raise ValueError(f"Email '{req.email}' is already registered")

        hashed_pw = cls.hash_password(req.password)
        user = UserRepository.create(
            db=db,
            username=req.username,
            email=req.email,
            full_name=req.full_name,
            role=req.role,
            hashed_password=hashed_pw,
            license_number=req.license_number
        )

        AuditRepository.log_event(
            db=db,
            action="USER_REGISTERED",
            resource_type="AUTH",
            resource_id=user.id,
            user_id=user.id,
            details={"username": user.username, "role": user.role},
            ip_address=ip_address
        )
        return user

    @classmethod
    def authenticate_user(
        cls,
        db: Session,
        username_or_email: str,
        plain_password: str,
        ip_address: Optional[str] = None
    ) -> Tuple[User, TokenResponse]:
        """Authenticates clinician credentials and generates an access token."""
        user = db.query(User).filter(
            (User.username == username_or_email) | (User.email == username_or_email)
        ).first()

        if not user or not user.is_active or not cls.verify_password(plain_password, user.hashed_password):
            AuditRepository.log_event(
                db=db,
                action="LOGIN_FAILED",
                resource_type="AUTH",
                resource_id=None,
                user_id=user.id if user else None,
                details={"attempted_identifier": username_or_email},
                ip_address=ip_address
            )
            raise PermissionError("Invalid username or password")

        token_str = cls.create_access_token(
            user_id=user.id,
            username=user.username,
            role=user.role,
            expires_in_seconds=DEFAULT_TOKEN_EXPIRY_SECONDS
        )

        AuditRepository.log_event(
            db=db,
            action="LOGIN_SUCCESS",
            resource_type="AUTH",
            resource_id=user.id,
            user_id=user.id,
            details={"username": user.username, "role": user.role},
            ip_address=ip_address
        )

        token_resp = TokenResponse(
            access_token=token_str,
            token_type="bearer",
            expires_in_seconds=DEFAULT_TOKEN_EXPIRY_SECONDS,
            user_id=user.id,
            username=user.username,
            role=user.role
        )
        return user, token_resp


auth_service = AuthService()
