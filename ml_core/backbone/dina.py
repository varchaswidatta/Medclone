"""
Dilated Neighborhood Attention (DiNA) and Locally Feed-Forward Network (LFFN)
Forms the Local Feature Perception (LFP) branch for MedViTV2:
F_L = LFFN(DiNA(LayerNorm(X)))
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class NeighborhoodAttention2D(nn.Module):
    """
    Neighborhood Attention 2D with configurable dilation rates.
    Captures localized spatial context while allowing multi-scale receptive fields
    via dilated neighborhood indexing.
    """
    def __init__(self, dim, num_heads=4, kernel_size=7, dilation=1, qkv_bias=True, qk_scale=None, attn_drop=0.0, proj_drop=0.0):
        super().__init__()
        assert dim % num_heads == 0, f"dim {dim} must be divisible by num_heads {num_heads}"
        self.dim = dim
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.scale = qk_scale or self.head_dim ** -0.5
        self.kernel_size = kernel_size
        self.dilation = dilation

        self.qkv = nn.Linear(dim, dim * 3, bias=qkv_bias)
        self.attn_drop = nn.Dropout(attn_drop)
        self.proj = nn.Linear(dim, dim)
        self.proj_drop = nn.Dropout(proj_drop)

        # Learnable relative positional bias table
        self.rpb_size = 2 * kernel_size - 1
        self.rpb = nn.Parameter(torch.zeros(num_heads, self.rpb_size, self.rpb_size))
        nn.init.trunc_normal_(self.rpb, std=0.02)

    def forward(self, x):
        """
        x: Tensor of shape [B, H, W, C]
        """
        B, H, W, C = x.shape
        qkv = self.qkv(x).reshape(B, H, W, 3, self.num_heads, self.head_dim).permute(3, 0, 4, 1, 2, 5)
        q, k, v = qkv[0], qkv[1], qkv[2]  # [B, num_heads, H, W, head_dim]

        pad_k = (self.kernel_size - 1) // 2 * self.dilation
        
        # Unfold keys and values for localized neighborhood attention
        # Rearrange to [B * num_heads, head_dim, H, W] for unfold
        k_2d = k.reshape(B * self.num_heads, H, W, self.head_dim).permute(0, 3, 1, 2)
        v_2d = v.reshape(B * self.num_heads, H, W, self.head_dim).permute(0, 3, 1, 2)

        k_unfolded = F.unfold(
            k_2d,
            kernel_size=self.kernel_size,
            dilation=self.dilation,
            padding=pad_k
        )  # [B * num_heads, head_dim * K * K, H * W]
        
        v_unfolded = F.unfold(
            v_2d,
            kernel_size=self.kernel_size,
            dilation=self.dilation,
            padding=pad_k
        )  # [B * num_heads, head_dim * K * K, H * W]

        K2 = self.kernel_size * self.kernel_size
        k_patches = k_unfolded.view(B, self.num_heads, self.head_dim, K2, H, W).permute(0, 1, 4, 5, 3, 2)  # [B, heads, H, W, K2, head_dim]
        v_patches = v_unfolded.view(B, self.num_heads, self.head_dim, K2, H, W).permute(0, 1, 4, 5, 3, 2)  # [B, heads, H, W, K2, head_dim]

        q_expanded = q.unsqueeze(4) * self.scale  # [B, heads, H, W, 1, head_dim]
        attn = (q_expanded * k_patches).sum(dim=-1)  # [B, heads, H, W, K2]

        # Add relative position bias
        rpb_flat = self.rpb.view(self.num_heads, -1)[:, :K2].view(1, self.num_heads, 1, 1, K2)
        attn = attn + rpb_flat
        attn = F.softmax(attn, dim=-1)
        attn = self.attn_drop(attn)

        # Weighted sum: [B, heads, H, W, K2, 1] * [B, heads, H, W, K2, head_dim]
        out = (attn.unsqueeze(-1) * v_patches).sum(dim=4)  # [B, heads, H, W, head_dim]
        out = out.permute(0, 2, 3, 1, 4).reshape(B, H, W, C)
        out = self.proj(out)
        out = self.proj_drop(out)
        return out


class DilatedNeighborhoodAttention(nn.Module):
    """
    DiNA block supporting single or soft-mixture of candidate dilations {1, 2, 4, 8}.
    """
    def __init__(self, dim, num_heads=4, kernel_size=7, dilations=(1, 2), dynamic_dilation=False):
        super().__init__()
        self.dim = dim
        self.dynamic_dilation = dynamic_dilation
        self.dilations = dilations

        if dynamic_dilation:
            self.branches = nn.ModuleList([
                NeighborhoodAttention2D(dim, num_heads=num_heads, kernel_size=kernel_size, dilation=d)
                for d in dilations
            ])
            self.dilation_router = nn.Linear(dim, len(dilations))
        else:
            # Default single representative dilation
            self.branches = nn.ModuleList([
                NeighborhoodAttention2D(dim, num_heads=num_heads, kernel_size=kernel_size, dilation=dilations[0])
            ])

    def forward(self, x):
        """
        x: [B, H, W, C]
        """
        if not self.dynamic_dilation:
            return self.branches[0](x)
        
        # Soft-mixture of dilations
        weights = F.softmax(self.dilation_router(x.mean(dim=(1, 2))), dim=-1)  # [B, num_dilations]
        out = 0
        for i, branch in enumerate(self.branches):
            branch_out = branch(x)
            w = weights[:, i].view(-1, 1, 1, 1)
            out = out + w * branch_out
        return out


class LocallyFeedForwardNetwork(nn.Module):
    """
    Locally Feed-Forward Network (LFFN)
    Incorporates Depthwise Convolutions to enrich local inductive bias.
    """
    def __init__(self, in_features, hidden_features=None, out_features=None, drop=0.0):
        super().__init__()
        out_features = out_features or in_features
        hidden_features = hidden_features or in_features * 4

        self.fc1 = nn.Linear(in_features, hidden_features)
        self.dwconv = nn.Conv2d(hidden_features, hidden_features, kernel_size=3, padding=1, groups=hidden_features, bias=True)
        self.act = nn.GELU()
        self.fc2 = nn.Linear(hidden_features, out_features)
        self.drop = nn.Dropout(drop)

    def forward(self, x):
        """
        x: [B, H, W, C]
        """
        x = self.fc1(x)
        # Permute for Conv2D: [B, C, H, W]
        x_spatial = x.permute(0, 3, 1, 2)
        x_conv = self.dwconv(x_spatial)
        x = x_conv.permute(0, 2, 3, 1)
        x = self.act(x)
        x = self.drop(x)
        x = self.fc2(x)
        x = self.drop(x)
        return x


class LocalFeaturePerception(nn.Module):
    """
    Complete Local Feature Perception (LFP) Module:
    F_L = LFFN(DiNA(LayerNorm(X))) + residual connections
    """
    def __init__(self, dim, num_heads=4, kernel_size=7, dilation=1, mlp_ratio=4.0, drop=0.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.dina = NeighborhoodAttention2D(dim, num_heads=num_heads, kernel_size=kernel_size, dilation=dilation, proj_drop=drop)
        self.norm2 = nn.LayerNorm(dim)
        self.lffn = LocallyFeedForwardNetwork(dim, hidden_features=int(dim * mlp_ratio), drop=drop)

    def forward(self, x):
        """
        x: [B, H, W, C]
        returns F_L: [B, H, W, C]
        """
        x = x + self.dina(self.norm1(x))
        x = x + self.lffn(self.norm2(x))
        return x
