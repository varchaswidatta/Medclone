"""
ML Prediction and Telemetry Schemas for MedViTV2 Clinical System.
Supports binary, multiclass, and multilabel classification structures.
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime


class PredictionRequest(BaseModel):
    benchmark_name: str = Field(
        "pneumoniamnist",
        description="Explicit registry benchmark identifier (e.g. pneumoniamnist, dermamnist, chestmnist, retinamnist, pathmnist, canine_veterinary)"
    )


class StageRoutingWeight(BaseModel):
    stage: int = Field(..., description="Architecture stage index (1..4)")
    alpha: float = Field(..., description="Local DiNA routing weight")
    beta: float = Field(..., description="Global E-MHSA/KAN routing weight")
    routing_bias: float = Field(..., description="alpha - beta bias")


class RoutingTelemetryResponse(BaseModel):
    prediction_id: str = Field(..., description="Associated Prediction UUID")
    effective_alpha: float = Field(..., description="Stage 4 Local DiNA weight alpha")
    effective_beta: float = Field(..., description="Stage 4 Global E-MHSA/KAN weight beta")
    dominant_branch: str = Field(..., description="Dominant branch classification")
    routing_bias: float = Field(..., description="alpha - beta")
    stages: List[Dict[str, Any]] = Field(..., description="Per-stage routing telemetry")


class QualityTelemetryResponse(BaseModel):
    prediction_id: str = Field(..., description="Associated Prediction UUID")
    quality_vector_norm: float = Field(..., description="Degradation embedding norm ||d||_2")
    laplacian_variance: float = Field(..., description="Laplacian variance sharpness metric")
    fft_hfer: float = Field(..., description="High-Frequency Energy Ratio (HFER)")
    quality_flag: str = Field(..., description="Quality status (OPTIMAL, BLURRED, DEGRADED)")


class PredictionResponse(BaseModel):
    id: str = Field(..., description="Prediction UUID")
    case_id: Optional[str] = Field(None, description="Associated Case UUID")
    upload_id: str = Field(..., description="Associated Upload UUID")
    benchmark_name: str = Field(..., description="Evaluated benchmark identifier")
    model_name: str = Field(..., description="Model architecture name")
    model_version: str = Field(..., description="Model version")
    task_type: str = Field("multiclass", description="Task type (multiclass, multilabel)")
    predicted_class_index: int = Field(..., description="Predicted top class index (or primary index for multilabel)")
    predicted_class_name: str = Field(..., description="Human-readable prediction label")
    confidence_score: float = Field(..., description="Prediction confidence score in [0, 1]")
    probabilities: Dict[str, float] = Field(..., description="Class probability distribution")
    dominant_pathway: str = Field(..., description="Adaptive feature routing mode")
    inference_time_ms: float = Field(..., description="Forward pass latency in ms")
    created_at: datetime = Field(..., description="Inference UTC timestamp")
    routing_telemetry: Optional[RoutingTelemetryResponse] = Field(None, description="Routing telemetry details")
    quality_telemetry: Optional[QualityTelemetryResponse] = Field(None, description="Quality telemetry details")


class ModelBenchmarkInfo(BaseModel):
    benchmark_id: str = Field(..., description="Registry benchmark identifier")
    display_name: str = Field(..., description="Human-readable benchmark name")
    task_type: str = Field(..., description="Task type (multiclass, multilabel)")
    num_classes: int = Field(..., description="Number of output classes")
    class_labels: List[str] = Field(..., description="Class label mapping")
    sha256_verified: bool = Field(True, description="SHA-256 integrity verification status")
    is_flagship: bool = Field(False, description="Flagship application benchmark flag")
