"""
Medical Image Upload Routers for MedViTV2 API Gateway.
"""

from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, Request, status
from sqlalchemy.orm import Session

from backend.api.dependencies import get_db, get_optional_current_user
from backend.database.models import User
from backend.services.upload_service import upload_service
from backend.api.schemas.uploads import UploadResponse

router = APIRouter(tags=["Medical Image Upload & Ingestion"])


@router.post(
    "/api/v1/cases/{case_id}/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload Medical Image to Existing Case"
)
async def upload_image_for_case(
    case_id: str,
    request: Request,
    file: UploadFile = File(..., description="Medical image file (DICOM, NIfTI, PNG, JPEG, TIFF) <= 50MB"),
    benchmark_name: str = Form("pneumoniamnist", description="Benchmark identifier"),
    species: str = Form("human", description="Subject category (human, veterinary)"),
    patient_id: str = Form("ANON-CASE", description="De-identified patient ID"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> UploadResponse:
    """Ingests, standardizes, and stores a medical image bound to a specific case."""
    ip_addr = request.client.host if request.client else None
    resp, _ = await upload_service.process_upload(
        db=db,
        file=file,
        case_id=case_id,
        patient_id=patient_id,
        benchmark_name=benchmark_name,
        species=species,
        current_user=current_user,
        ip_address=ip_addr
    )
    return resp


@router.post(
    "/api/v1/uploads",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Direct Medical Image Upload"
)
async def upload_image_direct(
    request: Request,
    file: UploadFile = File(..., description="Medical image file <= 50MB"),
    benchmark_name: str = Form("pneumoniamnist", description="Benchmark identifier"),
    species: str = Form("human", description="Subject category (human, veterinary)"),
    patient_id: str = Form("ANON-CASE", description="De-identified patient ID"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> UploadResponse:
    """Directly uploads and ingests a medical image without an existing case wrapper."""
    ip_addr = request.client.host if request.client else None
    resp, _ = await upload_service.process_upload(
        db=db,
        file=file,
        case_id=None,
        patient_id=patient_id,
        benchmark_name=benchmark_name,
        species=species,
        current_user=current_user,
        ip_address=ip_addr
    )
    return resp


@router.get(
    "/api/v1/uploads/{upload_id}",
    response_model=UploadResponse,
    summary="Get Upload Record"
)
def get_upload_record(
    upload_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> UploadResponse:
    """Retrieves safe upload metadata without exposing physical disk locations."""
    return upload_service.get_upload(db=db, upload_id=upload_id, current_user=current_user)
