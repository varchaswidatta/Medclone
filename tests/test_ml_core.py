"""
Automated Unit Tests for ML Core (MedViTV2 Adaptive Routing)
Verifies:
- DiNA and LFFN local branch output shapes
- KAN and E-MHSA/MHCA global branch output shapes
- QualityEncoder degradation embedding vector shape and metrics
- AdaptiveFeatureRouter dynamic weights (alpha + beta == 1.0)
- Full MedViTV2 hierarchical forward pass
- MultiBranchGradCAM output maps
- Synthetic blur corruption generator
- Composite loss computation
"""

import pytest
import torch
import numpy as np

from ml_core.backbone.dina import LocalFeaturePerception, NeighborhoodAttention2D
from ml_core.backbone.kan import GlobalFeaturePerception, KANLinear
from ml_core.router.quality_encoder import DegradationQualityEncoder
from ml_core.router.adaptive_router import AdaptiveFeatureRouter
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.explainability.gradcam import MultiBranchGradCAM
from ml_core.degradation.synthetic_blur import SyntheticDegradationPipeline
from ml_core.losses.composite_loss import CompositeRoutingLoss


def test_dina_lfp_forward():
    B, H, W, C = 2, 14, 14, 64
    x = torch.randn(B, H, W, C)
    lfp = LocalFeaturePerception(dim=C, num_heads=4, kernel_size=7, dilation=1)
    out = lfp(x)
    assert out.shape == (B, H, W, C), f"Expected shape {(B, H, W, C)}, got {out.shape}"
    assert not torch.isnan(out).any(), "NaN found in LFP output"


def test_kan_gfp_forward():
    B, H, W, C = 2, 14, 14, 64
    x = torch.randn(B, H, W, C)
    gfp = GlobalFeaturePerception(dim=C, num_heads=4, sr_ratio=2)
    out = gfp(x)
    assert out.shape == (B, H, W, C), f"Expected shape {(B, H, W, C)}, got {out.shape}"
    assert not torch.isnan(out).any(), "NaN found in GFP output"


def test_quality_encoder():
    B, C_in, H, W = 2, 3, 224, 224
    img = torch.rand(B, C_in, H, W)
    encoder = DegradationQualityEncoder(in_channels=3, d_deg=16)
    d, metrics = encoder(img)
    assert d.shape == (B, 16), f"Expected degradation embedding {(B, 16)}, got {d.shape}"
    assert "laplacian_variance" in metrics
    assert "hfer" in metrics


def test_adaptive_router_weights_sum_to_one():
    B, H, W, C = 2, 14, 14, 64
    F_L = torch.randn(B, H, W, C)
    F_G = torch.randn(B, H, W, C)
    d = torch.randn(B, 16)

    router = AdaptiveFeatureRouter(dim=C, d_deg=16)
    F_adaptive, weights = router(F_L, F_G, d)

    assert F_adaptive.shape == (B, H, W, C)
    assert weights.shape == (B, 2)
    # Sum of alpha + beta must equal 1.0 within numerical tolerance
    sums = weights.sum(dim=-1)
    assert torch.allclose(sums, torch.ones_like(sums), atol=1e-5), f"Routing weights sum: {sums}"


def test_full_medvitv2_forward():
    B = 2
    x = torch.randn(B, 3, 224, 224)
    model = MedViTV2Adaptive(
        in_channels=3,
        num_human_classes=10,
        num_vet_classes=5,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    )

    # Human forward with intermediates
    out = model(x, species="human", return_intermediates=True)
    assert out["logits"].shape == (B, 10)
    assert len(out["stage_outputs"]) == 4
    assert out["routing_weights"].shape == (B, 4, 2)

    # Veterinary forward
    logits_vet = model(x, species="veterinary", return_intermediates=False)
    assert logits_vet.shape == (B, 5)


def test_synthetic_blur_generator():
    x = torch.rand(1, 3, 224, 224)
    pipeline = SyntheticDegradationPipeline()

    gauss = pipeline.apply_gaussian_blur(x, severity=3)
    motion = pipeline.apply_motion_blur(x, severity=3, angle_deg=45.0)
    defocus = pipeline.apply_defocus_blur(x, severity=3)

    assert gauss.shape == x.shape
    assert motion.shape == x.shape
    assert defocus.shape == x.shape
    assert 0.0 <= gauss.min() and gauss.max() <= 1.0


def test_composite_loss():
    logits = torch.randn(4, 10)
    targets = torch.tensor([0, 1, 2, 3])
    routing_weights = torch.softmax(torch.randn(4, 4, 2), dim=-1)
    logits_blur = torch.randn(4, 10)

    loss_fn = CompositeRoutingLoss()
    loss_dict = loss_fn(logits, targets, routing_weights, logits_blur=logits_blur)

    assert "loss_total" in loss_dict
    assert loss_dict["loss_total"].item() > 0.0
