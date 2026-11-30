"""
Multi-Branch Grad-CAM Explainability Service.
Computes isolated class activation maps across Local (DiNA), Global (KAN/E-MHSA),
and Adaptive Fused branches without mutating frozen model parameters.
"""

from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Union
import numpy as np
import torch

from ml_core.explainability.gradcam import MultiBranchGradCAM
from backend.ml.inference_service import inference_service, InferenceService
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY
from backend.ml.schemas import InferenceInput
from backend.explainability.exceptions import (
    ExplainabilityException,
    TargetClassInvalidException,
    GradCAMExecutionException
)


@dataclass
class GradCAMResult:
    """Structured container for Multi-Branch Grad-CAM heatmaps and routing telemetry."""
    target_class_idx: int
    target_class_label: str
    confidence: float
    cam_local: np.ndarray          # DiNA local pathway heatmap [224, 224] in [0, 1]
    cam_global: np.ndarray         # KAN/E-MHSA global pathway heatmap [224, 224] in [0, 1]
    cam_fused: np.ndarray          # Adaptive fused heatmap [224, 224] in [0, 1]
    routing_alpha: float           # Effective stage 4 local weight alpha
    routing_beta: float            # Effective stage 4 global weight beta
    per_stage_routing: List[Dict[str, Any]]
    degradation_metrics: Dict[str, Any]


class GradCAMService:
    """
    Application-side wrapper for MultiBranchGradCAM.
    Manages controlled gradient computation, class conditioning, and parameter safety.
    """
    def __init__(self, inference_srv: Optional[InferenceService] = None):
        self.inference_service = inference_srv or inference_service

    def compute_explanation(
        self,
        input_data: Union[InferenceInput, torch.Tensor],
        target_class: Optional[int] = None,
        benchmark_id: Optional[str] = None,
        target_stage_idx: int = -1
    ) -> GradCAMResult:
        """
        Computes Multi-Branch Grad-CAM maps:
        1. Resolves model for benchmark_id.
        2. Validates target class.
        3. Temporarily enables autograd for backward score propagation.
        4. Computes cam_local, cam_global, cam_fused.
        5. Restores zero-gradient state and validates finite bounds.
        """
        if isinstance(input_data, InferenceInput):
            tensor = input_data.tensor
            resolved_benchmark = input_data.benchmark_id
        elif isinstance(input_data, torch.Tensor):
            tensor = input_data
            resolved_benchmark = benchmark_id or "pneumoniamnist"
        else:
            raise GradCAMExecutionException("Invalid input_data type: expected InferenceInput or torch.Tensor.")

        if resolved_benchmark not in CHECKPOINT_REGISTRY:
            raise GradCAMExecutionException(f"Unknown benchmark identifier: '{resolved_benchmark}'")

        benchmark_meta = CHECKPOINT_REGISTRY[resolved_benchmark]
        num_classes = benchmark_meta.num_classes
        class_labels = benchmark_meta.class_labels

        # Validate target_class if explicitly provided
        if target_class is not None:
            if not (0 <= target_class < num_classes):
                raise TargetClassInvalidException(
                    f"Target class index {target_class} is out of bounds for benchmark '{resolved_benchmark}' (0 to {num_classes - 1})."
                )

        # Retrieve cached frozen model instance
        model, _ = self.inference_service.get_model(resolved_benchmark)
        device = self.inference_service.device


        # Ensure tensor is on correct device
        tensor_dev = tensor.to(device)

        # Create MultiBranchGradCAM explainer
        explainer = MultiBranchGradCAM(model=model, target_stage_idx=target_stage_idx)

        # Execute Grad-CAM under controlled gradient context
        try:
            with torch.enable_grad():
                raw_result = explainer.compute_cam(
                    x=tensor_dev,
                    target_class=target_class,
                    species="human" if resolved_benchmark != "canine_veterinary" else "veterinary"
                )

            actual_target_idx = int(raw_result["target_class"])
            target_label = class_labels[actual_target_idx] if actual_target_idx < len(class_labels) else f"Class {actual_target_idx}"
            confidence = float(raw_result["confidence"])

            cam_local = np.nan_to_num(raw_result["cam_local"], nan=0.0, posinf=1.0, neginf=0.0)
            cam_global = np.nan_to_num(raw_result["cam_global"], nan=0.0, posinf=1.0, neginf=0.0)
            cam_fused = np.nan_to_num(raw_result["cam_fused"], nan=0.0, posinf=1.0, neginf=0.0)

            # Clamp strictly to [0.0, 1.0]
            cam_local = np.clip(cam_local, 0.0, 1.0).astype(np.float32)
            cam_global = np.clip(cam_global, 0.0, 1.0).astype(np.float32)
            cam_fused = np.clip(cam_fused, 0.0, 1.0).astype(np.float32)

            # Extract Stage 4 routing weights
            routing_info = raw_result["routing_info"]
            stage4_weights = routing_info[-1] if routing_info else {"alpha": 0.5, "beta": 0.5}
            alpha = float(stage4_weights.get("alpha", 0.5))
            beta = float(stage4_weights.get("beta", 0.5))

            return GradCAMResult(
                target_class_idx=actual_target_idx,
                target_class_label=target_label,
                confidence=confidence,
                cam_local=cam_local,
                cam_global=cam_global,
                cam_fused=cam_fused,
                routing_alpha=alpha,
                routing_beta=beta,
                per_stage_routing=routing_info,
                degradation_metrics=raw_result.get("degradation_metrics", {})
            )

        except Exception as e:
            if isinstance(e, TargetClassInvalidException):
                raise e
            raise GradCAMExecutionException(f"Grad-CAM execution failed: {str(e)}") from e
        finally:
            # Teardown: zero all gradients and restore strict non-grad state
            model.zero_grad(set_to_none=True)


# Global singleton instance
gradcam_service = GradCAMService()
