"""
Router Diagnostic and Optimization Inspector
Audits:
1. Router architecture, dimensions, initialization, and gradient flow.
2. Gradient norms across router MLP layers and QualityEncoder.
3. Loss component magnitudes (L_cls vs L_entropy vs L_consistency).
4. QualityEncoder response (Laplacian variance, FFT HFER, embedding L2 distance) under degradation.
5. High-resolution routing distribution percentiles and spread statistics.
"""

import math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.losses.composite_loss import CompositeRoutingLoss
from ml_core.degradation.synthetic_blur import SyntheticDegradationPipeline


class RouterDiagnosticAuditor:
    """
    Diagnostic suite for inspecting router behavior, loss dynamics, and quality encoding.
    """
    def __init__(self, model: MedViTV2Adaptive, device: str = "cpu"):
        self.model = model.to(device)
        self.device = device
        self.degradation_pipe = SyntheticDegradationPipeline()

    def audit_architecture_and_init(self):
        """
        Inspects router parameter shapes, weight initializations, and theoretical bias.
        """
        report = {}
        for stage_idx, stage in enumerate(self.model.stages):
            router = stage.router
            final_layer = router.router_mlp[-1]
            final_weight_norm = float(final_layer.weight.norm().item())
            final_bias_norm = float(final_layer.bias.norm().item()) if final_layer.bias is not None else 0.0
            
            # Count total router params
            total_params = sum(p.numel() for p in router.parameters())
            report[f"stage_{stage_idx+1}"] = {
                "dim": router.dim,
                "d_deg": router.d_deg,
                "input_features": 2 * router.dim + router.d_deg,
                "total_params": total_params,
                "final_layer_weight_norm": final_weight_norm,
                "final_layer_bias_norm": final_bias_norm,
                "is_zero_initialized": (final_weight_norm < 1e-6 and final_bias_norm < 1e-6),
                "temperature": router.temperature
            }
        return report

    def audit_gradient_flow(self, sample_batch_clean, sample_batch_degraded, targets):
        """
        Measures gradient norms reaching router layers and quality encoder during a forward-backward pass.
        """
        self.model.train()
        self.model.zero_grad()
        
        sample_batch_clean = sample_batch_clean.to(self.device)
        sample_batch_degraded = sample_batch_degraded.to(self.device)
        targets = targets.to(self.device)

        # Forward pass with twin batching
        out_clean = self.model(sample_batch_clean, return_intermediates=True)
        out_degraded = self.model(sample_batch_degraded, return_intermediates=True)

        logits_clean = out_clean["logits"]
        weights_clean = out_clean["routing_weights"]
        logits_degraded = out_degraded["logits"]

        loss_fn = CompositeRoutingLoss(lambda_entropy=0.01, lambda_consistency=0.1, label_smoothing=0.1)
        loss_dict = loss_fn(
            logits=logits_clean,
            targets=targets,
            routing_weights=weights_clean,
            logits_blur=logits_degraded
        )

        loss_total = loss_dict["loss_total"]
        loss_total.backward()

        # Extract gradient norms
        grad_report = {}
        for stage_idx, stage in enumerate(self.model.stages):
            router = stage.router
            param_grads = []
            for name, param in router.named_parameters():
                if param.grad is not None:
                    param_grads.append(float(param.grad.norm().item()))
                else:
                    param_grads.append(0.0)
            
            grad_report[f"stage_{stage_idx+1}"] = {
                "mean_param_grad_norm": float(np.mean(param_grads)) if param_grads else 0.0,
                "max_param_grad_norm": float(np.max(param_grads)) if param_grads else 0.0,
                "has_healthy_gradients": bool(np.mean(param_grads) > 1e-7) if param_grads else False
            }

        # Check QualityEncoder gradients
        qe_grads = [float(p.grad.norm().item()) for p in self.model.quality_encoder.parameters() if p.grad is not None]
        grad_report["quality_encoder"] = {
            "mean_param_grad_norm": float(np.mean(qe_grads)) if qe_grads else 0.0,
            "max_param_grad_norm": float(np.max(qe_grads)) if qe_grads else 0.0,
            "has_healthy_gradients": bool(np.mean(qe_grads) > 1e-7) if qe_grads else False
        }

        # Check Classification Head gradients
        head_grads = [float(p.grad.norm().item()) for p in self.model.head.parameters() if p.grad is not None]
        grad_report["classification_head"] = {
            "mean_param_grad_norm": float(np.mean(head_grads)) if head_grads else 0.0,
            "max_param_grad_norm": float(np.max(head_grads)) if head_grads else 0.0
        }

        self.model.zero_grad()
        return grad_report, loss_dict

    def audit_quality_encoder_response(self, clean_images):
        """
        Tests how QualityEncoder responds across increasing degradation severities.
        """
        self.model.eval()
        clean_images = clean_images.to(self.device)
        B = clean_images.shape[0]

        severities = [0, 1, 2, 3, 4]
        results = []

        with torch.no_grad():
            for sev in severities:
                if sev == 0:
                    x_deg = clean_images
                else:
                    x_deg = self.degradation_pipe.apply_degradation(clean_images, degradation_type="gaussian_blur", severity=sev)
                
                d, metrics = self.model.quality_encoder(x_deg)

                lap_var = metrics.get("laplacian_variance")
                hfer = metrics.get("hfer")

                if isinstance(lap_var, list):
                    mean_lap = float(np.mean(lap_var))
                else:
                    mean_lap = float(lap_var)

                if isinstance(hfer, list):
                    mean_hfer = float(np.mean(hfer))
                else:
                    mean_hfer = float(hfer)

                results.append({
                    "severity": sev,
                    "mean_laplacian_variance": round(mean_lap, 4),
                    "mean_fft_hfer": round(mean_hfer, 4),
                    "mean_d_norm": round(float(d.norm(dim=1).mean().item()), 4)
                })

        return results

    def audit_routing_distribution(self, dataloader, max_batches=20):
        """
        Computes detailed distribution statistics for routing weights across stages.
        """
        self.model.eval()
        stage_alphas = {f"stage_{i+1}": [] for i in range(len(self.model.stages))}

        with torch.no_grad():
            for b_idx, batch in enumerate(dataloader):
                if max_batches and b_idx >= max_batches:
                    break
                images = batch[0].to(self.device)
                out = self.model(images, return_intermediates=True)
                weights = out["routing_weights"]  # [B, L, 2]

                for stage_idx in range(len(self.model.stages)):
                    alpha = weights[:, stage_idx, 0].cpu().numpy()
                    stage_alphas[f"stage_{stage_idx+1}"].extend(alpha.tolist())

        dist_report = {}
        for stage_key, alphas in stage_alphas.items():
            arr = np.array(alphas)
            dist_report[stage_key] = {
                "count": len(arr),
                "mean_alpha": round(float(np.mean(arr)), 4),
                "std_alpha": round(float(np.std(arr)), 4),
                "min_alpha": round(float(np.min(arr)), 4),
                "max_alpha": round(float(np.max(arr)), 4),
                "median_alpha": round(float(np.median(arr)), 4),
                "p10_alpha": round(float(np.percentile(arr, 10)), 4),
                "p90_alpha": round(float(np.percentile(arr, 90)), 4),
                "frac_alpha_gt_0_55": round(float(np.mean(arr > 0.55)), 4),
                "frac_alpha_lt_0_45": round(float(np.mean(arr < 0.45)), 4),
                "frac_alpha_gt_0_60": round(float(np.mean(arr > 0.60)), 4),
                "frac_alpha_lt_0_40": round(float(np.mean(arr < 0.40)), 4)
            }
        return dist_report
