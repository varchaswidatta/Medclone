"""
Pydantic Schemas for Clinical PDF Reporting Pipeline.
Defines data structures for report generation requests, report metadata responses,
and structured intermediate report data models.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ReportCreateRequest(BaseModel):
    """Request payload for generating an automated two-page clinical report."""
    prediction_id: str = Field(..., description="Target prediction UUID")
    case_id: Optional[str] = Field(None, description="Optional associated clinical case UUID")
    doctor_notes: Optional[str] = Field(None, max_length=2000, description="Optional clinician observations")
    doctor_name: Optional[str] = Field(None, max_length=255, description="Clinician name")
    doctor_license: Optional[str] = Field(None, max_length=100, description="Medical license identifier")
    status: str = Field("draft", description="Report lifecycle status (draft, reviewed, approved)")
    version: str = Field("1.0", description="Report document version tag")


class ReportResponse(BaseModel):
    """Structured response containing clinical report metadata."""
    id: str = Field(..., description="Report UUIDv4 identifier")
    case_id: Optional[str] = Field(None, description="Associated Case UUID")
    prediction_id: str = Field(..., description="Associated Prediction UUID")
    user_id: Optional[str] = Field(None, description="Clinician User UUID")
    
    version: str = Field("1.0", description="Report version tag")
    status: str = Field("draft", description="Report status (draft, reviewed, approved)")
    
    doctor_name: Optional[str] = Field("AI Decision Support", description="Doctor or author name")
    doctor_license: Optional[str] = Field(None, description="Doctor license number")
    doctor_notes: Optional[str] = Field(None, description="Doctor notes")
    
    final_diagnosis: str = Field(..., description="Model predicted finding or clinician diagnosis")
    final_severity: str = Field("Moderate", description="Severity classification")
    
    file_size_bytes: int = Field(0, description="Size of generated PDF in bytes")
    sha256_checksum: Optional[str] = Field(None, description="SHA-256 checksum of generated PDF artifact")
    
    signed_at: Optional[datetime] = Field(None, description="Timestamp of clinical sign-off")
    created_at: datetime = Field(..., description="Report generation timestamp")

    model_config = ConfigDict(from_attributes=True)


class StageRoutingInfo(BaseModel):
    """Routing weights for an individual hierarchical stage."""
    stage_index: int
    stage_name: str
    alpha_local: float
    beta_global: float
    is_simplex_valid: bool = True


class ReportDataModel(BaseModel):
    """
    Validated intermediate data model fed directly into the TwoPageReportRenderer.
    Ensures that the PDF renderer never queries the database or ML models directly.
    """
    # Header & Identification
    report_id: str
    case_id: Optional[str] = None
    prediction_id: str
    generated_at: datetime
    version: str = "1.0"
    status: str = "draft"
    
    # Clinician Info
    doctor_name: str = "AI Decision Support"
    doctor_license: Optional[str] = None
    doctor_notes: Optional[str] = None
    
    # Ingestion & Case Info
    synthetic_patient_id: str = "CASE-ANON"
    modality: str = "Digital Radiography (X-Ray)"
    body_part: str = "Chest / Thorax"
    ingested_format: str = "DICOM / Raster"
    input_image_path: Optional[str] = None
    
    # Model Metadata
    model_name: str = "MedViTV2-Adaptive"
    model_architecture: str = "MedViTV2Adaptive (Model D)"
    model_version: str = "2.1.0"
    parameter_count: int = 7173864
    checkpoint_sha256: str = "3666b419d5c8213af1ed3dacc3dfd875675a2274a95d62d3348ba0dc560ece62"
    task_type: str = "Binary Classification"
    
    # Prediction Results
    predicted_class_name: str
    predicted_class_index: int
    confidence: float
    class_probabilities: Dict[str, float] = Field(default_factory=dict)
    
    # Quality Telemetry
    laplacian_variance: float = 0.0
    hfer: float = 0.0
    quality_flag: str = "OPTIMAL"
    
    # Routing Telemetry
    routing_stages: List[StageRoutingInfo] = Field(default_factory=list)
    mean_alpha: float = 0.5
    mean_beta: float = 0.5
    
    # Explainability Artifacts
    quad_cam_image_path: Optional[str] = None
    colormap: str = "turbo"
