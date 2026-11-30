"""
API Routers Package for MedViTV2 Clinical Gateway.
"""

from backend.api.routers.health import router as health_router
from backend.api.routers.auth import router as auth_router
from backend.api.routers.cases import router as cases_router
from backend.api.routers.uploads import router as uploads_router
from backend.api.routers.predictions import router as predictions_router
from backend.api.routers.explanations import router as explanations_router
from backend.api.routers.models import router as models_router
from backend.api.routers.feedback import router as feedback_router
from backend.api.routers.audit import router as audit_router
from backend.api.routers.reports import router as reports_router

__all__ = [
    "health_router",
    "auth_router",
    "cases_router",
    "uploads_router",
    "predictions_router",
    "explanations_router",
    "models_router",
    "feedback_router",
    "audit_router",
    "reports_router"
]

