"""
Multi-Branch Grad-CAM and Quad-CAM Explainability Schemas.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class ExplanationRequest(BaseModel):
    target_class: Optional[int] = Field(None, description="Optional target class index. If None, defaults to top predicted class.")
    colormap: str = Field("turbo", description="Matplotlib colormap (turbo, jet, viridis, magma)")
    overlay_alpha: float = Field(0.5, ge=0.0, le=1.0, description="Overlay blending coefficient")


class ExplanationResponse(BaseModel):
    id: str = Field(..., description="Explanation UUID")
    prediction_id: str = Field(..., description="Associated Prediction UUID")
    method: str = Field("MultiBranchGradCAM", description="Explainability method")
    target_class_index: int = Field(..., description="Target class index")
    target_class_name: str = Field(..., description="Target class label")
    colormap: str = Field("turbo", description="Applied colormap")
    created_at: datetime = Field(..., description="Generation UTC timestamp")
    artifacts: Dict[str, str] = Field(
        ...,
        description="Safe artifact download endpoints (e.g. fused, local, global, composite, input)"
    )
    visuals_base64: Optional[Dict[str, str]] = Field(
        None,
        description="Optional base64-encoded PNG previews for direct client rendering"
    )
