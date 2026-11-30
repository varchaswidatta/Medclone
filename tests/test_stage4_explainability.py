"""
Stage 4 Unit & Integration Tests: Multi-Branch Grad-CAM Explainability Pipeline.
Validates Local (DiNA), Global (KAN/E-MHSA), and Adaptive Fused CAM heatmaps,
Quad-CAM 2x2 composite rendering, parameter immutability, hook teardown,
Stage 1 storage persistence, and database entity integration.
"""

import os
import io
import hashlib
import pytest
import numpy as np
from PIL import Image
import torch

from backend.ml.schemas import InferenceInput
from backend.ml.inference_service import inference_service
from backend.explainability.gradcam_service import GradCAMService, GradCAMResult, gradcam_service
from backend.explainability.quad_cam_generator import QuadCAMGenerator, QuadCAMArtifacts, quad_cam_generator
from backend.explainability.pipeline import ExplainabilityPipeline, ExplainabilityResult, explainability_pipeline
from backend.explainability.exceptions import (
    ExplainabilityException,
    TargetClassInvalidException,
    GradCAMExecutionException
)
from backend.database.session import get_db_context
from backend.database.repository import (
    CaseRepository,
    UploadRepository,
    PredictionRepository,
    ExplanationRepository
)


@pytest.fixture
def sample_inference_input():
    """Generates standardized test InferenceInput."""
    torch.manual_seed(42)
    t = torch.randn(1, 3, 224, 224, dtype=torch.float32)
    return InferenceInput(
        tensor=t,
        benchmark_id="pneumoniamnist",
        metadata={"source": "test_fixture"}
    )


@pytest.fixture
def sample_rgb_224_np():
    """Generates standardized [224, 224, 3] uint8 image array."""
    np.random.seed(42)
    return np.random.randint(50, 200, (224, 224, 3), dtype=np.uint8)


# ==============================================================================
# 1. GRAD-CAM SERVICE TESTS
# ==============================================================================

def test_gradcam_service_three_branches_output(sample_inference_input):
    """Verifies Local, Global, and Adaptive CAMs are computed with valid shapes."""
    result = gradcam_service.compute_explanation(sample_inference_input)

    assert isinstance(result, GradCAMResult)
    assert result.cam_local.shape == (224, 224)
    assert result.cam_global.shape == (224, 224)
    assert result.cam_fused.shape == (224, 224)

    # Invariant: Values strictly within [0.0, 1.0] and finite
    assert np.isfinite(result.cam_local).all()
    assert np.isfinite(result.cam_global).all()
    assert np.isfinite(result.cam_fused).all()

    assert (result.cam_local >= 0.0).all() and (result.cam_local <= 1.0).all()
    assert (result.cam_global >= 0.0).all() and (result.cam_global <= 1.0).all()
    assert (result.cam_fused >= 0.0).all() and (result.cam_fused <= 1.0).all()


def test_gradcam_explicit_target_class(sample_inference_input):
    """Verifies target class selection."""
    res_class_0 = gradcam_service.compute_explanation(sample_inference_input, target_class=0)
    assert res_class_0.target_class_idx == 0
    assert res_class_0.target_class_label == "Normal"

    res_class_1 = gradcam_service.compute_explanation(sample_inference_input, target_class=1)
    assert res_class_1.target_class_idx == 1
    assert res_class_1.target_class_label == "Pneumonia"


def test_gradcam_invalid_target_class_rejection(sample_inference_input):
    """Verifies out-of-bounds target class index raises TargetClassInvalidException."""
    with pytest.raises(TargetClassInvalidException):
        gradcam_service.compute_explanation(sample_inference_input, target_class=99)


def test_gradcam_multilabel_chestmnist():
    """Verifies Grad-CAM works across heterogeneous multilabel benchmarks."""
    t = torch.randn(1, 3, 224, 224, dtype=torch.float32)
    inp = InferenceInput(tensor=t, benchmark_id="chestmnist")

    # Select Cardiomegaly (index 1 in ChestMNIST)
    res = gradcam_service.compute_explanation(inp, target_class=1)
    assert res.target_class_idx == 1
    assert res.target_class_label == "Cardiomegaly"
    assert res.cam_fused.shape == (224, 224)


# ==============================================================================
# 2. PARAMETER IMMUTABILITY & HOOK SAFETY TESTS
# ==============================================================================

