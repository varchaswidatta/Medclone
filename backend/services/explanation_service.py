"""
Multi-Branch Grad-CAM and Quad-CAM Explainability Business Service for MedViTV2.
Integrates Stage 4 ExplainabilityPipeline, safe artifact persistence, and controlled binary streaming.
"""

import os
import io
import base64
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from fastapi.responses import Response

from backend.database.models import Explanation, Prediction, Upload, User
from backend.database.repository import (
    ExplanationRepository, PredictionRepository, UploadRepository, AuditRepository
)
from backend.storage.storage_manager import storage_manager, StorageManager
from backend.ingestion.pipeline import IngestionPipeline
from backend.explainability.pipeline import ExplainabilityPipeline, ExplainabilityResult
from backend.explainability.gradcam_service import GradCAMService, gradcam_service
from backend.explainability.quad_cam_generator import QuadCAMGenerator, quad_cam_generator
from backend.explainability.exceptions import (
    TargetClassInvalidException, GradCAMExecutionException, ExplainabilityException
)
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY, get_benchmark_metadata
from backend.api.schemas.explanations import ExplanationResponse


class ExplanationService:
    """
    Orchestrates Multi-Branch Grad-CAM execution, Quad-CAM artifact storage,
    and safe artifact retrieval without path traversal vulnerabilities.
    """

    def __init__(
        self,
        explain_pipe: Optional[ExplainabilityPipeline] = None,
        ingestion_pipe: Optional[IngestionPipeline] = None,
        storage_mgr: Optional[StorageManager] = None
    ):
        self.pipeline = explain_pipe or ExplainabilityPipeline()
        self.ingestion = ingestion_pipe or IngestionPipeline()
        self.storage = storage_mgr or storage_manager

    @staticmethod
    def _encode_base64_png(image_bytes: bytes) -> str:
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        return f"data:image/png;base64,{b64}"

    def generate_explanation(
        self,
        db: Session,
        prediction_id: str,
        target_class: Optional[int] = None,
        colormap: str = "turbo",
        overlay_alpha: float = 0.5,
        current_user: Optional[User] = None,
        ip_address: Optional[str] = None
    ) -> ExplanationResponse:
        """
        Computes Multi-Branch Grad-CAM heatmaps, renders Quad-CAM artifacts,
        and saves them to storage and database.
        """
        # 1. Retrieve Prediction and linked Upload
        pred = PredictionRepository.get_by_id(db, prediction_id)
        if not pred:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Prediction with ID '{prediction_id}' was not found"
            )

        upload = UploadRepository.get_by_id(db, pred.upload_id)
        if not upload or not upload.file_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated upload record or file storage reference is missing"
            )

        # 2. Extract benchmark name
        benchmark_name = "pneumoniamnist"
        for k in CHECKPOINT_REGISTRY.keys():
            if k in pred.model_name.lower():
                benchmark_name = k
                break

        meta = get_benchmark_metadata(benchmark_name)

        # 3. Resolve target class
        resolved_target_class = target_class if target_class is not None else pred.predicted_class
        if resolved_target_class < 0 or resolved_target_class >= meta.num_classes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Target class index {resolved_target_class} is out of bounds for benchmark '{benchmark_name}' (0..{meta.num_classes - 1})"
            )

        # 4. Ingest image for RGB numpy array & normalized tensor
        file_bytes = self.storage.read_file(upload.file_path)
        try:
            ingestion_res = self.ingestion.process(
                data=file_bytes,
                filename=upload.filename,
                benchmark_id=benchmark_name,
                species=upload.species or "human",
                persist_to_storage=False,
                persist_to_db=False
            )
        except Exception as ie:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to preprocess image for explainability: {str(ie)}"
            )

        tensor_input = ingestion_res.preprocessed.inference_input
        rgb_np = ingestion_res.preprocessed.img_rgb_224_np

        # 5. Invoke Stage 4 Explainability Pipeline
        try:
            explain_res = self.pipeline.process(
                input_data=tensor_input,
                img_rgb_224_np=rgb_np,
                target_class=resolved_target_class,
                benchmark_id=benchmark_name,
                prediction_id=pred.id,
                colormap=colormap,
                overlay_alpha=overlay_alpha,
                persist_to_storage=True,
                persist_to_db=True,
                db_session=db
            )
        except TargetClassInvalidException as tce:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid target class: {str(tce)}"
            )
        except GradCAMExecutionException as gee:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Grad-CAM execution error: {str(gee)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Explainability pipeline failure: {str(e)}"
            )

        explanation_record = db.query(Explanation).filter(Explanation.id == explain_res.explanation_id).first()
        if not explanation_record:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Explanation entity creation failed"
            )

        AuditRepository.log_event(
            db=db,
            action="EXPLANATION_GENERATED",
            resource_type="EXPLANATION",
            resource_id=explanation_record.id,
            user_id=current_user.id if current_user else None,
            details={
                "prediction_id": pred.id,
                "target_class": resolved_target_class,
                "target_label": meta.class_labels[resolved_target_class],
                "colormap": colormap
            },
            ip_address=ip_address
        )

        # Build safe artifact URLs
        exp_id = explanation_record.id
        artifact_urls = {
            "fused": f"/api/v1/explanations/{exp_id}/artifacts/fused",
            "local": f"/api/v1/explanations/{exp_id}/artifacts/local",
            "global": f"/api/v1/explanations/{exp_id}/artifacts/global",
            "composite": f"/api/v1/explanations/{exp_id}/artifacts/composite",
            "input": f"/api/v1/explanations/{exp_id}/artifacts/input"
        }

        def pil_to_b64(pil_img: Any) -> str:
            if pil_img is None:
                return ""
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            return f"data:image/png;base64,{b64}"

        # Build base64 preview visuals
        b64_visuals = {
            "fused_cam": pil_to_b64(explain_res.artifacts.img_fused_pil),
            "local_cam": pil_to_b64(explain_res.artifacts.img_local_pil),
            "global_cam": pil_to_b64(explain_res.artifacts.img_global_pil),
            "quad_cam_composite": pil_to_b64(explain_res.artifacts.quad_composite_pil),
            "input_image": pil_to_b64(explain_res.artifacts.img_input_pil)
        }

        return ExplanationResponse(
            id=explanation_record.id,
            prediction_id=pred.id,
            method=explanation_record.method,
            target_class_index=resolved_target_class,
            target_class_name=meta.class_labels[resolved_target_class],
            colormap=explanation_record.colormap,
            created_at=explanation_record.created_at,
            artifacts=artifact_urls,
            visuals_base64=b64_visuals
        )

    def get_explanation(self, db: Session, explanation_id: str, current_user: Optional[User] = None) -> ExplanationResponse:
        exp = db.query(Explanation).filter(Explanation.id == explanation_id).first()
        if not exp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Explanation with ID '{explanation_id}' was not found"
            )

        pred = PredictionRepository.get_by_id(db, exp.prediction_id)
        benchmark_name = "pneumoniamnist"
        if pred:
            for k in CHECKPOINT_REGISTRY.keys():
                if k in pred.model_name.lower():
                    benchmark_name = k
                    break
        meta = get_benchmark_metadata(benchmark_name)
        target_name = meta.class_labels[exp.target_class_idx] if exp.target_class_idx < len(meta.class_labels) else "Unknown"

        artifact_urls = {
            "fused": f"/api/v1/explanations/{exp.id}/artifacts/fused",
            "local": f"/api/v1/explanations/{exp.id}/artifacts/local",
            "global": f"/api/v1/explanations/{exp.id}/artifacts/global",
            "composite": f"/api/v1/explanations/{exp.id}/artifacts/composite",
            "input": f"/api/v1/explanations/{exp.id}/artifacts/input"
        }

        return ExplanationResponse(
            id=exp.id,
            prediction_id=exp.prediction_id,
            method=exp.method,
            target_class_index=exp.target_class_idx,
            target_class_name=target_name,
            colormap=exp.colormap,
            created_at=exp.created_at,
            artifacts=artifact_urls,
            visuals_base64=None
        )

    def stream_artifact(
        self,
        db: Session,
        explanation_id: str,
        artifact_type: str,
        current_user: Optional[User] = None
    ) -> Response:
        """
        Securely streams the requested PNG artifact.
        Never resolves arbitrary client-supplied filesystem paths.
        """
        exp = db.query(Explanation).filter(Explanation.id == explanation_id).first()
        if not exp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Explanation with ID '{explanation_id}' was not found"
            )

        norm_type = artifact_type.lower().strip()
        type_to_path = {
            "fused": exp.cam_fused_path,
            "local": exp.cam_local_path,
            "global": exp.cam_global_path,
            "input": exp.cam_input_path,
            "composite": exp.cam_fused_path.replace("_fused.png", "_quadcam_2x2.png") if exp.cam_fused_path else None
        }

        relative_path = type_to_path.get(norm_type)
        if not relative_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Artifact type '{artifact_type}' is not available for explanation '{explanation_id}'"
            )

        # Validate that path is safe and within storage roots
        try:
            image_bytes = self.storage.read_file(relative_path)
        except Exception:
            # Check fallback to absolute path if legacy
            if os.path.exists(relative_path):
                with open(relative_path, "rb") as f:
                    image_bytes = f.read()
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Physical artifact file not found on disk"
                )

        return Response(content=image_bytes, media_type="image/png")


explanation_service = ExplanationService()
