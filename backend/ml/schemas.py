"""
Typed Data Schemas for Inference Inputs, Telemetry & Results.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import torch


@dataclass
class StageRoutingTelemetry:
    """Routing weights for a single hierarchical stage (alpha + beta = 1.0)"""
    stage: int
    alpha: float  # Local DiNA feature weight
    beta: float   # Global E-MHSA/KAN feature weight
    dominant_branch: str  # LOCAL_PREDOMINANT | GLOBAL_PREDOMINANT | BALANCED


@dataclass
class PhysicalQualityTelemetry:
    """Physical degradation and image quality metrics computed by Quality Encoder"""
    quality_norm: float        # ||d||_2 degradation embedding norm
    laplacian_variance: float  # Differentiable edge sharpness
    hfer: float                # 2D FFT High-Frequency Energy Ratio
    quality_flag: str          # OPTIMAL | MILD_DEGRADATION | SEVERE_DEGRADATION


@dataclass
class InferenceInput:
    """Preprocessed tensor and metadata input contract"""
    tensor: torch.Tensor
    benchmark_name: str = "pneumoniamnist"
    benchmark_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if self.benchmark_id and not self.benchmark_name:
            self.benchmark_name = self.benchmark_id
        elif self.benchmark_name and not self.benchmark_id:
            self.benchmark_id = self.benchmark_name



@dataclass
class InferenceResult:
    """Complete structured output from MedViTV2 Inference Service"""
    model_name: str
    model_version: str
    checkpoint_hash: str
    benchmark_name: str
    task_type: str  # multiclass | multilabel
    
    # Diagnostic Findings
    predicted_class_idx: int
    predicted_label: str
    confidence: float
    class_probabilities: Dict[str, float]
    logits: List[float]
    
    # Telemetry
    routing: List[StageRoutingTelemetry]
    quality: PhysicalQualityTelemetry
    
    # Performance & Downstream Context
    inference_time_ms: float
    intermediate_features: Optional[Dict[str, Any]] = field(default=None, repr=False)
