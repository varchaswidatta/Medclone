"""
MedViTV2 Baseline Architecture (Model A)
Original MedViTV2 model with Static 50/50 Feature Fusion:
F = F_L + F_G
Does NOT contain QualityEncoder, AdaptiveFeatureRouter, or degradation conditioning.
Used as the direct, fair scientific baseline for comparison against the proposed adaptive architecture.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

from ml_core.backbone.dina import LocalFeaturePerception
from ml_core.backbone.kan import GlobalFeaturePerception
from ml_core.backbone.medvitv2 import PatchEmbedStem, PatchMergingDownsample
from ml_core.router.classification_head import GenericClassificationHead


class MedViTV2BaselineStage(nn.Module):
    """
    Single Hierarchical Stage of Original MedViTV2.
    Computes Local Feature Perception (F_L) and Global Feature Perception (F_G),
    and combines them with static addition (F = F_L + F_G).
    """
    def __init__(self, dim, num_heads=4, kernel_size=7, dilation=1, sr_ratio=2, drop=0.0):
        super().__init__()
        self.dim = dim
        self.lfp = LocalFeaturePerception(dim, num_heads=num_heads, kernel_size=kernel_size, dilation=dilation, drop=drop)
        self.gfp = GlobalFeaturePerception(dim, num_heads=num_heads, sr_ratio=sr_ratio, drop=drop)

    def forward(self, x):
        """
        x: [B, H, W, C]
        returns:
            F_fused: [B, H, W, C] (Static fusion F_L + F_G)
            F_L: [B, H, W, C]
            F_G: [B, H, W, C]
        """
        F_L = self.lfp(x)
        F_G = self.gfp(x)
        F_fused = F_L + F_G
        return F_fused, F_L, F_G


class MedViTV2Baseline(nn.Module):
    """
    Full Original MedViTV2 Baseline Architecture (Model A).
    Hierarchical Vision Transformer with static local-global fusion.
    """
    def __init__(
        self,
        in_channels=3,
        num_classes=2,
        dims=(64, 128, 256, 512),
        heads=(2, 4, 8, 16),
        dilations=(1, 2, 4, 8),
        sr_ratios=(4, 2, 1, 1),
        drop_rate=0.0,
        use_kan_head=True
    ):
        super().__init__()
        self.dims = dims
        self.num_stages = len(dims)
        self.num_classes = num_classes

        # Stem Patch Embedding: [B, 3, H, W] -> [B, H/4, W/4, C0]
        self.stem = PatchEmbedStem(in_channels=in_channels, out_channels=dims[0])

        # Hierarchical Stages
        self.stages = nn.ModuleList()
        self.downsamples = nn.ModuleList()

        for i in range(self.num_stages):
            stage = MedViTV2BaselineStage(
                dim=dims[i],
                num_heads=heads[i],
                kernel_size=7,
                dilation=dilations[i],
                sr_ratio=sr_ratios[i],
                drop=drop_rate
            )
            self.stages.append(stage)

            if i < self.num_stages - 1:
                self.downsamples.append(PatchMergingDownsample(dims[i], dims[i + 1]))

        # Final LayerNorm
        self.norm = nn.LayerNorm(dims[-1])

        # Generic Classification Head
        self.head = GenericClassificationHead(
            in_features=dims[-1],
            num_classes=num_classes,
            use_kan=use_kan_head
        )

    def forward(self, x, return_intermediates=False):
        """
        x: Input image tensor [B, 3, H, W]
        return_intermediates: if True, returns stage features
        """
        curr_feat = self.stem(x)  # [B, H/4, W/4, C0]

        stage_outputs = []

        for i, stage in enumerate(self.stages):
            F_fused, F_L, F_G = stage(curr_feat)
            
            stage_outputs.append({
                "stage": i + 1,
                "F_fused": F_fused,
                "F_L": F_L,
                "F_G": F_G
            })

            if i < self.num_stages - 1:
                curr_feat = self.downsamples[i](F_fused)
            else:
                curr_feat = F_fused

        # Global Average Pooling
        final_normed = self.norm(curr_feat)
        pooled = final_normed.mean(dim=(1, 2))  # [B, C_last]
        logits = self.head(pooled)

        if return_intermediates:
            return {
                "logits": logits,
                "probabilities": F.softmax(logits, dim=-1),
                "stage_outputs": stage_outputs,
                "final_features": curr_feat
            }

        return logits
