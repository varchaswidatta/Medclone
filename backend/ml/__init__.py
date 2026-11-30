"""
ML Package for MedViTV2 Clinical Platform.
"""

from backend.ml.config import DEFAULT_DEVICE, DEFAULT_BENCHMARK, CHECKPOINTS_DIR
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY, BenchmarkMetadata, get_benchmark_metadata, list_available_benchmarks
from backend.ml.checkpoint_loader import load_verified_checkpoint
from backend.ml.schemas import InferenceResult, InferenceInput, StageRoutingTelemetry, PhysicalQualityTelemetry
from backend.ml.exceptions import (
    MLServiceException,
    ModelNotLoadedException,
    CheckpointNotFoundException,
    CheckpointHashMismatchException,
    IncompatibleCheckpointException,
    InvalidInputShapeException,
    InvalidDtypeException,
    InferenceExecutionException
)
from backend.ml.inference_service import InferenceService, inference_service

__all__ = [
    "DEFAULT_DEVICE",
    "DEFAULT_BENCHMARK",
    "CHECKPOINTS_DIR",
    "CHECKPOINT_REGISTRY",
    "BenchmarkMetadata",
    "get_benchmark_metadata",
    "list_available_benchmarks",
    "load_verified_checkpoint",
    "InferenceResult",
    "InferenceInput",
    "StageRoutingTelemetry",
    "PhysicalQualityTelemetry",
    "MLServiceException",
    "ModelNotLoadedException",
    "CheckpointNotFoundException",
    "CheckpointHashMismatchException",
    "IncompatibleCheckpointException",
    "InvalidInputShapeException",
    "InvalidDtypeException",
    "InferenceExecutionException",
    "InferenceService",
    "inference_service",
]
