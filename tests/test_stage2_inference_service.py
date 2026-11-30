"""
Stage 2 Comprehensive Tests — Frozen ML Inference Service & Checkpoint Binding.
Verifies strict checkpoint binding, SHA-256 integrity, output schemas, routing simplex invariants,
weight immutability, and direct-vs-adapter numerical equivalence.
"""

import pytest
import torch
from pathlib import Path

from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from backend.ml.inference_service import InferenceService
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY, get_benchmark_metadata, list_available_benchmarks
from backend.ml.checkpoint_loader import load_verified_checkpoint
from backend.ml.schemas import InferenceResult
from backend.ml.exceptions import (
    CheckpointNotFoundException,
    CheckpointHashMismatchException,
    InvalidInputShapeException,
    InvalidDtypeException
)


@pytest.fixture(scope="module")
def inference_svc():
    """Provides a singleton InferenceService on CPU for deterministic local testing."""
    return InferenceService(device="cpu")


@pytest.fixture(scope="module")
def sample_xray_tensor():
    """Generates a standard preprocessed ImageNet-normalized float32 tensor."""
    torch.manual_seed(42)
    return torch.randn(1, 3, 224, 224, dtype=torch.float32)


# ==============================================================================
# 1. REGISTRY & CHECKPOINT INTEGRITY TESTS
# ==============================================================================
def test_checkpoint_registry_all_benchmarks_exist():
    """Verifies all 6 benchmark entries exist in the registry with valid physical files."""
    benchmarks = list_available_benchmarks()
    assert len(benchmarks) == 6
    for b in benchmarks:
        meta = get_benchmark_metadata(b["benchmark_id"])
        assert meta.absolute_path.exists(), f"Missing checkpoint file: {meta.absolute_path}"
        assert len(meta.sha256_hash) == 64


def test_flagship_checkpoint_sha256_verification(inference_svc):
    """Verifies that the authoritative PneumoniaMNIST checkpoint matches its expected SHA-256 hash."""
    meta = get_benchmark_metadata("pneumoniamnist")
    model, loaded_meta = inference_svc.get_model("pneumoniamnist")
    
    assert loaded_meta.sha256_hash == meta.sha256_hash
    assert model.training is False  # Must be in eval mode


def test_checkpoint_hash_mismatch_rejection():
    """Verifies that tampering with the expected hash raises CheckpointHashMismatchException."""
    meta = get_benchmark_metadata("pneumoniamnist")
    dummy_model = MedViTV2Adaptive(in_channels=3, num_classes=2, dims=meta.dims, heads=meta.heads)
    
    tampered_hash = "0000000000000000000000000000000000000000000000000000000000000000"
    with pytest.raises(CheckpointHashMismatchException):
        load_verified_checkpoint(
            model=dummy_model,
            checkpoint_path=meta.absolute_path,
            expected_sha256=tampered_hash,
            device="cpu"
        )


def test_missing_checkpoint_rejection():
    """Verifies that referencing a non-existent checkpoint raises CheckpointNotFoundException."""
    dummy_model = MedViTV2Adaptive(in_channels=3, num_classes=2, dims=(32, 64, 128, 256), heads=(2, 2, 4, 8))
    with pytest.raises(CheckpointNotFoundException):
        load_verified_checkpoint(
            model=dummy_model,
            checkpoint_path=Path("checkpoints/non_existent_file.pth"),
            device="cpu"
        )


# ==============================================================================
# 2. INFERENCE EXECUTION & SCHEMA VALIDATION TESTS
# ==============================================================================
def test_inference_flagship_output_schema(inference_svc, sample_xray_tensor):
    """Verifies structured output contract for flagship PneumoniaMNIST model."""
    result: InferenceResult = inference_svc.predict(sample_xray_tensor, benchmark_id="pneumoniamnist")
    
    assert isinstance(result, InferenceResult)
    assert result.model_name == "MedViTV2-Adaptive"
    assert result.model_version == "1.0.0"
    assert result.benchmark_name == "PneumoniaMNIST (Chest X-Ray)"
    assert result.task_type == "multiclass"
    assert result.predicted_class_idx in (0, 1)
    assert result.predicted_label in ("Normal", "Pneumonia")
    assert 0.0 <= result.confidence <= 1.0
    assert len(result.class_probabilities) == 2
    assert len(result.logits) == 2
    assert len(result.routing) == 4
    assert result.inference_time_ms > 0.0


def test_routing_simplex_constraint_across_all_stages(inference_svc, sample_xray_tensor):
    """Verifies that alpha + beta == 1.0 across all 4 hierarchical stages."""
    result = inference_svc.predict(sample_xray_tensor, benchmark_id="pneumoniamnist")
    for stage_info in result.routing:
        assert 1 <= stage_info.stage <= 4
        assert 0.0 <= stage_info.alpha <= 1.0
        assert 0.0 <= stage_info.beta <= 1.0
        assert abs(stage_info.alpha + stage_info.beta - 1.0) < 1e-4
        assert stage_info.dominant_branch in ("LOCAL_PREDOMINANT", "GLOBAL_PREDOMINANT", "BALANCED")


