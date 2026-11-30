"""
Controlled Degradation and Robustness Benchmark Engine (Phase 2 Objective B)
Evaluates Model A and Model D over controlled degradation grids:
- Gaussian blur (mild=1, moderate=2, severe=4)
- Gaussian noise (mild=1, moderate=2)
Measures accuracy degradation curves and per-sample routing shift Delta alpha.
"""

import os
import json
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import accuracy_score, f1_score, recall_score, confusion_matrix, roc_auc_score

from ml_core.degradation.synthetic_blur import SyntheticDegradationPipeline


class RobustnessBenchmarkEngine:
    """
    Evaluates models across clean and degraded conditions, recording classification metrics
    and per-sample routing shifts.
    """
    def __init__(self, device="cpu"):
        self.device = device
        self.degradation_pipe = SyntheticDegradationPipeline()

    def evaluate_condition(self, model, dataloader, degradation_type="clean", severity=0, is_adaptive=False):
        model.eval()
        all_preds = []
        all_targets = []
        all_probs = []
        
        # Per-stage routing collection
        stage_alphas = {f"stage_{i+1}": [] for i in range(4)} if is_adaptive else None

        with torch.no_grad():
            for batch in dataloader:
                images, targets = batch[0].to(self.device), batch[1].to(self.device)
                
                # Apply degradation
                if severity > 0 and degradation_type != "clean":
                    images = self.degradation_pipe.apply_degradation(
                        images, degradation_type=degradation_type, severity=severity
                    )

                if is_adaptive:
                    out = model(images, return_intermediates=True)
                    logits = out["logits"]
                    weights = out["routing_weights"]  # [B, L, 2]
                    for s_idx in range(4):
                        stage_alphas[f"stage_{s_idx+1}"].extend(weights[:, s_idx, 0].cpu().numpy().tolist())
                else:
                    logits = model(images)

                probs = F.softmax(logits, dim=-1)
                preds = torch.argmax(probs, dim=-1)

                all_preds.extend(preds.cpu().numpy().tolist())
                all_targets.extend(targets.cpu().numpy().tolist())
                all_probs.extend(probs[:, 1].cpu().numpy().tolist() if logits.shape[1] == 2 else probs.cpu().numpy().tolist())

        y_true = np.array(all_targets)
        y_pred = np.array(all_preds)
        y_prob = np.array(all_probs)

        acc = float(accuracy_score(y_true, y_pred) * 100)
        macro_f1 = float(f1_score(y_true, y_pred, average="macro") * 100)
        binary_f1 = float(f1_score(y_true, y_pred, average="binary") * 100) if len(np.unique(y_true)) == 2 else macro_f1
        sens = float(recall_score(y_true, y_pred, pos_label=1) * 100) if len(np.unique(y_true)) == 2 else 0.0

        cm = confusion_matrix(y_true, y_pred).tolist()
        spec = float((cm[0][0] / (cm[0][0] + cm[0][1])) * 100) if len(cm) == 2 and (cm[0][0] + cm[0][1]) > 0 else 0.0

        try:
            auc = float(roc_auc_score(y_true, y_prob) * 100)
        except Exception:
            auc = 0.0

        result = {
            "condition": f"{degradation_type}_sev_{severity}",
            "degradation_type": degradation_type,
            "severity": severity,
            "accuracy": round(acc, 2),
            "macro_f1": round(macro_f1, 2),
            "binary_f1": round(binary_f1, 2),
            "sensitivity": round(sens, 2),
            "specificity": round(spec, 2),
            "roc_auc": round(auc, 2),
            "confusion_matrix": cm,
            "total_samples": len(y_true)
        }

        if is_adaptive and stage_alphas:
            routing_stats = {}
            for s_key, a_list in stage_alphas.items():
                arr = np.array(a_list)
                routing_stats[s_key] = {
                    "mean_alpha": round(float(np.mean(arr)), 4),
                    "std_alpha": round(float(np.std(arr)), 4),
                    "mean_beta": round(float(1.0 - np.mean(arr)), 4),
                    "min_alpha": round(float(np.min(arr)), 4),
                    "max_alpha": round(float(np.max(arr)), 4)
                }
            result["routing_telemetry"] = routing_stats
            result["raw_alphas"] = stage_alphas

        return result

    def compute_paired_routing_shifts(self, model, dataloader, degradation_type="gaussian_blur", severity=2):
        """
        Computes per-sample delta_alpha = alpha_degraded - alpha_clean for paired analysis.
        """
        model.eval()
        delta_alphas = {f"stage_{i+1}": [] for i in range(4)}

        with torch.no_grad():
            for batch in dataloader:
                clean_imgs = batch[0].to(self.device)
                deg_imgs = self.degradation_pipe.apply_degradation(
                    clean_imgs, degradation_type=degradation_type, severity=severity
                )

                out_clean = model(clean_imgs, return_intermediates=True)
                out_deg = model(deg_imgs, return_intermediates=True)

                w_clean = out_clean["routing_weights"]  # [B, L, 2]
                w_deg = out_deg["routing_weights"]      # [B, L, 2]

                for s_idx in range(4):
                    a_clean = w_clean[:, s_idx, 0].cpu().numpy()
                    a_deg = w_deg[:, s_idx, 0].cpu().numpy()
                    shift = a_deg - a_clean
                    delta_alphas[f"stage_{s_idx+1}"].extend(shift.tolist())

        shift_report = {}
        for s_key, shifts in delta_alphas.items():
            arr = np.array(shifts)
            shift_report[s_key] = {
                "mean_delta_alpha": round(float(np.mean(arr)), 6),
                "std_delta_alpha": round(float(np.std(arr)), 6),
                "median_delta_alpha": round(float(np.median(arr)), 6),
                "pct_increased_local": round(float(np.mean(arr > 0) * 100), 2),
                "pct_increased_global": round(float(np.mean(arr < 0) * 100), 2),
                "max_positive_shift": round(float(np.max(arr)), 6),
                "max_negative_shift": round(float(np.min(arr)), 6)
            }
        return shift_report
