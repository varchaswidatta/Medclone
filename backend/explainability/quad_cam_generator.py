"""
Quad-CAM Composite Visualization Generator.
Renders standard 2x2 multi-branch explanation figures combining:
[0,0] Original Input | [0,1] Local DiNA CAM
[1,0] Global KAN CAM  | [1,1] Adaptive Fused CAM
"""

import io
from dataclasses import dataclass
from typing import Optional, Dict, Any, Tuple
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")  # Non-interactive headless backend
import matplotlib.pyplot as plt
import matplotlib.cm as cm

from backend.explainability.gradcam_service import GradCAMResult
from backend.explainability.exceptions import ArtifactGenerationException


@dataclass
class QuadCAMArtifacts:
    """Container holding individual and composite Quad-CAM explanation images."""
    img_input_pil: Image.Image
    img_local_pil: Image.Image
    img_global_pil: Image.Image
    img_fused_pil: Image.Image
    quad_composite_pil: Image.Image
    colormap: str


class QuadCAMGenerator:
    """
    Renders individual CAM overlays and composite 2x2 Quad-CAM explanation figures.
    """
    def __init__(self, default_colormap: str = "turbo", overlay_alpha: float = 0.5):
        self.default_colormap = default_colormap
        self.overlay_alpha = overlay_alpha

    def create_cam_overlay(
        self,
        img_rgb_np: np.ndarray,
        cam_np: np.ndarray,
        colormap: Optional[str] = None,
        alpha: Optional[float] = None
    ) -> Image.Image:
        """
        Overlays a 2D CAM heatmap [224, 224] in [0, 1] onto a [224, 224, 3] uint8 RGB image.
        """
        cmap_name = colormap or self.default_colormap
        blend_alpha = alpha if alpha is not None else self.overlay_alpha

        try:
            if hasattr(matplotlib, "colormaps") and cmap_name in matplotlib.colormaps:
                cmap = matplotlib.colormaps[cmap_name]
            else:
                cmap = cm.get_cmap(cmap_name)

            cam_clamped = np.clip(cam_np, 0.0, 1.0)
            heatmap_rgba = cmap(cam_clamped)  # [H, W, 4] float in [0, 1]
            heatmap_rgb = (heatmap_rgba[:, :, :3] * 255.0).astype(np.uint8)

            if img_rgb_np.dtype != np.uint8:
                base_img = np.clip(img_rgb_np * 255.0, 0, 255).astype(np.uint8)
            else:
                base_img = img_rgb_np

            # Alpha blend: overlay = alpha * heatmap + (1 - alpha) * base
            blended = (blend_alpha * heatmap_rgb.astype(np.float32) + (1.0 - blend_alpha) * base_img.astype(np.float32))
            blended_uint8 = np.clip(blended, 0, 255).astype(np.uint8)

            return Image.fromarray(blended_uint8)

        except Exception as e:
            raise ArtifactGenerationException(f"Failed to generate CAM overlay: {str(e)}") from e

    def generate_quad_cam(
        self,
        img_rgb_np: np.ndarray,
        gradcam_result: GradCAMResult,
        colormap: Optional[str] = None,
        overlay_alpha: Optional[float] = None
    ) -> QuadCAMArtifacts:
        """
        Generates individual branch overlays and composite 2x2 Quad-CAM figure.
        """
        cmap_name = colormap or self.default_colormap
        blend_alpha = overlay_alpha if overlay_alpha is not None else self.overlay_alpha

        # 1. Base input image
        img_input_pil = Image.fromarray(img_rgb_np.astype(np.uint8))


        # 2. Individual branch overlays
        img_local_pil = self.create_cam_overlay(
            img_rgb_np=img_rgb_np,
            cam_np=gradcam_result.cam_local,
            colormap=cmap_name,
            alpha=blend_alpha
        )

        img_global_pil = self.create_cam_overlay(
            img_rgb_np=img_rgb_np,
            cam_np=gradcam_result.cam_global,
            colormap=cmap_name,
            alpha=blend_alpha
        )

        img_fused_pil = self.create_cam_overlay(
            img_rgb_np=img_rgb_np,
            cam_np=gradcam_result.cam_fused,
            colormap=cmap_name,
            alpha=blend_alpha
        )

        # 3. Render 2x2 Quad-CAM Composite using Matplotlib
        try:
            fig, axes = plt.subplots(2, 2, figsize=(10, 10), dpi=150)
            plt.subplots_adjust(wspace=0.08, hspace=0.15)

            # Panel (0, 0): Original Input
            axes[0, 0].imshow(img_rgb_np)
            axes[0, 0].set_title("1. Original Input Image", fontsize=11, fontweight="bold", pad=8)
            axes[0, 0].axis("off")

            # Panel (0, 1): Local DiNA CAM
            axes[0, 1].imshow(img_local_pil)
            axes[0, 1].set_title(
                f"2. Local Pathway (DiNA)\nα = {gradcam_result.routing_alpha:.3f} (Local Contribution)",
                fontsize=11,
                fontweight="bold",
                pad=8
            )
            axes[0, 1].axis("off")

            # Panel (1, 0): Global KAN/E-MHSA CAM
            axes[1, 0].imshow(img_global_pil)
            axes[1, 0].set_title(
                f"3. Global Pathway (KAN / E-MHSA)\nβ = {gradcam_result.routing_beta:.3f} (Global Contribution)",
                fontsize=11,
                fontweight="bold",
                pad=8
            )
            axes[1, 0].axis("off")

            # Panel (1, 1): Adaptive Fused CAM
            axes[1, 1].imshow(img_fused_pil)
            axes[1, 1].set_title(
                f"4. Adaptive Fused CAM (F_adaptive)\nTarget: {gradcam_result.target_class_label} ({gradcam_result.confidence * 100:.1f}%)",
                fontsize=11,
                fontweight="bold",
                pad=8
            )
            axes[1, 1].axis("off")

            # Overall Figure Title
            fig.suptitle(
                f"Multi-Branch Explainability (Quad-CAM) — MedViTV2-Adaptive\n"
                f"Predicted: {gradcam_result.target_class_label} | Confidence: {gradcam_result.confidence * 100:.1f}%",
                fontsize=13,
                fontweight="bold",
                y=0.98
            )

            buf = io.BytesIO()
            plt.savefig(buf, format="PNG", bbox_inches="tight", dpi=150)
            plt.close(fig)
            buf.seek(0)

            quad_composite_pil = Image.open(buf).convert("RGB")

            return QuadCAMArtifacts(
                img_input_pil=img_input_pil,
                img_local_pil=img_local_pil,
                img_global_pil=img_global_pil,
                img_fused_pil=img_fused_pil,
                quad_composite_pil=quad_composite_pil,
                colormap=cmap_name
            )

        except Exception as e:
            plt.close("all")
            raise ArtifactGenerationException(f"Failed to render Quad-CAM composite figure: {str(e)}") from e


# Global singleton instance
quad_cam_generator = QuadCAMGenerator()
