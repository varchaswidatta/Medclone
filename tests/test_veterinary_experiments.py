"""
Unit & Integration Tests for Veterinary Medical Image Validation Extension
Verifies:
1. Veterinary dataset loading and batch formatting.
2. Model A baseline forward pass & output shapes on veterinary data.
3. Model D adaptive forward pass, router weights (alpha + beta = 1.0), and quality encoder output (d=16).
4. Domain-agnostic integrity: No species/domain metadata passed to models.
5. Composite loss computation on veterinary batches.
6. Robustness degradation response and router telemetry.
"""

import os
import pytest
import torch
import numpy as np

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.losses.composite_loss import CompositeRoutingLoss
from ml_core.router.quality_encoder import DegradationQualityEncoder
from ml_core.evaluation.evaluator import ModelEvaluator
from datasets.veterinary_loader import VeterinaryDataset, get_veterinary_loaders


@pytest.fixture
def dummy_data_path(tmp_path):
    """Creates a temporary dummy .npz file if real dataset is not in default path."""
    npz_path = os.path.join("data", "veterinary", "canine_thoracic_xray.npz")
    if os.path.exists(npz_path):
        return "data/veterinary"
    
    # Create synthetic npz in tmp_path
    save_dir = str(tmp_path / "veterinary")
    os.makedirs(save_dir, exist_ok=True)
    fpath = os.path.join(save_dir, "canine_thoracic_xray.npz")
    
    np.savez_compressed(
        fpath,
        train_images=np.random.randint(0, 255, (10, 224, 224, 3), dtype=np.uint8),
        train_labels=np.random.randint(0, 3, (10,), dtype=np.int64),
        val_images=np.random.randint(0, 255, (4, 224, 224, 3), dtype=np.uint8),
        val_labels=np.random.randint(0, 3, (4,), dtype=np.int64),
        test_images=np.random.randint(0, 255, (4, 224, 224, 3), dtype=np.uint8),
        test_labels=np.random.randint(0, 3, (4,), dtype=np.int64),
        classes=np.array(["Normal", "Cardiomegaly", "Microcardia"])
    )
    return save_dir


def test_veterinary_dataset_loader(dummy_data_path):
    train_loader, val_loader, test_loader, info = get_veterinary_loaders(
        data_dir=dummy_data_path,
        batch_size=4,
        image_size=224,
        return_degraded=False
    )
    assert info["num_classes"] == 3
    assert "multi-class" in info["task"] or "classification" in info["task"]
    assert "species" in info

    for images, labels in train_loader:
        assert images.shape == (4, 3, 224, 224)
        assert labels.shape == (4,)
        assert images.dtype == torch.float32
        assert labels.dtype == torch.int64
        break


def test_veterinary_twin_loader(dummy_data_path):
    train_loader, _, _, info = get_veterinary_loaders(
        data_dir=dummy_data_path,
        batch_size=2,
        image_size=224,
        return_degraded=True
    )
    for clean, deg, labels in train_loader:
        assert clean.shape == (2, 3, 224, 224)
        assert deg.shape == (2, 3, 224, 224)
        assert labels.shape == (2,)
        break


def test_model_a_baseline_veterinary_forward():
    model_a = MedViTV2Baseline(
        num_classes=3,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8)
    )
    model_a.eval()
    
    # 2 veterinary thoracic radiograph images
    x = torch.randn(2, 3, 224, 224)
    logits = model_a(x)
    
    assert logits.shape == (2, 3)
    assert not torch.isnan(logits).any()


def test_model_d_adaptive_veterinary_forward_and_routing():
    model_d = MedViTV2Adaptive(
        num_classes=3,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    model_d.eval()
    
    x = torch.randn(2, 3, 224, 224)
    out = model_d(x, return_intermediates=True)
    
    logits = out["logits"]
    routing_weights = out["routing_weights"]      # [B, 4, 2]
    d_emb = out["degradation_embedding"]        # [B, 16]
    
    # Verify logits shape
    assert logits.shape == (2, 3)
    
    # Verify router weights sum to 1.0 (alpha + beta = 1.0)
    assert routing_weights.shape == (2, 4, 2)
    sum_weights = routing_weights.sum(dim=-1)  # [B, 4]
    assert torch.allclose(sum_weights, torch.ones_like(sum_weights), atol=1e-5)
    
    # Verify Quality Encoder dimension = 16
    assert d_emb.shape == (2, 16)
    
    # Verify router weights bounded in [0, 1]
    assert (routing_weights >= 0.0).all() and (routing_weights <= 1.0).all()


def test_domain_agnostic_integrity():
    """Confirms no domain or species metadata enters Model A or Model D."""
    model_d = MedViTV2Adaptive(num_classes=3, dims=(32, 64, 128, 256), heads=(2, 2, 4, 8), d_deg=16)
    
    # Forward pass only accepts image tensor 'x'
    x = torch.randn(2, 3, 224, 224)
    
    out = model_d(x)
    assert out.shape == (2, 3)


def test_veterinary_composite_loss():
    model_d = MedViTV2Adaptive(num_classes=3, dims=(32, 64, 128, 256), heads=(2, 2, 4, 8), d_deg=16)
    criterion = CompositeRoutingLoss(is_multilabel=False, lambda_entropy=0.01, lambda_consistency=0.1)
    
    x_clean = torch.randn(2, 3, 224, 224)
    x_deg = torch.randn(2, 3, 224, 224)
    targets = torch.tensor([0, 2], dtype=torch.int64)
    
    out_clean = model_d(x_clean, return_intermediates=True)
    out_deg = model_d(x_deg, return_intermediates=True)
    
    loss_dict = criterion(
        logits=out_clean["logits"],
        targets=targets,
        routing_weights=out_clean["routing_weights"],
        logits_blur=out_deg["logits"]
    )
    
    assert loss_dict["loss_total"] > 0.0
    assert not torch.isnan(loss_dict["loss_total"])
    assert "loss_cls" in loss_dict
    assert "loss_entropy" in loss_dict
    assert "loss_consistency" in loss_dict


def test_veterinary_evaluator_metrics(dummy_data_path):
    _, _, test_loader, _ = get_veterinary_loaders(
        data_dir=dummy_data_path,
        batch_size=2,
        image_size=224
    )
    model_d = MedViTV2Adaptive(num_classes=3, dims=(32, 64, 128, 256), heads=(2, 2, 4, 8), d_deg=16)
    evaluator = ModelEvaluator(model_d, device="cpu")
    
    metrics = evaluator.evaluate(test_loader, is_adaptive=True, is_multilabel=False)
    
    assert "accuracy" in metrics
    assert "macro_f1" in metrics
    assert "roc_auc" in metrics
    assert "sensitivity" in metrics
    assert "confusion_matrix" in metrics
    assert "router_telemetry" in metrics
    
    # Check router telemetry structure
    telem = metrics["router_telemetry"]
    for s in ["stage_1", "stage_2", "stage_3", "stage_4"]:
        assert s in telem
        assert "mean_alpha" in telem[s]
        assert "mean_beta" in telem[s]
        assert "routing_entropy" in telem[s]
        assert np.isclose(telem[s]["mean_alpha"] + telem[s]["mean_beta"], 1.0, atol=1e-4)
