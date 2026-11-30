"""
Medical Image Upload Business Service for MedViTV2 Clinical System.
Orchestrates secure file receiving, size enforcement, Stage 3 IngestionPipeline, and DB persistence.
"""

from typing import Optional, Dict, Any, Tuple
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.models import Upload, User
from backend.database.repository import UploadRepository, CaseRepository, AuditRepository
from backend.ingestion.pipeline import IngestionPipeline, IngestionResult
from backend.ingestion.exceptions import (
    UnsupportedFileFormatException,
    CorruptedImageException,
    SecurityViolationException,
    IngestionException
)
from backend.api.schemas.uploads import UploadResponse

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB limit


class UploadService:
    """
    Handles secure medical image upload, validation, Stage 3 ingestion, and record indexing.
    """

    def __init__(self, ingestion_pipeline: Optional[IngestionPipeline] = None):
        self.pipeline = ingestion_pipeline or IngestionPipeline()

    @staticmethod
    def _to_upload_response(upload: Upload) -> UploadResponse:
        return UploadResponse(
            id=upload.id,
            case_id=upload.case_id,
            patient_id=upload.patient_id or "ANON-CASE",
            filename=upload.filename,
            format=upload.format,
            species=upload.species or "human",
            modality=upload.modality or "Radiography",
            body_part=upload.body_part or "Thorax",
            file_size_bytes=upload.file_size_bytes,
            sha256_hash=upload.sha256_hash,
            mime_type=upload.mime_type or "image/png",
            is_dicom=upload.is_dicom,
            created_at=upload.created_at
        )

    async def process_upload(
        self,
        db: Session,
        file: UploadFile,
        case_id: Optional[str] = None,
        patient_id: str = "ANON-CASE",
        benchmark_name: str = "pneumoniamnist",
        species: str = "human",
        current_user: Optional[User] = None,
        ip_address: Optional[str] = None
    ) -> Tuple[UploadResponse, IngestionResult]:
        """
        Receives an uploaded file, enforces size/format security, invokes Stage 3 IngestionPipeline,
        and saves physical storage + database records.
        """
        # Validate case existence if case_id provided
        if case_id:
            case = CaseRepository.get_by_id(db, case_id)
            if not case:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Target case '{case_id}' does not exist"
                )

        # Read file contents with size enforcement
        content = await file.read()
        file_size = len(content)
        if file_size > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Uploaded file size ({file_size / (1024*1024):.1f} MB) exceeds maximum allowed limit (50 MB)"
            )
        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty (0 bytes)"
            )

        filename = file.filename or "uploaded_image.png"

        try:
            ingestion_res = self.pipeline.process(
                data=content,
                filename=filename,
                benchmark_id=benchmark_name,
                species=species,
                case_id=case_id,
                patient_id=patient_id,
                persist_to_storage=True,
                persist_to_db=True,
                db_session=db
            )
        except SecurityViolationException as sve:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Security validation failed: {str(sve)}"
            )
        except UnsupportedFileFormatException as ufe:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported file format: {str(ufe)}"
            )
        except (CorruptedImageException, IngestionException) as ie:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image ingestion failed: {str(ie)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Internal error during image ingestion: {str(e)}"
            )

        upload_record = UploadRepository.get_by_id(db, ingestion_res.upload_id)
        if not upload_record:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Upload record persistence failed"
            )

        AuditRepository.log_event(
            db=db,
            action="IMAGE_UPLOADED",
            resource_type="UPLOAD",
            resource_id=upload_record.id,
            user_id=current_user.id if current_user else None,
            details={
                "format": upload_record.format,
                "file_size_bytes": upload_record.file_size_bytes,
                "sha256": upload_record.sha256_hash,
                "case_id": case_id
            },
            ip_address=ip_address
        )

        return self._to_upload_response(upload_record), ingestion_res

    def get_upload(self, db: Session, upload_id: str, current_user: Optional[User] = None) -> UploadResponse:
        upload = UploadRepository.get_by_id(db, upload_id)
        if not upload:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Upload with ID '{upload_id}' was not found"
            )
        return self._to_upload_response(upload)


upload_service = UploadService()
