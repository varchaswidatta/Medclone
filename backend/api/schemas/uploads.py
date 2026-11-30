"""
Upload Record Schemas for MedViTV2 Clinical System.
Provides safe identifiers and ingestion metadata without leaking physical filesystem paths.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class UploadResponse(BaseModel):
    id: str = Field(..., description="Upload UUID")
    case_id: Optional[str] = Field(None, description="Associated Case UUID")
    patient_id: str = Field(..., description="De-identified patient ID")
    filename: str = Field(..., description="Sanitized uploaded filename")
    format: str = Field(..., description="Detected format (PNG, JPEG, TIFF, DICOM, NIfTI)")
    species: str = Field("human", description="Subject category (human, veterinary)")
    modality: str = Field(..., description="Imaging modality")
    body_part: str = Field(..., description="Anatomical region")
    file_size_bytes: int = Field(..., description="File size in bytes")
    sha256_hash: Optional[str] = Field(None, description="SHA-256 integrity digest")
    mime_type: str = Field(..., description="Validated MIME type")
    is_dicom: bool = Field(False, description="DICOM medical image flag")
    created_at: datetime = Field(..., description="Ingestion UTC timestamp")