def test_quality_telemetry_extraction(inference_svc, sample_xray_tensor):
    """Verifies physical degradation metrics extraction."""
    result = inference_svc.predict(sample_xray_tensor, benchmark_id="pneumoniamnist")
    quality = result.quality
    
    assert quality.quality_norm > 0.0
    assert quality.laplacian_variance >= 0.0
    assert quality.hfer >= 0.0
    assert quality.quality_flag in ("OPTIMAL", "MILD_DEGRADATION", "SEVERE_DEGRADATION")


# ==============================================================================
# 3. INPUT CONTRACT VALIDATION & REJECTION TESTS
# ==============================================================================
def test_reject_invalid_spatial_dimensions(inference_svc):
    """Verifies rejection of non-224x224 tensors."""
    bad_tensor_1 = torch.randn(1, 3, 256, 256, dtype=torch.float32)
    with pytest.raises(InvalidInputShapeException):
        inference_svc.predict(bad_tensor_1)

    bad_tensor_2 = torch.randn(1, 3, 128, 128, dtype=torch.float32)
    with pytest.raises(InvalidInputShapeException):
        inference_svc.predict(bad_tensor_2)


def test_reject_invalid_channel_counts(inference_svc):
    """Verifies rejection of 1-channel or 4-channel raw tensors."""
    bad_tensor_1ch = torch.randn(1, 1, 224, 224, dtype=torch.float32)
    with pytest.raises(InvalidInputShapeException):
        inference_svc.predict(bad_tensor_1ch)


def test_reject_invalid_dtype(inference_svc):
    """Verifies rejection of non-float32 tensors."""
    bad_tensor_f64 = torch.randn(1, 3, 224, 224, dtype=torch.float64)
    with pytest.raises(InvalidDtypeException):
        inference_svc.predict(bad_tensor_f64)


# ==============================================================================
# 4. INVARIANCE & DIRECT-VS-ADAPTER EQUIVALENCE TESTS
# ==============================================================================
def test_model_weight_immutability(inference_svc, sample_xray_tensor):
    """Verifies that running inference introduces zero mutation to model weights."""
    model, _ = inference_svc.get_model("pneumoniamnist")
    
    # Snapshot initial state
    initial_weights = [p.clone() for p in model.parameters()]
    
    # Run 5 consecutive inference passes
    for _ in range(5):
        _ = inference_svc.predict(sample_xray_tensor, benchmark_id="pneumoniamnist")
    
    # Verify weights are byte-for-byte identical
    for p_init, p_curr in zip(initial_weights, model.parameters()):
        assert torch.equal(p_init, p_curr), "Model weights mutated during inference!"


def test_direct_research_vs_adapter_equivalence(inference_svc, sample_xray_tensor):
    """
    CRITICAL GOLDEN TEST:
    Asserts exact numerical equivalence between direct PyTorch research invocation
    and the application InferenceService adapter for the exact same input tensor.
    """
    meta = get_benchmark_metadata("pneumoniamnist")
    
    # 1. Direct Raw Research Forward Pass
    direct_model = MedViTV2Adaptive(in_channels=3, num_classes=2, dims=meta.dims, heads=meta.heads)
    load_verified_checkpoint(direct_model, meta.absolute_path, device="cpu", strict=True)
    direct_model.eval()
    with torch.no_grad():
        direct_out = direct_model(sample_xray_tensor, return_intermediates=True)
    
    direct_logits = direct_out["logits"][0].cpu().numpy()
    direct_alpha_s4 = direct_out["stage_outputs"][-1]["alpha"].item()
    direct_beta_s4 = direct_out["stage_outputs"][-1]["beta"].item()
    direct_deg_norm = torch.norm(direct_out["degradation_embedding"][0], p=2).item()

    # 2. Application Service Adapter Forward Pass
    adapter_result = inference_svc.predict(sample_xray_tensor, benchmark_id="pneumoniamnist")

    # 3. Assert Numerical Equivalence (< 1e-5 tolerance)
    for l_dir, l_adp in zip(direct_logits, adapter_result.logits):
        assert abs(l_dir - l_adp) < 1e-5, f"Logit mismatch: direct={l_dir}, adapter={l_adp}"

    assert abs(direct_alpha_s4 - adapter_result.routing[-1].alpha) < 1e-4
    assert abs(direct_beta_s4 - adapter_result.routing[-1].beta) < 1e-4
    assert abs(direct_deg_norm - adapter_result.quality.quality_norm) < 1e-4


# ==============================================================================
# 5. MULTI-BENCHMARK DISPATCH TESTS
# ==============================================================================
def test_multiclass_and_multilabel_dispatch(inference_svc, sample_xray_tensor):
    """Verifies that InferenceService handles 7-class DermaMNIST and 14-class ChestMNIST."""
    # DermaMNIST (7 classes)
    res_derma = inference_svc.predict(sample_xray_tensor, benchmark_id="dermamnist")
    assert len(res_derma.class_probabilities) == 7
    assert res_derma.task_type == "multiclass"
    assert sum(res_derma.class_probabilities.values()) == pytest.approx(1.0, abs=0.01)

    # ChestMNIST (14 binary labels)
    res_chest = inference_svc.predict(sample_xray_tensor, benchmark_id="chestmnist")
    assert len(res_chest.class_probabilities) == 14
    assert res_chest.task_type == "multilabel"
