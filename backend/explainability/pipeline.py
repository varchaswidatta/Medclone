"""
High-Level Explainability Pipeline.
Orchestrates Multi-Branch Grad-CAM computation, Quad-CAM rendering,
Stage 1 StorageManager persistence, and Stage 1 Database Explanation entity creation.
"""

import io
from dataclasses import dataclass
from typing import Optional, Dict, Any, Union
import numpy as np
import torch
from sqlalchemy.orm import Session

from backend.ml.schemas import InferenceInput
from backend.explainability.gradcam_service import GradCAMService, GradCAMResult, gradcam_service
from backend.explainability.quad_cam_generator import QuadCAMGenerator, QuadCAMArtifacts, quad_cam_generator
from backend.storage.storage_manager import storage_manager, StorageManager
from backend.database.repository import ExplanationRepository


@dataclass
class ExplainabilityResult:
    """Complete result container for an explainability run."""
    gradcam_result: GradCAMResult
    artifacts: QuadCAMArtifacts
    explanation_id: Optional[str] = None
    stored_artifact_paths: Optional[Dict[str, str]] = None


class ExplainabilityPipeline:
    """
    Unified entry point for generating and persisting Multi-Branch Grad-CAM explainability artifacts.
    """
    def __init__(
        self,
        service: Optional[GradCAMService] = None,
        generator: Optional[QuadCAMGenerator] = None,
        storage: Optional[StorageManager] = None
    ):
        self.service = service or gradcam_service
        self.generator = generator or quad_cam_generator
        self.storage = storage or storage_manager

    def process(
        self,
        input_data: Union[InferenceInput, torch.Tensor],
        img_rgb_224_np: np.ndarray,
        target_class: Optional[int] = None,
        benchmark_id: Optional[str] = None,
        prediction_id: Optional[str] = None,
        colormap: str = "turbo",
        overlay_alpha: float = 0.5,
        persist_to_storage: bool = False,
        persist_to_db: bool = False,
        db_session: Optional[Session] = None
    ) -> ExplainabilityResult:
        """
        Executes complete explainability pipeline:
        1. Computes Multi-Branch Grad-CAM heatmaps.
        2. Generates individual overlays and 2x2 composite Quad-CAM figure.
        3. (Optional) Persists PNG files to storage/explanations/ via StorageManager.
        4. (Optional) Creates Explanation entity in database linked to prediction_id.
        """
        # 1. Compute Grad-CAM heatmaps
        cam_result = self.service.compute_explanation(
            input_data=input_data,
            target_class=target_class,
            benchmark_id=benchmark_id
        )

        # 2. Render Quad-CAM visualization artifacts
        artifacts = self.generator.generate_quad_cam(
            img_rgb_np=img_rgb_224_np,
            gradcam_result=cam_result,
            colormap=colormap,
            overlay_alpha=overlay_alpha
        )

        stored_paths = {}
        explanation_id = None

        # 3. Optional Storage Persistence
        if persist_to_storage:
            def _save_pil(pil_img, name_suffix):
                buf = io.BytesIO()
                pil_img.save(buf, format="PNG")
                return self.storage.save_file(
                    file_data=buf.getvalue(),
                    subfolder="explanations",
                    original_filename=f"cam_{name_suffix}.png"
                )["relative_path"]

            stored_paths["cam_input"] = _save_pil(artifacts.img_input_pil, "input")
            stored_paths["cam_local"] = _save_pil(artifacts.img_local_pil, "local")
            stored_paths["cam_global"] = _save_pil(artifacts.img_global_pil, "global")
            stored_paths["cam_fused"] = _save_pil(artifacts.img_fused_pil, "fused")
            stored_paths["cam_quad"] = _save_pil(artifacts.quad_composite_pil, "quad_composite")

        # 4. Optional Database Persistence
        if persist_to_db and db_session is not None and prediction_id is not None:
            explanation_record = ExplanationRepository.create(
                db=db_session,
                prediction_id=prediction_id,
                target_class_idx=cam_result.target_class_idx,
                cam_input_path=stored_paths.get("cam_input"),
                cam_local_path=stored_paths.get("cam_local"),
                cam_global_path=stored_paths.get("cam_global"),
                cam_fused_path=stored_paths.get("cam_fused"),
                colormap=colormap
            )
            explanation_id = explanation_record.id

        return ExplainabilityResult(
            gradcam_result=cam_result,
            artifacts=artifacts,
            explanation_id=explanation_id,
            stored_artifact_paths=stored_paths if stored_paths else None
        )


# Global singleton instance
explainability_pipeline = ExplainabilityPipeline()
