"""
Input-Adaptive Degradation-Aware Local-Global Feature Router
Per-stage dynamic gating mechanism balancing Local Feature Perception (F_L)
and Global Feature Perception (F_G) based on content and image degradation.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class AdaptiveFeatureRouter(nn.Module):
    """
    Adaptive Feature Router for Stage l.
    Takes local feature F_L, global feature F_G, and degradation embedding d,
    computes dynamic gating weights [alpha, beta], and performs adaptive feature fusion.
    """
    def __init__(self, dim, d_deg=16, hidden_dim=64, temperature=1.0):
        super().__init__()
        self.dim = dim
        self.d_deg = d_deg
        self.temperature = temperature

        # Conditioning input dimension: s_L (dim) + s_G (dim) + d (d_deg) = 2*dim + d_deg
        in_features = 2 * dim + d_deg

        self.router_mlp = nn.Sequential(
            nn.Linear(in_features, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, 32),
            nn.GELU(),
            nn.Linear(32, 2)  # [z_L, z_G] logits
        )

        # Initialize to balanced routing (near 0 logits -> alpha approx beta approx 0.5)
        nn.init.zeros_(self.router_mlp[-1].weight)
        nn.init.zeros_(self.router_mlp[-1].bias)

    def forward(self, F_L, F_G, d):
        """
        F_L: Local feature tensor [B, H, W, C]
        F_G: Global feature tensor [B, H, W, C]
        d: Degradation embedding [B, d_deg]

        returns:
            F_adaptive: [B, H, W, C]
            weights: [B, 2] tensor containing [alpha, beta]
        """
        B, H, W, C = F_L.shape

        # Global Average Pooling for channel descriptors
        s_L = F_L.mean(dim=(1, 2))  # [B, C]
        s_G = F_G.mean(dim=(1, 2))  # [B, C]

        # Concatenate conditioning vector z
        z = torch.cat([s_L, s_G, d], dim=1)  # [B, 2*C + d_deg]

        # Compute routing logits and softmax
        logits = self.router_mlp(z) / self.temperature  # [B, 2]
        weights = F.softmax(logits, dim=-1)             # [B, 2] -> [alpha, beta]

        alpha = weights[:, 0].view(B, 1, 1, 1)  # Local weight
        beta = weights[:, 1].view(B, 1, 1, 1)   # Global weight

        # Adaptive feature fusion
        F_adaptive = alpha * F_L + beta * F_G

        return F_adaptive, weights


class HierarchicalRouterEngine(nn.Module):
    """
    Manages per-stage Adaptive Routers across all hierarchical stages l=1..L.
    Collects routing trajectories across depths.
    """
    def __init__(self, stage_dims=(64, 128, 256, 512), d_deg=16):
        super().__init__()
        self.stage_routers = nn.ModuleList([
            AdaptiveFeatureRouter(dim=dim, d_deg=d_deg)
            for dim in stage_dims
        ])

    def route_stage(self, stage_idx, F_L, F_G, d):
        return self.stage_routers[stage_idx](F_L, F_G, d)
