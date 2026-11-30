"""
Automated PyTest Test Suite for Phase 2 Experiments
Verifies:
1. Router diagnostic audit & gradient flow verification
2. Entropy loss calculation & mathematical consistency
3. Degradation engine & QualityEncoder physical feature extraction
4. Generic multi-dataset loader (PneumoniaMNIST & DermaMNIST)
5. Ablation model variants (d_deg=0 vs d_deg=16)
6. Multi-Branch Grad-CAM explainability pipeline
"""

import os
import pytest
import torch
import torch.nn as nn
import numpy as np
import torchvision.transforms as T

from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.router.quality_encoder import DegradationQualityEncoder
from ml_core.losses.composite_loss import CompositeRoutingLoss
from ml_core.evaluation.diagnostics import RouterDiagnosticAuditor
from ml_core.explainability.gradcam import MultiBranchGradCAM
from datasets.medmnist_loader import get_medmnist_loaders, get_pneumoniamnist_loaders


def test_router_diagnostic_gradient_flow():
    model = MedViTV2Adaptive(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    auditor = RouterDiagnosticAuditor(model=model, device="cpu")
    
    x_clean = torch.randn(2, 3, 224, 224)
    x_deg = torch.randn(2, 3, 224, 224)
    targets = torch.tensor([0, 1])
    
    grad_report, loss_dict = auditor.audit_gradient_flow(x_clean, x_deg, targets)
    
    assert "quality_encoder" in grad_report
    assert "loss_total" in loss_dict
    for s in ["stage_1", "stage_2", "stage_3", "stage_4"]:
        assert s in grad_report


def test_entropy_regularization_dynamics():
    criterion = CompositeRoutingLoss(lambda_entropy=0.01, lambda_consistency=0.0)
    
    # 1. Perfectly balanced routing [0.5, 0.5]
    p_uniform = torch.tensor([[[0.5, 0.5], [0.5, 0.5], [0.5, 0.5], [0.5, 0.5]]])
    loss_ent_uniform = criterion.router_entropy_loss(p_uniform).item()
    # H(0.5, 0.5) = - (0.5 ln 0.5 + 0.5 ln 0.5) = ln(2) approx 0.6931
    # Our code minimizes -H: loss = - 0.6931
    assert np.isclose(loss_ent_uniform, -np.log(2.0), atol=1e-3)
    
    # 2. Extreme collapsed routing [0.99, 0.01]
    p_collapsed = torch.tensor([[[0.99, 0.01], [0.99, 0.01], [0.99, 0.01], [0.99, 0.01]]])
    loss_ent_collapsed = criterion.router_entropy_loss(p_collapsed).item()
    # H(collapsed) is close to 0, so -H is higher (closer to 0) than -0.6931
    assert loss_ent_collapsed > loss_ent_uniform


def test_quality_encoder_physical_features():
    qe = DegradationQualityEncoder(in_channels=3, d_deg=16)
    
    # Create clean image with high frequency sharp edges
    clean = torch.zeros(2, 3, 224, 224)
    clean[:, :, 50:150, 50:150] = 1.0
    
    # Create blurred image
    blurred = T.GaussianBlur(kernel_size=11, sigma=(3.0, 3.0))(clean)
    
    # Extract features via forward pass
    emb_clean, clean_metrics = qe(clean)
    emb_blur, blur_metrics = qe(blurred)
    
    assert np.mean(blur_metrics["laplacian_variance"]) < np.mean(clean_metrics["laplacian_variance"])
    assert np.mean(blur_metrics["hfer"]) < np.mean(clean_metrics["hfer"])
    
    # Test forward pass embedding shape
    assert emb_clean.shape == (2, 16)
    assert not torch.isnan(emb_clean).any()


def test_multi_dataset_dispatchers():
    # Test Pneumonia (2 classes)
    p_train, _, _, p_info = get_medmnist_loaders(dataset_name="pneumoniamnist", batch_size=4, image_size=224)
    assert p_info["num_classes"] == 2
    b_img, b_lbl = next(iter(p_train))
    assert b_img.shape == (4, 3, 224, 224)
    assert b_lbl.shape == (4,)
    
    # Test Derma (7 classes)
    d_train, _, _, d_info = get_medmnist_loaders(dataset_name="dermamnist", batch_size=4, image_size=224)
    assert d_info["num_classes"] == 7
    d_img, d_lbl = next(iter(d_train))
    assert d_img.shape == (4, 3, 224, 224)
    assert d_lbl.shape == (4,)


def test_ablation_model_architectures():
    B = 2
    x = torch.randn(B, 3, 224, 224)
    
    # Config 2: No Quality Encoder (d_deg=0)
    model_no_qe = MedViTV2Adaptive(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=0
    )
    assert model_no_qe.d_deg == 0
    out_no_qe = model_no_qe(x, return_intermediates=True)
    assert out_no_qe["logits"].shape == (B, 2)
    assert out_no_qe["routing_weights"].shape == (B, 4, 2)
    
    # Config 5: Full Model (d_deg=16)
    model_full = MedViTV2Adaptive(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    assert model_full.d_deg == 16
    out_full = model_full(x, return_intermediates=True)
    assert out_full["logits"].shape == (B, 2)
    assert out_full["routing_weights"].shape == (B, 4, 2)


def test_multibranch_gradcam_heatmaps():
    model = MedViTV2Adaptive(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )
    gradcam = MultiBranchGradCAM(model=model, target_stage_idx=-1)
    
    x = torch.randn(1, 3, 224, 224)
    cam_dict = gradcam.compute_cam(x, target_class=1)
    
    assert "cam_local" in cam_dict
    assert "cam_global" in cam_dict
    assert "cam_fused" in cam_dict
    
    assert cam_dict["cam_local"].shape == (224, 224)
    assert cam_dict["cam_global"].shape == (224, 224)
    assert cam_dict["cam_fused"].shape == (224, 224)
    
    assert (cam_dict["cam_local"] >= 0.0).all() and (cam_dict["cam_local"] <= 1.0).all()
    assert (cam_dict["cam_global"] >= 0.0).all() and (cam_dict["cam_global"] <= 1.0).all()
    assert (cam_dict["cam_fused"] >= 0.0).all() and (cam_dict["cam_fused"] <= 1.0).all()
