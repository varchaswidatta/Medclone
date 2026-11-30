"""
ML Forward Prediction and Telemetry Business Service for MedViTV2.
Integrates Stage 2 Frozen InferenceService, task-aware probability formatting,
and Stage 1 DB relational persistence.
"""

from typing import Optional, Dict, Any, List
import numpy as np
import torch
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.database.models import Prediction, Upload, User
from backend.database.repository import (
    PredictionRepository, UploadRepository, TelemetryRepository,
    QualityRepository, AuditRepository
)
from backend.storage.storage_manager import storage_manager, StorageManager
from backend.ingestion.pipeline import IngestionPipeline
from backend.ml.inference_service import inference_service, InferenceService
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY, get_benchmark_metadata
from backend.ml.exceptions import (
    InferenceExecutionException, CheckpointHashMismatchException, CheckpointNotFoundException
)
from backend.api.schemas.predictions import (
    PredictionResponse, RoutingTelemetryResponse, QualityTelemetryResponse
)


class PredictionService:
    """
    Orchestrates deterministic ML prediction, task-aware probability calculation,
    routing & quality telemetry persistence, and audit logging.
    """

    def __init__(
        self,
        inference_srv: Optional[InferenceService] = None,
        ingestion_pipe: Optional[IngestionPipeline] = None,
        storage_mgr: Optional[StorageManager] = None
    ):
        self.inference = inference_srv or inference_service
        self.ingestion = ingestion_pipe or IngestionPipeline()
        self.storage = storage_mgr or storage_manager

    @classmethod
    def _to_prediction_response(cls, pred: Prediction, benchmark_name: Optional[str] = None) -> PredictionResponse:
        resolved_benchmark = benchmark_name or pred.model_name.lower().replace("medvitv2-adaptive-", "")
        # Routing telemetry response
        routing_resp = None
        if pred.routing_telemetry:
            rt = pred.routing_telemetry
            routing_resp = RoutingTelemetryResponse(
                prediction_id=pred.id,
                effective_alpha=rt.alpha,
                effective_beta=rt.beta,
                dominant_branch=rt.dominant_branch,
                routing_bias=rt.routing_bias,
                stages=rt.per_stage_routing_json or []
            )

        # Quality telemetry response
        quality_resp = None
        if pred.quality_metrics:
            qm = pred.quality_metrics
            quality_resp = QualityTelemetryResponse(
                prediction_id=pred.id,
                quality_vector_norm=qm.quality_norm,
                laplacian_variance=qm.laplacian_variance,
                fft_hfer=qm.hfer,
                quality_flag=qm.quality_flag
            )

        return PredictionResponse(
            id=pred.id,
            case_id=pred.case_id,
            upload_id=pred.upload_id,
            benchmark_name=resolved_benchmark,
            model_name=pred.model_name,
            model_version=pred.model_version,
            task_type="multilabel" if resolved_benchmark == "chestmnist" else "multiclass",
            predicted_class_index=pred.predicted_class,
            predicted_class_name=pred.diagnosis_name,
            confidence_score=pred.confidence,
            probabilities=pred.class_probabilities_json or {},
            dominant_pathway=pred.dominant_pathway,
            inference_time_ms=pred.inference_time_ms,
            created_at=pred.created_at,
            routing_telemetry=routing_resp,
            quality_telemetry=quality_resp
        )

    def execute_prediction(
        self,
        db: Session,
        upload_id: str,
        benchmark_name: str = "pneumoniamnist",
        current_user: Optional[User] = None,
        ip_address: Optional[str] = None
    ) -> PredictionResponse:
        """
        Executes frozen forward inference on an ingested medical image.
        """
        # 1. Retrieve Upload record
        upload = UploadRepository.get_by_id(db, upload_id)
        if not upload:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Upload with ID '{upload_id}' was not found"
            )

        # 2. Validate Benchmark in Registry
        norm_benchmark = benchmark_name.lower().strip()
        if norm_benchmark not in CHECKPOINT_REGISTRY:
            valid_keys = list(CHECKPOINT_REGISTRY.keys())
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown benchmark '{benchmark_name}'. Valid benchmarks are: {valid_keys}"
            )

        meta = get_benchmark_metadata(norm_benchmark)

        # 3. Read uploaded file bytes from storage
        if not upload.file_path:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Upload '{upload_id}' is missing physical storage reference"
            )

        file_bytes = self.storage.read_file(upload.file_path)

        # 4. Ingest & Preprocess into Canonical Tensor [1, 3, 224, 224]
        try:
            ingestion_res = self.ingestion.process(
                data=file_bytes,
                filename=upload.filename,
                benchmark_id=norm_benchmark,
                species=upload.species or "human",
                persist_to_storage=False,
                persist_to_db=False
            )
            tensor_input = ingestion_res.preprocessed.inference_input
        except Exception as ie:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image preprocessing failed for inference: {str(ie)}"
            )

        # 5. Invoke Stage 2 Frozen Inference Service
        try:
            inf_result = self.inference.predict(
                input_tensor=tensor_input,
                benchmark_id=norm_benchmark
            )
        except (CheckpointHashMismatchException, CheckpointNotFoundException) as cie:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Checkpoint integrity verification failure: {str(cie)}"
            )
        except InferenceExecutionException as iee:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Inference execution failure: {str(iee)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Unexpected model execution error: {str(e)}"
            )

        # 6. Resolve Task-Aware Outputs
        pred_idx = inf_result.predicted_class_idx
        pred_label = inf_result.predicted_label
        confidence = inf_result.confidence
        probs_dict = inf_result.class_probabilities

        # Determine dominant pathway & effective weights
        stage4_routing = inf_result.routing[-1] if inf_result.routing else None
        effective_alpha = stage4_routing.alpha if stage4_routing else 0.5
        effective_beta = stage4_routing.beta if stage4_routing else 0.5
        dominant_branch = stage4_routing.dominant_branch if stage4_routing else "BALANCED"
        routing_bias = effective_alpha - effective_beta

        dominant_path = "Balanced Adaptive"
        if effective_alpha > 0.55:
            dominant_path = "Local DiNA Dominant"
        elif effective_beta > 0.55:
            dominant_path = "Global KAN/E-MHSA Dominant"

        # 7. Persist to Relational Database
        try:
            stage_dicts = [s.__dict__ for s in inf_result.routing]
            pred_record = PredictionRepository.create(
                db=db,
                case_id=upload.case_id,
                upload_id=upload.id,
                model_name=f"MedViTV2-Adaptive-{norm_benchmark}",
                model_version="2.1.0",
                checkpoint_hash=meta.sha256_hash,
                predicted_class=pred_idx,
                diagnosis_name=pred_label,
                confidence=confidence,
                severity_grade="Normal" if "normal" in pred_label.lower() else "Abnormal / Diagnostic Finding",
                dominant_pathway=dominant_path,
                class_probabilities=probs_dict,
                inference_time_ms=inf_result.inference_time_ms,
                routing_weights=stage_dicts,
                degradation_metrics={
                    "quality_vector_norm": inf_result.quality.quality_norm,
                    "laplacian_variance": inf_result.quality.laplacian_variance,
                    "hfer": inf_result.quality.hfer
                }
            )

            # Persist Routing Telemetry Entity
            TelemetryRepository.create(
                db=db,
                prediction_id=pred_record.id,
                alpha=effective_alpha,
                beta=effective_beta,
                dominant_branch=dominant_branch,
                routing_bias=routing_bias,
                per_stage_routing=stage_dicts
            )

            # Persist Quality Metrics Entity
            QualityRepository.create(
                db=db,
                prediction_id=pred_record.id,
                quality_norm=inf_result.quality.quality_norm,
                laplacian_variance=inf_result.quality.laplacian_variance,
                hfer=inf_result.quality.hfer,
                quality_flag=inf_result.quality.quality_flag
            )

            db.commit()
            db.refresh(pred_record)
        except Exception as dbe:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to persist prediction results in database: {str(dbe)}"
            )

        AuditRepository.log_event(
            db=db,
            action="PREDICTION_EXECUTED",
            resource_type="PREDICTION",
            resource_id=pred_record.id,
            user_id=current_user.id if current_user else None,
            details={
                "benchmark": norm_benchmark,
                "predicted_label": pred_label,
                "confidence": confidence,
                "upload_id": upload_id
            },
            ip_address=ip_address
        )

        return self._to_prediction_response(pred_record, norm_benchmark)

    def get_prediction(self, db: Session, prediction_id: str, current_user: Optional[User] = None) -> PredictionResponse:
        pred = PredictionRepository.get_by_id(db, prediction_id)
        if not pred:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Prediction with ID '{prediction_id}' was not found"
            )
        return self._to_prediction_response(pred)


prediction_service = PredictionService()
