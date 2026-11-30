"""
Synthetic Medical Degradation & Blur Generator
Implements realistic medical image corruptions:
- Gaussian Blur (mild, moderate, severe)
- Motion Blur (directional PSF mimicking patient movement)
- Defocus Blur (optical/focal distance disc PSF)
- Low-dose Poisson-Gaussian sensor noise
"""

import math
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter


def create_motion_blur_kernel(kernel_size=9, angle_deg=45.0):
    """
    Creates a normalized directional motion blur kernel (PSF).
    """
    kernel = np.zeros((kernel_size, kernel_size), dtype=np.float32)
    center = (kernel_size - 1) / 2
    rad = math.radians(angle_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)

    for i in range(kernel_size):
        offset = i - center
        y = int(round(center + offset * sin_a))
        x = int(round(center + offset * cos_a))
        if 0 <= y < kernel_size and 0 <= x < kernel_size:
            kernel[y, x] = 1.0

    s = kernel.sum()
    if s > 0:
        kernel /= s
    else:
        kernel[int(center), int(center)] = 1.0
    return torch.tensor(kernel, dtype=torch.float32).unsqueeze(0).unsqueeze(0)


def create_defocus_blur_kernel(radius=3):
    """
    Creates a normalized disk-shaped defocus blur kernel (PSF).
    """
    size = 2 * radius + 1
    y, x = np.ogrid[-radius:radius + 1, -radius:radius + 1]
    mask = (x * x + y * y) <= radius * radius
    kernel = np.zeros((size, size), dtype=np.float32)
    kernel[mask] = 1.0
    kernel /= kernel.sum()
    return torch.tensor(kernel, dtype=torch.float32).unsqueeze(0).unsqueeze(0)


class SyntheticDegradationPipeline:
    """
    Applies configurable synthetic degradations to images or batches.
    Severity levels 1 (mild), 2, 3 (moderate), 4, 5 (severe).
    """
    def __init__(self):
        self.gaussian_sigmas = {1: 0.8, 2: 1.5, 3: 2.5, 4: 4.0, 5: 6.0}
        self.motion_sizes = {1: 5, 2: 9, 3: 13, 4: 17, 5: 23}
        self.defocus_radii = {1: 1, 2: 2, 3: 4, 4: 6, 5: 8}

    def apply_gaussian_blur(self, tensor, severity=2):
        """
        tensor: [B, C, H, W] in range [0, 1]
        """
        if severity <= 0:
            return tensor
        sigma = self.gaussian_sigmas.get(severity, 2.0)
        kernel_size = int(2 * math.ceil(2 * sigma) + 1)
        radius = (kernel_size - 1) // 2

        x = torch.arange(-radius, radius + 1, dtype=torch.float32, device=tensor.device)
        gauss = torch.exp(-x.pow(2) / (2 * sigma ** 2))
        gauss = gauss / gauss.sum()

        kernel_2d = (gauss.unsqueeze(1) @ gauss.unsqueeze(0)).unsqueeze(0).unsqueeze(0)  # [1, 1, K, K]
        C = tensor.shape[1]
        kernel_weight = kernel_2d.repeat(C, 1, 1, 1)

        blurred = F.conv2d(tensor, kernel_weight, padding=radius, groups=C)
        return torch.clamp(blurred, 0.0, 1.0)

    def apply_motion_blur(self, tensor, severity=2, angle_deg=45.0):
        """
        tensor: [B, C, H, W]
        """
        if severity <= 0:
            return tensor
        k_size = self.motion_sizes.get(severity, 9)
        kernel = create_motion_blur_kernel(k_size, angle_deg).to(tensor.device)
        radius = (k_size - 1) // 2

        C = tensor.shape[1]
        kernel_weight = kernel.repeat(C, 1, 1, 1)
        blurred = F.conv2d(tensor, kernel_weight, padding=radius, groups=C)
        return torch.clamp(blurred, 0.0, 1.0)

    def apply_defocus_blur(self, tensor, severity=2):
        """
        tensor: [B, C, H, W]
        """
        if severity <= 0:
            return tensor
        radius = self.defocus_radii.get(severity, 3)
        kernel = create_defocus_blur_kernel(radius).to(tensor.device)
        k_size = 2 * radius + 1

        C = tensor.shape[1]
        kernel_weight = kernel.repeat(C, 1, 1, 1)
        blurred = F.conv2d(tensor, kernel_weight, padding=radius, groups=C)
        return torch.clamp(blurred, 0.0, 1.0)

    def apply_degradation(self, tensor, degradation_type="gaussian", severity=2):
        """
        Unified dispatch:
        degradation_type: 'clean' | 'gaussian' | 'motion' | 'defocus'
        severity: 0..5
        """
        if severity == 0 or degradation_type.lower() == "clean":
            return tensor

        dtype = degradation_type.lower()
        if dtype == "gaussian":
            return self.apply_gaussian_blur(tensor, severity)
        elif dtype == "motion":
            return self.apply_motion_blur(tensor, severity)
        elif dtype == "defocus":
            return self.apply_defocus_blur(tensor, severity)
        else:
            return self.apply_gaussian_blur(tensor, severity)
