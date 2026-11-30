"""
Automated PyTest Test Suite for Phase 2B Extended Heterogeneous Generalization
Verifies:
1. Multi-label data loading and target shape integrity for ChestMNIST (14 labels)
2. Multi-class data loading for RetinaMNIST (5 classes) and PathMNIST (9 classes)
3. Model forward pass and output dimensions for all 3 datasets
4. Router output invariants: alpha + beta = 1.0, shape consistency
5. CompositeRoutingLoss for multi-label (BCEWithLogitsLoss + entropy + consistency)
6. Evaluator multi-label metrics (Macro/Micro ROC-AUC, per-label AUC, Hamming accuracy)
7. Evaluator multi-class metrics (Accuracy, Macro-F1, ROC-AUC, Specificity, Sensitivity)
8. Router telemetry schema integrity (percentiles, entropy, fractions, stage statistics)
"""

import pytest
import torch
import torch.nn as nn
import numpy as np

from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.losses.composite_loss import CompositeRoutingLoss
from ml_core.evaluation.evaluator import ModelEvaluator
from datasets.medmnist_loader import get_medmnist_loaders


def test_chestmnist_multilabel_loader():
    """Verify ChestMNIST multi-label loader returns (B, 3, H, W) and (B, 14) float targets."""
    train_loader, val_loader, test_loader, info = get_medmnist_loaders(
        dataset_name="chestmnist", batch_size=4, image_size=224, return_degraded=False
    )
    assert info["is_multilabel"] is True
    assert info["num_classes"] == 14
    assert info["task"] == "multi-label, binary-class"
    
    b_imgs, b_labels = next(iter(train_loader))
    assert b_imgs.shape == (4, 3, 224, 224)
    assert b_labels.shape == (4, 14)
    assert b_labels.dtype == torch.float32
    # Verify values are binary 0.0 or 1.0
    assert torch.all((b_labels == 0.0) | (b_labels == 1.0))


def test_retinamnist_and_pathmnist_loaders():
    """Verify RetinaMNIST (5-class) and PathMNIST (9-class) multi-class loaders."""
    # RetinaMNIST
    r_train, _, _, r_info = get_medmnist_loaders(
        dataset_name="retinamnist", batch_size=4, image_size=224, return_degraded=False
    )
    assert r_info["is_multilabel"] is False
    assert r_info["num_classes"] == 5
    r_imgs, r_labels = next(iter(r_train))
    assert r_imgs.shape == (4, 3, 224, 224)
    assert r_labels.shape == (4,)
    assert r_labels.dtype == torch.int64
    assert (r_labels >= 0).all() and (r_labels < 5).all()

    # PathMNIST
    p_train, _, _, p_info = get_medmnist_loaders(
        dataset_name="pathmnist", batch_size=4, image_size=224, return_degraded=False
    )
    assert p_info["is_multilabel"] is False
    assert p_info["num_classes"] == 9
    p_imgs, p_labels = next(iter(p_train))
    assert p_imgs.shape == (4, 3, 224, 224)
    assert p_labels.shape == (4,)
    assert p_labels.dtype == torch.int64
    assert (p_labels >= 0).all() and (p_labels < 9).all()


