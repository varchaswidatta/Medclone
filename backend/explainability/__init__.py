"""
Multi-Branch Grad-CAM Explainability Package.
Provides class-conditioned Grad-CAM attribution for Local (DiNA), Global (KAN/E-MHSA),
and Adaptive Fused branches, rendering standard 2x2 Quad-CAM composite visualizations.
"""

from backend.explainability.exceptions import (
    ExplainabilityException,
    TargetClassInvalidException,
    GradCAMExecutionException,
    ArtifactGenerationException,
)
from backend.explainability.gradcam_service import (
    GradCAMService,
    GradCAMResult,
    gradcam_service,
)
from backend.explainability.quad_cam_generator import (
    QuadCAMGenerator,
    QuadCAMArtifacts,
    quad_cam_generator,
)
from backend.explainability.pipeline import (
    ExplainabilityPipeline,
    ExplainabilityResult,
    explainability_pipeline,
)

__all__ = [
    "ExplainabilityException",
    "TargetClassInvalidException",
    "GradCAMExecutionException",
    "ArtifactGenerationException",
    "GradCAMService",
    "GradCAMResult",
    "gradcam_service",
    "QuadCAMGenerator",
    "QuadCAMArtifacts",
    "quad_cam_generator",
    "ExplainabilityPipeline",
    "ExplainabilityResult",
    "explainability_pipeline",
]
