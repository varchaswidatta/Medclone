"""
FastAPI Endpoints for Automated Two-Page Clinical PDF Reports.
Provides endpoints for report generation, metadata inspection, and secure PDF artifact streaming.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, get_optional_current_user
from backend.database.models import User
from backend.reporting.schemas import ReportCreateRequest, ReportResponse
from backend.reporting.report_service import report_service

router = APIRouter(tags=["Clinical Reports"])


@router.post(
    "/api/v1/reports/generate",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate Two-Page Clinical Report"
)
async def generate_report(
    req: ReportCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> ReportResponse:
    """
    Generates a publication-grade two-page clinical PDF report for a completed prediction.
    Renders input scan, prediction probabilities, image quality metrics, routing telemetry,
    and Quad-CAM explainability artifacts.
    """
    ip_addr = request.client.host if request.client else None
    return report_service.generate_report(
        db=db,
        req=req,
        current_user=current_user,
        ip_address=ip_addr
    )


@router.get(
    "/api/v1/reports/{report_id}",
    response_model=ReportResponse,
    summary="Get Clinical Report Metadata"
)
async def get_report(
    report_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> ReportResponse:
    """Retrieves metadata for a specific clinical report by UUID."""
    ip_addr = request.client.host if request.client else None
    return report_service.get_report(
        db=db,
        report_id=report_id,
        current_user=current_user,
        ip_address=ip_addr
    )


@router.get(
    "/api/v1/reports/{report_id}/artifact",
    summary="Download Clinical Report PDF Artifact",
    response_class=FileResponse
)
async def download_report_artifact(
    report_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """Streams the raw binary two-page PDF report file."""
    ip_addr = request.client.host if request.client else None
    file_path, filename = report_service.get_report_artifact(
        db=db,
        report_id=report_id,
        current_user=current_user,
        ip_address=ip_addr
    )
    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=filename
    )


@router.get(
    "/api/v1/reports/case/{case_id}",
    response_model=List[ReportResponse],
    summary="List Reports for Clinical Case"
)
async def list_reports_for_case(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> List[ReportResponse]:
    """Retrieves all clinical report versions associated with a given case."""
    return report_service.list_reports_for_case(
        db=db,
        case_id=case_id,
        current_user=current_user
    )