def test_gradcam_model_weight_immutability(sample_inference_input):
    """
    CRITICAL TEST: Verifies model weights and biases are 100% bit-for-bit identical
    before and after executing Multi-Branch Grad-CAM.
    """
    model, _ = inference_service.get_model("pneumoniamnist")

    # Compute parameter hash before CAM
    hasher_before = hashlib.sha256()
    for p in model.parameters():
        hasher_before.update(p.detach().cpu().numpy().tobytes())
    hash_before = hasher_before.hexdigest()

    # Run Grad-CAM 5 times consecutively
    for _ in range(5):
        _ = gradcam_service.compute_explanation(sample_inference_input)

    # Compute parameter hash after CAM
    hasher_after = hashlib.sha256()
    for p in model.parameters():
        hasher_after.update(p.detach().cpu().numpy().tobytes())
    hash_after = hasher_after.hexdigest()

    assert hash_before == hash_after, "Model parameters were mutated during Grad-CAM execution!"


def test_gradcam_gradient_teardown_and_eval_preservation(sample_inference_input):
    """Verifies model gradients are cleared and evaluation mode remains active."""
    model, _ = inference_service.get_model("pneumoniamnist")

    _ = gradcam_service.compute_explanation(sample_inference_input)

    # Verify model is in eval mode
    assert not model.training

    # Verify all parameter gradients are None or zeroed
    for p in model.parameters():
        assert p.grad is None or (p.grad == 0).all()



# ==============================================================================
# 3. QUAD-CAM GENERATOR TESTS
# ==============================================================================

def test_quad_cam_generator_composite_rendering(sample_inference_input, sample_rgb_224_np):
    """Verifies individual overlays and 2x2 composite figure rendering."""
    cam_res = gradcam_service.compute_explanation(sample_inference_input)
    generator = QuadCAMGenerator(default_colormap="turbo")

    artifacts = generator.generate_quad_cam(
        img_rgb_np=sample_rgb_224_np,
        gradcam_result=cam_res
    )

    assert isinstance(artifacts, QuadCAMArtifacts)
    assert artifacts.img_input_pil.size == (224, 224)
    assert artifacts.img_local_pil.size == (224, 224)
    assert artifacts.img_global_pil.size == (224, 224)
    assert artifacts.img_fused_pil.size == (224, 224)

    # Verify composite image dimensions
    w, h = artifacts.quad_composite_pil.size
    assert w >= 800 and h >= 800  # High-resolution matplotlib rendering


# ==============================================================================
# 4. EXPLAINABILITY PIPELINE & DB INTEGRATION TESTS
# ==============================================================================

def test_explainability_pipeline_storage_and_database(sample_inference_input, sample_rgb_224_np):
    """Verifies end-to-end explanation pipeline with storage persistence and database linkage."""
    pipeline = ExplainabilityPipeline()

    with get_db_context() as db:
        # Create case, upload, and prediction records in DB
        case = CaseRepository.create(db=db, patient_synthetic_id="TEST-EXP-CASE-01")
        upload = UploadRepository.create(db=db, filename="xray.png", case_id=case.id)
        prediction = PredictionRepository.create(
            db=db,
            upload_id=upload.id,
            case_id=case.id,
            predicted_class=1,
            diagnosis_name="Pneumonia",
            confidence=0.88
        )

        res = pipeline.process(
            input_data=sample_inference_input,
            img_rgb_224_np=sample_rgb_224_np,
            prediction_id=prediction.id,
            persist_to_storage=True,
            persist_to_db=True,
            db_session=db
        )

        assert isinstance(res, ExplainabilityResult)
        assert res.explanation_id is not None
        assert res.stored_artifact_paths is not None
        assert "cam_quad" in res.stored_artifact_paths
        assert "cam_local" in res.stored_artifact_paths
        assert "cam_global" in res.stored_artifact_paths
        assert "cam_fused" in res.stored_artifact_paths

        # Verify DB record
        db_exp = db.query(ExplanationRepository.get_by_id(db, res.explanation_id) if hasattr(ExplanationRepository, "get_by_id") else None)
        # Direct query
        from backend.database.models import Explanation
        db_exp = db.query(Explanation).filter(Explanation.id == res.explanation_id).first()

        assert db_exp is not None
        assert db_exp.prediction_id == prediction.id
        assert db_exp.target_class_idx == res.gradcam_result.target_class_idx
        assert db_exp.cam_fused_path == res.stored_artifact_paths["cam_fused"]
