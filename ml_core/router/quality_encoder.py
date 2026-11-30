"""
Degradation-Aware Quality Encoder
Extracts a multi-modal degradation embedding d in R^{d_deg} directly from the input image:
- Differentiable Laplacian-variance sharpness score
- 2D FFT High-Frequency Energy Ratio (HFER)
- Lightweight CNN Quality Feature Descriptor
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class DegradationQualityEncoder(nn.Module):
    """
    Computes an explicit degradation descriptor d in R^{d_deg} from the input image.
    This signal informs the Adaptive Router of blur, noise, and high-frequency loss.
    """
    def __init__(self, in_channels=3, d_deg=16):
        super().__init__()
        self.d_deg = d_deg

        # Fixed Laplacian filter for sharpness/edge energy estimation
        laplacian_kernel = torch.tensor([
            [0.0,  1.0, 0.0],
            [1.0, -4.0, 1.0],
            [0.0,  1.0, 0.0]
        ], dtype=torch.float32).unsqueeze(0).unsqueeze(0)
        self.register_buffer("laplacian_kernel", laplacian_kernel)

        # Lightweight CNN Quality Encoder: 3 conv layers -> GAP
        self.quality_conv = nn.Sequential(
            nn.Conv2d(in_channels, 16, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(16),
            nn.GELU(),
            nn.Conv2d(16, 32, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.GELU(),
            nn.Conv2d(32, 32, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.GELU(),
            nn.AdaptiveAvgPool2d((1, 1))
        )

        # Fusion projection: [Laplacian variance (1) + FFT HFER (1) + Conv Features (32)] -> d_deg
        self.proj = nn.Sequential(
            nn.Linear(1 + 1 + 32, 64),
            nn.GELU(),
            nn.Linear(64, d_deg),
            nn.LayerNorm(d_deg)
        )

    def compute_laplacian_variance(self, x_gray):
        """
        Differentiable Laplacian variance estimation.
        x_gray: [B, 1, H, W]
        """
        lap = F.conv2d(x_gray, self.laplacian_kernel, padding=1)
        # Compute spatial variance per image
        var = lap.var(dim=(2, 3), keepdim=True).squeeze(-1).squeeze(-1)  # [B, 1]
        # Log-scale normalization for numerical stability
        var_norm = torch.log1p(torch.clamp(var, min=1e-6))
        return var_norm

    def compute_fft_hfer(self, x_gray, cutoff_ratio=0.25):
        """
        High-Frequency Energy Ratio (HFER) via 2D Fast Fourier Transform.
        Blur significantly attenuates high spatial frequency coefficients.
        x_gray: [B, 1, H, W]
        """
        B, C, H, W = x_gray.shape
        # Real 2D FFT
        fft2 = torch.fft.fft2(x_gray)
        fft_shift = torch.fft.fftshift(fft2)
        power_spectrum = torch.abs(fft_shift) ** 2  # [B, 1, H, W]

        # Radial distance mask from center
        cy, cx = H // 2, W // 2
        y, x = torch.meshgrid(
            torch.arange(H, device=x_gray.device) - cy,
            torch.arange(W, device=x_gray.device) - cx,
            indexing="ij"
        )
        r = torch.sqrt(y.float() ** 2 + x.float() ** 2)
        max_r = math.sqrt(cy ** 2 + cx ** 2)
        r_normalized = r / max_r

        high_freq_mask = (r_normalized > cutoff_ratio).float().unsqueeze(0).unsqueeze(0)  # [1, 1, H, W]

        total_energy = power_spectrum.sum(dim=(2, 3), keepdim=True) + 1e-8
        hf_energy = (power_spectrum * high_freq_mask).sum(dim=(2, 3), keepdim=True)

        hfer = (hf_energy / total_energy).squeeze(-1).squeeze(-1)  # [B, 1]
        return hfer

    def forward(self, x):
        """
        x: Raw input image tensor [B, 3, H, W]
        returns:
            d: [B, d_deg] degradation embedding
            metrics_dict: dict of diagnostic scores (laplacian_var, hfer)
        """
        # Convert RGB to grayscale for signal metrics
        if x.shape[1] == 3:
            x_gray = 0.2989 * x[:, 0:1] + 0.5870 * x[:, 1:2] + 0.1140 * x[:, 2:3]
        else:
            x_gray = x[:, 0:1]

        lap_var = self.compute_laplacian_variance(x_gray)  # [B, 1]
        hfer = self.compute_fft_hfer(x_gray)               # [B, 1]

        conv_feat = self.quality_conv(x).flatten(1)         # [B, 32]

        raw_features = torch.cat([lap_var, hfer, conv_feat], dim=1)  # [B, 34]
        d = self.proj(raw_features)                                  # [B, d_deg]

        metrics = {
            "laplacian_variance": lap_var.detach().cpu().squeeze().tolist(),
            "hfer": hfer.detach().cpu().squeeze().tolist()
        }
        return d, metrics