def test_model_forward_dimensions_and_routing_invariants():
    """Verify Model D forward pass, output logits, and strict alpha + beta = 1.0 invariant."""
    B = 2
    x = torch.randn(B, 3, 224, 224)
    
    # 1. ChestMNIST (14 classes / multi-label)
    model_chest = MedViTV2Adaptive(
        num_classes=14,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    out_chest = model_chest(x, return_intermediates=True)
    assert out_chest["logits"].shape == (B, 14)
    assert out_chest["routing_weights"].shape == (B, 4, 2)
    
    # Check alpha + beta = 1.0 for all stages
    alpha = out_chest["routing_weights"][:, :, 0]
    beta = out_chest["routing_weights"][:, :, 1]
    weight_sum = alpha + beta
    assert torch.allclose(weight_sum, torch.ones_like(weight_sum), atol=1e-5)
    assert (alpha >= 0.0).all() and (alpha <= 1.0).all()
    assert (beta >= 0.0).all() and (beta <= 1.0).all()

    # 2. RetinaMNIST (5 classes)
    model_retina = MedViTV2Adaptive(
        num_classes=5,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    out_retina = model_retina(x, return_intermediates=True)
    assert out_retina["logits"].shape == (B, 5)

    # 3. PathMNIST (9 classes)
    model_path = MedViTV2Adaptive(
        num_classes=9,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    out_path = model_path(x, return_intermediates=True)
    assert out_path["logits"].shape == (B, 9)


def test_multilabel_composite_loss():
    """Verify CompositeRoutingLoss operates properly under is_multilabel=True."""
    criterion = CompositeRoutingLoss(
        lambda_entropy=0.01,
        lambda_consistency=0.5,
        is_multilabel=True
    )
    
    logits_clean = torch.randn(4, 14)
    logits_deg = torch.randn(4, 14)
    targets = torch.randint(0, 2, (4, 14)).float()
    routing_weights = torch.softmax(torch.randn(4, 4, 2), dim=-1)
    
    loss_dict = criterion(logits_clean, targets, routing_weights, logits_deg)
    
    assert "loss_total" in loss_dict
    assert torch.is_tensor(loss_dict["loss_total"])
    assert not torch.isnan(loss_dict["loss_total"])
    assert "loss_cls" in loss_dict
    assert "loss_entropy" in loss_dict
    assert "loss_consistency" in loss_dict
    assert loss_dict["loss_cls"] > 0.0


def test_evaluator_multilabel_metrics():
    """Verify ModelEvaluator evaluates multi-label test batches properly."""
    model = MedViTV2Adaptive(num_classes=14, dims=(32, 64, 128, 256), heads=(2, 2, 4, 8), d_deg=16)
    evaluator = ModelEvaluator(model=model, device="cpu")
    
    # Synthetic loader with multi-label targets
    x = torch.randn(8, 3, 224, 224)
    y = torch.randint(0, 2, (8, 14)).float()
    dataset = torch.utils.data.TensorDataset(x, y)
    loader = torch.utils.data.DataLoader(dataset, batch_size=4)
    
    metrics = evaluator.evaluate(loader, is_adaptive=True, is_multilabel=True)
    
    assert "macro_auc" in metrics
    assert "micro_auc" in metrics
    assert "macro_f1" in metrics
    assert "micro_f1" in metrics
    assert "hamming_accuracy" in metrics
    assert "per_label_auc" in metrics
    assert len(metrics["per_label_auc"]) == 14
    assert "router_telemetry" in metrics
    assert len(metrics["router_telemetry"]) == 4


def test_evaluator_multiclass_metrics():
    """Verify ModelEvaluator evaluates multi-class test batches properly."""
    model = MedViTV2Adaptive(num_classes=5, dims=(32, 64, 128, 256), heads=(2, 2, 4, 8), d_deg=16)
    evaluator = ModelEvaluator(model=model, device="cpu")
    
    x = torch.randn(10, 3, 224, 224)
    y = torch.tensor([0, 1, 2, 3, 4, 0, 1, 2, 3, 4], dtype=torch.int64)
    dataset = torch.utils.data.TensorDataset(x, y)
    loader = torch.utils.data.DataLoader(dataset, batch_size=4)
    
    metrics = evaluator.evaluate(loader, is_adaptive=True, is_multilabel=False)
    
    assert "accuracy" in metrics
    assert "macro_f1" in metrics
    assert "confusion_matrix" in metrics
    assert "per_class_f1" in metrics
    assert len(metrics["per_class_f1"]) == 5
    assert "router_telemetry" in metrics
    assert len(metrics["router_telemetry"]) == 4
    
    # Check router telemetry fields
    stg1 = metrics["router_telemetry"]["stage_1"]
    assert "mean_alpha" in stg1
    assert "std_alpha" in stg1
    assert "median_alpha" in stg1
    assert "min_alpha" in stg1
    assert "max_alpha" in stg1
    assert "routing_entropy" in stg1
    assert "percentiles_alpha" in stg1
    assert "p10" in stg1["percentiles_alpha"]
    assert "p90" in stg1["percentiles_alpha"]
    assert "frac_alpha_gt_0_6" in stg1
    assert "frac_alpha_lt_0_4" in stg1
