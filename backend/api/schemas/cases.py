"""
Case Management & Clinical Study Registry Schemas for MedViTV2.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class CaseCreateRequest(BaseModel):
    patient_synthetic_id: str = Field("ANON-CASE", description="De-identified synthetic patient/case code")
    modality: str = Field("Radiography", description="Imaging modality (Radiography, MRI, CT, Fundus)")
    body_part: str = Field("Thorax", description="Anatomical site")
    patient_age: Optional[int] = Field(None, ge=0, le=150, description="Patient age (optional)")
    patient_sex: Optional[str] = Field(None, description="Patient sex (M, F, OTHER)")
    clinical_notes: Optional[str] = Field(None, description="Clinical triage notes")


class CaseUpdateRequest(BaseModel):
    status: Optional[str] = Field(None, description="New status (ACTIVE, REVIEWED, ARCHIVED)")
    clinical_notes: Optional[str] = Field(None, description="Updated clinical notes")


class CaseResponse(BaseModel):
    id: str = Field(..., description="Case UUID")
    patient_synthetic_id: str = Field(..., description="De-identified patient ID")
    modality: str = Field(..., description="Imaging modality")
    body_part: str = Field(..., description="Anatomical body part")
    patient_age: Optional[int] = Field(None, description="Patient age")
    patient_sex: Optional[str] = Field(None, description="Patient sex")
    clinical_notes: Optional[str] = Field(None, description="Clinical notes")
    status: str = Field(..., description="Case status (ACTIVE, REVIEWED, ARCHIVED)")
    created_by: Optional[str] = Field(None, description="Author user UUID")
    created_at: datetime = Field(..., description="Creation UTC timestamp")
    updated_at: datetime = Field(..., description="Last update UTC timestamp")
    uploads_count: int = Field(0, description="Number of associated image uploads")
    predictions_count: int = Field(0, description="Number of associated predictions")


class CaseListResponse(BaseModel):
    status: str = "success"
    data: List[CaseResponse] = Field(..., description="List of clinical cases")
    total: int = Field(..., description="Total matching cases count")
    limit: int = Field(..., description="Page limit")
    offset: int = Field(..., description="Page offset")
