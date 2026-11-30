"""
MedViTV2 with Input-Adaptive Local-Global Feature Routing
Hierarchical Vision Transformer integrating:
- Stem patch embedding
- Local Feature Perception (LFP via DiNA + LFFN)
- Global Feature Perception (GFP via KAN + E-MHSA/MHCA)
- Degradation-Aware Adaptive Router per hierarchical stage
- Species-Conditioned KAN classification head
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

from ml_core.backbone.dina import LocalFeaturePerception
from ml_core.backbone.kan import GlobalFeaturePerception
from ml_core.router.quality_encoder import DegradationQualityEncoder
from ml_core.router.adaptive_router import AdaptiveFeatureRouter
from ml_core.router.conditioned_head import SpeciesConditionedHead


class PatchEmbedStem(nn.Module):
    """
    Stem patch embedding: [B, 3, H, W] -> [B, H/4, W/4, C1]
    Utilizes overlapping 3x3 convs for robust medical feature initialization.
    """
    def __init__(self, in_channels=3, out_channels=64):
        super().__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels // 2, kernel_size=3, stride=2, padding=1)
        self.bn1 = nn.BatchNorm2d(out_channels // 2)
        self.gelu1 = nn.GELU()
        self.conv2 = nn.Conv2d(out_channels // 2, out_channels, kernel_size=3, stride=2, padding=1)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.gelu2 = nn.GELU()

    def forward(self, x):
        x = self.gelu1(self.bn1(self.conv1(x)))
        x = self.gelu2(self.bn2(self.conv2(x)))
        # Permute to [B, H, W, C]
        return x.permute(0, 2, 3, 1)


class PatchMergingDownsample(nn.Module):
    """
    Downsamples spatial dimensions by 2x and doubles channel dimension.
    [B, H, W, C] -> [B, H/2, W/2, 2*C]
    """
    def __init__(self, in_dim, out_dim):
        super().__init__()
        self.conv = nn.Conv2d(in_dim, out_dim, kernel_size=3, stride=2, padding=1)
        self.norm = nn.LayerNorm(out_dim)

    def forward(self, x):
        # x: [B, H, W, C]
        x = x.permute(0, 3, 1, 2)
        x = self.conv(x)
        x = x.permute(0, 2, 3, 1)
        x = self.norm(x)
        return x


class MedViTV2Stage(nn.Module):
    """
    Single Hierarchical Stage of MedViTV2.
    Contains Local Feature Perception, Global Feature Perception, and Adaptive Router.
    """
    def __init__(self, dim, num_heads=4, kernel_size=7, dilation=1, sr_ratio=2, d_deg=16, drop=0.0):
        super().__init__()
        self.dim = dim
        self.lfp = LocalFeaturePerception(dim, num_heads=num_heads, kernel_size=kernel_size, dilation=dilation, drop=drop)
        self.gfp = GlobalFeaturePerception(dim, num_heads=num_heads, sr_ratio=sr_ratio, drop=drop)
        self.router = AdaptiveFeatureRouter(dim=dim, d_deg=d_deg)

    def forward(self, x, d):
        """
        x: [B, H, W, C]
        d: [B, d_deg]
        returns:
            F_adaptive: [B, H, W, C]
            F_L: [B, H, W, C]
            F_G: [B, H, W, C]
            weights: [B, 2] [alpha, beta]
        """
        F_L = self.lfp(x)
        F_G = self.gfp(x)
        F_adaptive, weights = self.router(F_L, F_G, d)
        return F_adaptive, F_L, F_G, weights


class MedViTV2Adaptive(nn.Module):
    """
    Full MedViTV2 Architecture with Input-Adaptive Local-Global Feature Routing.
    """
    def __init__(
        self,
        in_channels=3,
        num_classes=None,
        num_human_classes=10,
        num_vet_classes=5,
        dims=(64, 128, 256, 512),
        heads=(2, 4, 8, 16),
        dilations=(1, 2, 4, 8),
        sr_ratios=(4, 2, 1, 1),
        d_deg=16,
        drop_rate=0.0,
        use_kan_head=True
    ):
        super().__init__()
        self.dims = dims
        self.num_stages = len(dims)
        self.d_deg = d_deg
        self.num_classes = num_classes

        # Quality Encoder
        self.quality_encoder = DegradationQualityEncoder(in_channels=in_channels, d_deg=d_deg)

        # Stem
        self.stem = PatchEmbedStem(in_channels=in_channels, out_channels=dims[0])

        # Hierarchical Stages
        self.stages = nn.ModuleList()
        self.downsamples = nn.ModuleList()

        for i in range(self.num_stages):
            stage = MedViTV2Stage(
                dim=dims[i],
                num_heads=heads[i],
                kernel_size=7,
                dilation=dilations[i],
                sr_ratio=sr_ratios[i],
                d_deg=d_deg,
                drop=drop_rate
            )
            self.stages.append(stage)

            if i < self.num_stages - 1:
                self.downsamples.append(PatchMergingDownsample(dims[i], dims[i + 1]))

        # Final LayerNorm
        self.norm = nn.LayerNorm(dims[-1])

        # Classification Head: Generic num_classes for research benchmarking, or SpeciesConditionedHead for demo app
        if num_classes is not None:
            from ml_core.router.classification_head import GenericClassificationHead
            self.head = GenericClassificationHead(
                in_features=dims[-1],
                num_classes=num_classes,
                use_kan=use_kan_head
            )
        else:
            self.head = SpeciesConditionedHead(
                in_features=dims[-1],
                num_human_classes=num_human_classes,
                num_vet_classes=num_vet_classes,
                use_kan=use_kan_head
            )

    def forward(self, x, species="human", return_intermediates=False):
        """
        x: Input image tensor [B, 3, H, W]
        species: 'human' | 'veterinary' (only used when num_classes is None)
        return_intermediates: if True, returns stage features, weights, and degradation metrics
        """
        # 1. Compute Degradation Embedding
        d, deg_metrics = self.quality_encoder(x)  # d: [B, d_deg]

        # 2. Stem Patch Embedding
        curr_feat = self.stem(x)  # [B, H/4, W/4, C0]

        stage_outputs = []
        routing_weights_history = []

        # 3. Hierarchical Stages with Adaptive Routing
        for i, stage in enumerate(self.stages):
            F_adaptive, F_L, F_G, weights = stage(curr_feat, d)
            
            stage_outputs.append({
                "stage": i + 1,
                "F_adaptive": F_adaptive,
                "F_L": F_L,
                "F_G": F_G,
                "alpha": weights[:, 0],
                "beta": weights[:, 1]
            })
            routing_weights_history.append(weights)

            if i < self.num_stages - 1:
                curr_feat = self.downsamples[i](F_adaptive)
            else:
                curr_feat = F_adaptive

        # 4. Global Average Pooling & Final Classification Head
        final_normed = self.norm(curr_feat)
        pooled = final_normed.mean(dim=(1, 2))  # [B, C_last]
        
        # Dispatch head
        if hasattr(self.head, "num_classes") and not isinstance(self.head, SpeciesConditionedHead):
            logits = self.head(pooled)
        else:
            logits = self.head(pooled, species=species)

        if return_intermediates:
            return {
                "logits": logits,
                "probabilities": F.softmax(logits, dim=-1),
                "degradation_embedding": d,
                "degradation_metrics": deg_metrics,
                "stage_outputs": stage_outputs,
                "routing_weights": torch.stack(routing_weights_history, dim=1),  # [B, L, 2]
                "final_features": curr_feat
            }

        return logits
