"""
Kolmogorov-Arnold Network (KAN) and Global Attention Modules (E-MHSA / MHCA)
Forms the Global Feature Perception (GFP) branch for MedViTV2:
F_G = KAN(MHCA(E-MHSA(LayerNorm(X))))
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class KANLinear(nn.Module):
    """
    Kolmogorov-Arnold Network (KAN) Linear layer.
    Replaces static scalar weight matrix + static activation with learnable basis spline functions
    combined with a base linear transformation:
    phi(x) = w_b * SiLU(x) + sum_i (c_i * B_i(x))
    """
    def __init__(
        self,
        in_features,
        out_features,
        grid_size=5,
        spline_order=3,
        scale_noise=0.1,
        scale_base=1.0,
        scale_spline=1.0,
        enable_standalone_scale_spline=True,
        base_activation=nn.SiLU,
        grid_eps=0.02,
        grid_range=(-1, 1),
    ):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.grid_size = grid_size
        self.spline_order = spline_order

        h = (grid_range[1] - grid_range[0]) / grid_size
        grid = (
            (
                torch.arange(-spline_order, grid_size + spline_order + 1) * h
                + grid_range[0]
            )
            .expand(in_features, -1)
            .contiguous()
        )
        self.register_buffer("grid", grid)

        self.base_weight = nn.Parameter(torch.Tensor(out_features, in_features))
        self.spline_weight = nn.Parameter(
            torch.Tensor(out_features, in_features, grid_size + spline_order)
        )
        if enable_standalone_scale_spline:
            self.spline_scaler = nn.Parameter(
                torch.Tensor(out_features, in_features)
            )

        self.scale_noise = scale_noise
        self.scale_base = scale_base
        self.scale_spline = scale_spline
        self.enable_standalone_scale_spline = enable_standalone_scale_spline
        self.base_activation = base_activation()
        self.grid_eps = grid_eps

        self.reset_parameters()

    def reset_parameters(self):
        nn.init.kaiming_uniform_(self.base_weight, a=math.sqrt(5) * self.scale_base)
        with torch.no_grad():
            noise = (
                (
                    torch.rand(self.grid_size + self.spline_order, self.in_features, self.out_features)
                    - 1 / 2
                )
                * self.scale_noise
                / self.grid_size
            )
            self.spline_weight.data.copy_(
                (self.scale_spline if not self.enable_standalone_scale_spline else 1.0)
                * noise.permute(2, 1, 0)
            )
            if self.enable_standalone_scale_spline:
                nn.init.kaiming_uniform_(self.spline_scaler, a=math.sqrt(5) * self.scale_spline)

    def b_splines(self, x: torch.Tensor):
        """
        Compute B-spline bases for given input x.
        x: [B, ..., in_features]
        """
        assert x.dim() >= 2 and x.size(-1) == self.in_features
        grid: torch.Tensor = self.grid
        x = x.unsqueeze(-1)
        bases = ((x >= grid[:, :-1]) & (x < grid[:, 1:])).to(x.dtype)
        for k in range(1, self.spline_order + 1):
            bases = (
                (x - grid[:, : -(k + 1)])
                / (grid[:, k:-1] - grid[:, : -(k + 1)])
                * bases[:, :, :-1]
            ) + (
                (grid[:, k + 1 :] - x)
                / (grid[:, k + 1 :] - grid[:, 1:(-k)])
                * bases[:, :, 1:]
            )
        assert bases.size(-1) == self.grid_size + self.spline_order
        return bases.contiguous()

    def forward(self, x: torch.Tensor):
        original_shape = x.shape
        x_flat = x.reshape(-1, self.in_features)
        
        # Base linear activation
        base_output = F.linear(self.base_activation(x_flat), self.base_weight)
        
        # Spline transformation
        # spline_basis is [N, in_features, num_bases] where num_bases = grid_size + spline_order
        spline_basis = self.b_splines(x_flat)
        
        # Compute spline weight with standalone scaling if enabled
        if self.enable_standalone_scale_spline:
            w = self.spline_weight * self.spline_scaler.unsqueeze(-1)
        else:
            w = self.spline_weight

        # Contract over in_features (i) and num_bases (n)
        # w: [out_features, in_features, num_bases]
        # spline_basis: [N, in_features, num_bases]
        # output: [N, out_features]
        spline_output = torch.einsum("oin,bin->bo", w, spline_basis)

        output = base_output + spline_output
        return output.reshape(*original_shape[:-1], self.out_features)


class EfficientMultiHeadSelfAttention(nn.Module):
    """
    Efficient Multi-Head Self-Attention (E-MHSA) with spatial reduction
    to capture global interactions efficiently.
    """
    def __init__(self, dim, num_heads=4, sr_ratio=2, qkv_bias=True, attn_drop=0.0, proj_drop=0.0):
        super().__init__()
        assert dim % num_heads == 0
        self.dim = dim
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.scale = self.head_dim ** -0.5
        self.sr_ratio = sr_ratio

        self.q = nn.Linear(dim, dim, bias=qkv_bias)
        self.kv = nn.Linear(dim, dim * 2, bias=qkv_bias)
        self.attn_drop = nn.Dropout(attn_drop)
        self.proj = nn.Linear(dim, dim)
        self.proj_drop = nn.Dropout(proj_drop)

        if sr_ratio > 1:
            self.sr = nn.Conv2d(dim, dim, kernel_size=sr_ratio, stride=sr_ratio)
            self.norm = nn.LayerNorm(dim)
        else:
            self.sr = None
            self.norm = None

    def forward(self, x):
        """
        x: [B, H, W, C]
        """
        B, H, W, C = x.shape
        N = H * W
        q = self.q(x).reshape(B, N, self.num_heads, self.head_dim).permute(0, 2, 1, 3)

        if self.sr is not None and H >= self.sr_ratio and W >= self.sr_ratio:
            x_perm = x.permute(0, 3, 1, 2)
            x_sr = self.sr(x_perm).permute(0, 2, 3, 1)
            x_sr = self.norm(x_sr)
            N_sr = x_sr.shape[1] * x_sr.shape[2]
            kv = self.kv(x_sr).reshape(B, N_sr, 2, self.num_heads, self.head_dim).permute(2, 0, 3, 1, 4)
        else:
            kv = self.kv(x).reshape(B, N, 2, self.num_heads, self.head_dim).permute(2, 0, 3, 1, 4)

        k, v = kv[0], kv[1]  # [B, heads, N_k, head_dim]

        if hasattr(F, "scaled_dot_product_attention"):
            drop_p = self.attn_drop.p if self.training else 0.0
            out = F.scaled_dot_product_attention(q, k, v, dropout_p=drop_p)
        else:
            attn = (q @ k.transpose(-2, -1)) * self.scale
            attn = F.softmax(attn, dim=-1)
            attn = self.attn_drop(attn)
            out = attn @ v

        out = out.transpose(1, 2).reshape(B, H, W, C)
        out = self.proj(out)
        out = self.proj_drop(out)
        return out


class MultiHeadCrossAttention(nn.Module):
    """
    Multi-Head Cross-Attention (MHCA) across channel/spatial dimensions.
    """
    def __init__(self, dim, num_heads=4, qkv_bias=True, drop=0.0):
        super().__init__()
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.scale = self.head_dim ** -0.5

        self.q = nn.Linear(dim, dim, bias=qkv_bias)
        self.k = nn.Linear(dim, dim, bias=qkv_bias)
        self.v = nn.Linear(dim, dim, bias=qkv_bias)
        self.proj = nn.Linear(dim, dim)
        self.drop = nn.Dropout(drop)

    def forward(self, x, context=None):
        """
        x: [B, H, W, C]
        context: [B, H, W, C] (defaults to x)
        """
        B, H, W, C = x.shape
        N = H * W
        context = context if context is not None else x
        N_c = context.shape[1] * context.shape[2]

        q = self.q(x).reshape(B, N, self.num_heads, self.head_dim).permute(0, 2, 1, 3)
        k = self.k(context).reshape(B, N_c, self.num_heads, self.head_dim).permute(0, 2, 1, 3)
        v = self.v(context).reshape(B, N_c, self.num_heads, self.head_dim).permute(0, 2, 1, 3)

        if hasattr(F, "scaled_dot_product_attention"):
            drop_p = self.drop.p if self.training else 0.0
            out = F.scaled_dot_product_attention(q, k, v, dropout_p=drop_p)
        else:
            attn = (q @ k.transpose(-2, -1)) * self.scale
            attn = F.softmax(attn, dim=-1)
            attn = self.drop(attn)
            out = attn @ v

        out = out.transpose(1, 2).reshape(B, H, W, C)
        out = self.proj(out)
        return out


class KANFeedForward(nn.Module):
    """
    KAN-based Feed-Forward Network
    Utilizes KANLinear layers instead of conventional MLPs.
    """
    def __init__(self, in_features, hidden_features=None, out_features=None, drop=0.0):
        super().__init__()
        out_features = out_features or in_features
        hidden_features = hidden_features or in_features * 4

        self.kan1 = KANLinear(in_features, hidden_features, grid_size=3, spline_order=2)
        self.kan2 = KANLinear(hidden_features, out_features, grid_size=3, spline_order=2)
        self.drop = nn.Dropout(drop)

    def forward(self, x):
        x = self.kan1(x)
        x = self.drop(x)
        x = self.kan2(x)
        x = self.drop(x)
        return x


class GlobalFeaturePerception(nn.Module):
    """
    Complete Global Feature Perception (GFP) Module:
    F_G = KAN(MHCA(E-MHSA(LayerNorm(X)))) + residual connections
    """
    def __init__(self, dim, num_heads=4, sr_ratio=2, mlp_ratio=4.0, drop=0.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.emhsa = EfficientMultiHeadSelfAttention(dim, num_heads=num_heads, sr_ratio=sr_ratio, proj_drop=drop)
        self.norm2 = nn.LayerNorm(dim)
        self.mhca = MultiHeadCrossAttention(dim, num_heads=num_heads, drop=drop)
        self.norm3 = nn.LayerNorm(dim)
        self.kan_ffn = KANFeedForward(dim, hidden_features=int(dim * mlp_ratio), drop=drop)

    def forward(self, x):
        """
        x: [B, H, W, C]
        returns F_G: [B, H, W, C]
        """
        x = x + self.emhsa(self.norm1(x))
        x = x + self.mhca(self.norm2(x))
        x = x + self.kan_ffn(self.norm3(x))
        return x
