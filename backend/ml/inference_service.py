"""
Application ML Inference Service for MedViTV2.
Serves as the decoupled adapter layer invoking frozen PyTorch models with
deterministic evaluation, multi-benchmark support, and complete telemetry extraction.
"""

import time
import torch
import torch.nn.functional as F
from typing import Dict, Any, Optional, List, Tuple, Union


from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from backend.ml.config import DEFAULT_DEVICE, DEFAULT_BENCHMARK
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY, BenchmarkMetadata, get_benchmark_metadata
from backend.ml.checkpoint_loader import load_verified_checkpoint
from backend.ml.preprocessing_contract import validate_input_tensor
from backend.ml.schemas import (
    InferenceResult, StageRoutingTelemetry, PhysicalQualityTelemetry
)
from backend.ml.exceptions import (
    InferenceExecutionException, ModelNotLoadedException
)


class InferenceService:
    """
    Decoupled application adapter for frozen MedViTV2Adaptive model inference.
    Maintains cached model instances per benchmark and strictly prevents weight mutation.
    """
    def __init__(self, device: Optional[str] = None):
        self.device = device or DEFAULT_DEVICE
        self._models: Dict[str, MedViTV2Adaptive] = {}
        self._metadata: Dict[str, BenchmarkMetadata] = {}

    def get_model(self, benchmark_id: str = DEFAULT_BENCHMARK) -> Tuple[MedViTV2Adaptive, BenchmarkMetadata]:
        """
        Retrieves or initializes and caches a frozen MedViTV2 model instance for the given benchmark.
        """
        norm_key = benchmark_id.lower().strip()
        if norm_key in self._models:
            return self._models[norm_key], self._metadata[norm_key]

        meta = get_benchmark_metadata(norm_key)

        # Construct Architecture
        model = MedViTV2Adaptive(
            in_channels=3,
            num_classes=meta.num_classes,
            dims=meta.dims,
            heads=meta.heads,
            dilations=meta.dilations,
            sr_ratios=meta.sr_ratios,
            d_deg=meta.d_deg
        )

        # Load & Bind Checkpoint strictly with SHA-256 validation
        load_verified_checkpoint(
            model=model,
            checkpoint_path=meta.absolute_path,
            expected_sha256=meta.sha256_hash,
            device=self.device,
            strict=True
        )

        self._models[norm_key] = model
        self._metadata[norm_key] = meta
        return model, meta

    def predict(
        self,
        input_tensor: Union[torch.Tensor, Any],
        benchmark_id: str = DEFAULT_BENCHMARK
    ) -> InferenceResult:
        """
        Executes deterministic forward inference on a preprocessed image tensor.
        Extracts logits, probabilities, input-adaptive routing telemetry, and image quality metrics.
        """
        # Handle InferenceInput container if passed
        resolved_benchmark = benchmark_id
        if hasattr(input_tensor, "tensor"):
            raw_t = input_tensor.tensor
            if hasattr(input_tensor, "benchmark_id") and input_tensor.benchmark_id:
                resolved_benchmark = input_tensor.benchmark_id
            elif hasattr(input_tensor, "benchmark_name") and input_tensor.benchmark_name:
                resolved_benchmark = input_tensor.benchmark_name
        else:
            raw_t = input_tensor

        # 1. Validate Input Contract
        tensor = validate_input_tensor(raw_t)
        tensor = tensor.to(self.device)

        # 2. Retrieve Cached Frozen Model
        model, meta = self.get_model(resolved_benchmark)


        # 3. Synchronous Forward Pass with Intermediates
        try:
            start_time = time.perf_counter()
            with torch.no_grad():
                out = model(tensor, return_intermediates=True)
            inference_duration_ms = (time.perf_counter() - start_time) * 1000.0
        except Exception as e:
            raise InferenceExecutionException(f"Inference execution failed on benchmark '{benchmark_id}': {str(e)}")

        # 4. Extract Logits and Class Probabilities
        logits_tensor = out["logits"][0].detach().cpu()
        logits_list = [float(v.item()) for v in logits_tensor]

        if meta.task_type == "multilabel":
            probs_tensor = torch.sigmoid(logits_tensor)
            pred_class_idx = int(torch.argmax(probs_tensor).item())
        else:
            probs_tensor = F.softmax(logits_tensor, dim=-1)
            pred_class_idx = int(torch.argmax(probs_tensor).item())

        confidence = float(probs_tensor[pred_class_idx].item())
        predicted_label = meta.class_labels[pred_class_idx]

        class_probabilities = {
            meta.class_labels[i]: round(float(probs_tensor[i].item()), 4)
            for i in range(len(meta.class_labels))
        }

        # 5. Extract Hierarchical Adaptive Routing Telemetry (4 Stages)
        routing_telemetry: List[StageRoutingTelemetry] = []
        for s in out["stage_outputs"]:
            alpha_val = float(s["alpha"].item())
            beta_val = float(s["beta"].item())
            if alpha_val > 0.55:
                dom_branch = "LOCAL_PREDOMINANT"
            elif beta_val > 0.55:
                dom_branch = "GLOBAL_PREDOMINANT"
            else:
                dom_branch = "BALANCED"

            routing_telemetry.append(
                StageRoutingTelemetry(
                    stage=int(s["stage"]),
                    alpha=round(alpha_val, 4),
                    beta=round(beta_val, 4),
                    dominant_branch=dom_branch
                )
            )

        # 6. Extract Quality / Degradation Telemetry
        deg_emb = out["degradation_embedding"][0].detach().cpu()
        quality_norm = float(torch.norm(deg_emb, p=2).item())

        deg_metrics = out.get("degradation_metrics", {})
        lap_var = float(deg_metrics.get("laplacian_variance", 0.0))
        hfer = float(deg_metrics.get("hfer", 0.0))

        if lap_var > 40.0 and hfer > 0.15:
            quality_flag = "OPTIMAL"
        elif lap_var > 15.0:
            quality_flag = "MILD_DEGRADATION"
        else:
            quality_flag = "SEVERE_DEGRADATION"

        quality_telemetry = PhysicalQualityTelemetry(
            quality_norm=round(quality_norm, 4),
            laplacian_variance=round(lap_var, 4),
            hfer=round(hfer, 4),
            quality_flag=quality_flag
        )

        # 7. Package Downstream Intermediate References for Grad-CAM
        intermediate_refs = {
            "stage_outputs": out["stage_outputs"],
            "final_features": out["final_features"],
            "degradation_embedding": out["degradation_embedding"],
            "logits": out["logits"],
            "probabilities": out["probabilities"]
        }

        return InferenceResult(
            model_name="MedViTV2-Adaptive",
            model_version="1.0.0",
            checkpoint_hash=meta.sha256_hash,
            benchmark_name=meta.display_name,
            task_type=meta.task_type,
            predicted_class_idx=pred_class_idx,
            predicted_label=predicted_label,
            confidence=round(confidence, 4),
            class_probabilities=class_probabilities,
            logits=logits_list,
            routing=routing_telemetry,
            quality=quality_telemetry,
            inference_time_ms=round(inference_duration_ms, 2),
            intermediate_features=intermediate_refs
        )


# Global singleton instance
inference_service = InferenceService()
