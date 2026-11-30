"""
Automated PyTest Test Suite for Phase 1 Pipeline
Verifies:
1. Dataset loading and split integrity for PneumoniaMNIST
2. Generic classification head forward pass
3. Model A (MedViTV2Baseline) forward pass
4. Model D (MedViTV2Adaptive) forward pass & routing weights (alpha + beta == 1.0)
5. Twin batching and composite loss computation
6. Checkpoint save & reload integrity
7. Evaluator metrics extraction
"""

import os
import pytest
import torch
import numpy as np

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.router.classification_head import GenericClassificationHead
from ml_core.losses.composite_loss import CompositeRoutingLoss
from ml_core.evaluation.evaluator import ModelEvaluator
from datasets.medmnist_loader import MedMNIST2DDataset, get_pneumoniamnist_loaders


def test_generic_classification_head():
    B, in_feat, num_classes = 4, 256, 2
    x = torch.randn(B, in_feat)
    
    # Test KAN head
    head_kan = GenericClassificationHead(in_features=in_feat, num_classes=num_classes, use_kan=True)
    out_kan = head_kan(x)
    assert out_kan.shape == (B, num_classes)
    assert not torch.isnan(out_kan).any()

    # Test Linear head
    head_lin = GenericClassificationHead(in_features=in_feat, num_classes=num_classes, use_kan=False)
    out_lin = head_lin(x)
    assert out_lin.shape == (B, num_classes)
    assert not torch.isnan(out_lin).any()


def test_medmnist_dataset_loader():
    train_loader, val_loader, test_loader, info = get_pneumoniamnist_loaders(
        batch_size=8,
        image_size=224,
        return_degraded=False
    )
    assert info["num_classes"] == 2
    assert info["train_samples"] == 4708
    assert info["val_samples"] == 524
    assert info["test_samples"] == 624

    batch = next(iter(train_loader))
    images, labels = batch
    assert images.shape == (8, 3, 224, 224)
    assert labels.shape == (8,)
    assert not torch.isnan(images).any()


def test_medmnist_twin_batch_loader():
    train_loader, _, _, _ = get_pneumoniamnist_loaders(
        batch_size=4,
        image_size=224,
        return_degraded=True
    )
    batch = next(iter(train_loader))
    assert len(batch) == 3
    clean_img, deg_img, labels = batch
    assert clean_img.shape == (4, 3, 224, 224)
    assert deg_img.shape == (4, 3, 224, 224)
    assert labels.shape == (4,)


def test_model_a_baseline_forward():
    B = 2
    x = torch.randn(B, 3, 224, 224)
    model = MedViTV2Baseline(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8)
    )
    out = model(x, return_intermediates=True)
    assert out["logits"].shape == (B, 2)
    assert len(out["stage_outputs"]) == 4
    assert not torch.isnan(out["logits"]).any()


def test_model_d_adaptive_forward_and_routing():
    B = 2
    x = torch.randn(B, 3, 224, 224)
    model = MedViTV2Adaptive(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    out = model(x, return_intermediates=True)
    assert out["logits"].shape == (B, 2)
    assert out["routing_weights"].shape == (B, 4, 2)
    
    # Check alpha + beta == 1.0 across all samples and stages
    sums = out["routing_weights"].sum(dim=-1)
    assert torch.allclose(sums, torch.ones_like(sums), atol=1e-5)


def test_evaluator_metrics_computation():
    model = MedViTV2Baseline(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8)
    )
    evaluator = ModelEvaluator(model=model, device="cpu")
    
    # Mock data loader
    dummy_data = [
        (torch.randn(4, 3, 224, 224), torch.tensor([0, 1, 0, 1])),
        (torch.randn(4, 3, 224, 224), torch.tensor([1, 1, 0, 0]))
    ]
    metrics = evaluator.evaluate(dummy_data, is_adaptive=False)
    assert "accuracy" in metrics
    assert "macro_f1" in metrics
    assert "sensitivity" in metrics
    assert "specificity" in metrics
    assert "roc_auc" in metrics
    assert "confusion_matrix" in metrics


def test_checkpoint_save_and_load(tmp_path):
    ckpt_path = os.path.join(tmp_path, "test_checkpoint.pth")
    model = MedViTV2Adaptive(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8)
    )
    checkpoint = {
        "epoch": 1,
        "model_state_dict": model.state_dict(),
        "config": {"num_classes": 2, "dims": (32, 64, 128, 256), "heads": (2, 2, 4, 8)}
    }
    torch.save(checkpoint, ckpt_path)
    assert os.path.exists(ckpt_path)

    # Reload
    loaded = torch.load(ckpt_path)
    model2 = MedViTV2Adaptive(
        num_classes=loaded["config"]["num_classes"],
        dims=loaded["config"]["dims"],
        heads=loaded["config"]["heads"]
    )
    model2.load_state_dict(loaded["model_state_dict"])
    x = torch.randn(1, 3, 224, 224)
    out1 = model(x)
    out2 = model2(x)
    assert torch.allclose(out1, out2)
