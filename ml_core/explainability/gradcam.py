"""
Multi-Branch Grad-CAM Explainer for MedViTV2
Computes isolated Grad-CAM heatmaps for:
- Local Feature Perception (F_L)
- Global Feature Perception (F_G)
- Fused Adaptive Feature Map (F_adaptive)
"""

import io
import base64
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
import matplotlib.cm as cm


class MultiBranchGradCAM:
    """
    Computes and compares class activation maps across the local, global,
    and adaptive fused branches of MedViTV2.
    """
    def __init__(self, model, target_stage_idx=-1):
        self.model = model
        self.model.eval()
        self.target_stage_idx = target_stage_idx

    def compute_cam(self, x, target_class=None, species="human"):
        """
        x: Input image tensor [1, 3, H, W]
        target_class: int or None (if None, uses top predicted class)
        """
        x = x.clone().requires_grad_(True)
        out = self.model(x, species=species, return_intermediates=True)

        logits = out["logits"]
        probs = out["probabilities"][0]
        if target_class is None:
            target_class = torch.argmax(logits[0]).item()

        score = logits[0, target_class]

        stage_idx = self.target_stage_idx
        if stage_idx < 0:
            stage_idx = len(out["stage_outputs"]) + stage_idx

        stage_out = out["stage_outputs"][stage_idx]
        F_adaptive = stage_out["F_adaptive"]  # [1, H, W, C]
        F_L = stage_out["F_L"]                # [1, H, W, C]
        F_G = stage_out["F_G"]                # [1, H, W, C]

        # Backward gradients w.r.t target score
        self.model.zero_grad()
        if x.grad is not None:
            x.grad.zero_()

        # Compute CAM for a feature map [1, H, W, C]
        def get_cam_for_feature(feat_map):
            # feat_map is [1, H, W, C]
            # Convert to [1, C, H, W]
            feat_ch_first = feat_map.permute(0, 3, 1, 2)
            grads = torch.autograd.grad(
                score,
                feat_map,
                retain_graph=True,
                create_graph=False,
                allow_unused=True
            )[0]

            if grads is None:
                # Fallback: activation magnitude
                cam = torch.relu(feat_ch_first).mean(dim=1, keepdim=True)
            else:
                grads_ch_first = grads.permute(0, 3, 1, 2)
                weights = grads_ch_first.mean(dim=(2, 3), keepdim=True)  # [1, C, 1, 1]
                cam = torch.relu((weights * feat_ch_first).sum(dim=1, keepdim=True))

            # Upsample to input size [H_in, W_in]
            H_in, W_in = x.shape[2], x.shape[3]
            cam = F.interpolate(cam, size=(H_in, W_in), mode="bilinear", align_corners=False)
            cam = cam.squeeze().detach().cpu().numpy()
            # Min-Max normalize
            cam_min, cam_max = cam.min(), cam.max()
            if cam_max > cam_min:
                cam = (cam - cam_min) / (cam_max - cam_min)
            else:
                cam = np.zeros_like(cam)
            return cam

        cam_fused = get_cam_for_feature(F_adaptive)
        cam_local = get_cam_for_feature(F_L)
        cam_global = get_cam_for_feature(F_G)

        # Collect routing weights across all stages
        routing_info = []
        for s in out["stage_outputs"]:
            routing_info.append({
                "stage": s["stage"],
                "alpha": round(s["alpha"].item(), 4),
                "beta": round(s["beta"].item(), 4)
            })

        return {
            "target_class": target_class,
            "confidence": float(probs[target_class].item()),
            "cam_fused": cam_fused,
            "cam_local": cam_local,
            "cam_global": cam_global,
            "routing_info": routing_info,
            "degradation_metrics": out["degradation_metrics"]
        }

    @staticmethod
    def overlay_heatmap(img_rgb_np, cam_np, colormap="jet", alpha=0.5):
        """
        Overlays 2D CAM heatmap [H, W] (0..1) on RGB uint8 numpy image [H, W, 3].
        Returns PIL Image.
        """
        import matplotlib
        if hasattr(matplotlib, "colormaps") and colormap in matplotlib.colormaps:
            cmap = matplotlib.colormaps[colormap]
        else:
            cmap = cm.get_cmap(colormap)
        heatmap = cmap(cam_np)[:, :, :3]  # [H, W, 3] in [0, 1]
        heatmap_uint8 = np.uint8(255 * heatmap)

        if img_rgb_np.dtype != np.uint8:
            img_rgb_np = np.uint8(np.clip(img_rgb_np * 255, 0, 255))

        overlay = np.uint8(alpha * heatmap_uint8 + (1 - alpha) * img_rgb_np)
        return Image.fromarray(overlay)

    @staticmethod
    def pil_to_base64(pil_img, format="PNG"):
        """Converts PIL image to base64 string"""
        buffered = io.BytesIO()
        pil_img.save(buffered, format=format)
        return "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode("utf-8")
