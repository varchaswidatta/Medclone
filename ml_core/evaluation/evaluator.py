"""
Evaluation and Metrics Engine for MedViT-FYP
Computes comprehensive, scientifically valid medical classification metrics:
- Single-label: Accuracy, Macro-F1, Binary-F1, Sensitivity, Specificity, ROC-AUC (OVR), Confusion Matrix
- Multi-label: Macro-AUC, Micro-AUC, Per-Label AUC, Macro-F1, Micro-F1, Per-Label F1, Subset Accuracy, Hamming Accuracy
- Comprehensive Routing Telemetry: Mean, Std, Median, Min, Max, Entropy, Percentiles, Range Fractions, and Sum Checks
"""

import os
import json
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    recall_score,
    roc_auc_score,
    confusion_matrix,
    classification_report
)


class ModelEvaluator:
    """
    Independent Evaluation Engine for MedViTV2 Baseline (Model A) and Adaptive (Model D).
    """
    def __init__(self, model, device="cpu"):
        self.model = model.to(device)
        self.device = device
        self.model.eval()

    @torch.no_grad()
    def evaluate(self, data_loader, is_adaptive=False, is_multilabel=False, criterion=None, max_batches=None):
        """
        Runs evaluation loop over given data_loader.
        Returns dictionary of all metrics, loss, and routing telemetry.
        """
        self.model.eval()

        all_preds = []
        all_targets = []
        all_probs = []
        all_routing_weights = []  # List of [L, 2] tensors per sample
        total_eval_loss = 0.0
        num_batches = 0

        for batch_idx, batch in enumerate(data_loader):
            if max_batches is not None and batch_idx >= max_batches:
                break

            if len(batch) == 3:
                # Twin batch (clean, degraded, label)
                images, _, targets = batch
            else:
                images, targets = batch

            images = images.to(self.device)
            targets = targets.to(self.device)

            if is_adaptive:
                out = self.model(images, return_intermediates=True)
                logits = out["logits"]
                weights = out["routing_weights"]  # [B, L, 2]
                all_routing_weights.append(weights.cpu().numpy())

                if is_multilabel:
                    probs = torch.sigmoid(logits)
                else:
                    probs = out.get("probabilities", F.softmax(logits, dim=-1))

                if criterion is not None:
                    loss_dict = criterion(
                        logits=logits,
                        targets=targets,
                        routing_weights=weights
                    )
                    total_eval_loss += loss_dict["loss_total"].item()
            else:
                logits = self.model(images)
                if is_multilabel:
                    probs = torch.sigmoid(logits)
                else:
                    probs = F.softmax(logits, dim=-1)

                if criterion is not None:
                    loss = criterion(logits, targets)
                    total_eval_loss += loss.item()

            num_batches += 1

            if is_multilabel:
                preds = (probs > 0.5).int()
            else:
                preds = torch.argmax(logits, dim=-1)

            all_preds.extend(preds.cpu().numpy().tolist())
            all_targets.extend(targets.cpu().numpy().tolist())
            all_probs.extend(probs.cpu().numpy().tolist())

        all_preds = np.array(all_preds)
        all_targets = np.array(all_targets)
        all_probs = np.array(all_probs)
        avg_eval_loss = total_eval_loss / max(num_batches, 1)

        # -------------------------------------------------------------
        # Multi-Label Metrics (ChestMNIST)
        # -------------------------------------------------------------
        if is_multilabel:
            num_labels = all_probs.shape[1]

            # Subset exact match accuracy & Hamming element-wise accuracy
            subset_acc = float((all_preds == all_targets).all(axis=1).mean() * 100)
            hamming_acc = float((all_preds == all_targets).mean() * 100)

            # Macro & Micro F1
            macro_f1 = float(f1_score(all_targets, all_preds, average="macro", zero_division=0) * 100)
            micro_f1 = float(f1_score(all_targets, all_preds, average="micro", zero_division=0) * 100)

            # Per-label F1
            per_label_f1 = f1_score(all_targets, all_preds, average=None, zero_division=0)
            per_label_f1_dict = {f"label_{i}": round(float(per_label_f1[i] * 100), 2) for i in range(num_labels)}

            # Macro & Micro ROC-AUC & Per-Label AUC
            per_label_auc_dict = {}
            valid_aucs = []
            for i in range(num_labels):
                try:
                    if len(np.unique(all_targets[:, i])) > 1:
                        auc_i = float(roc_auc_score(all_targets[:, i], all_probs[:, i]))
                        per_label_auc_dict[f"label_{i}"] = round(auc_i * 100, 2)
                        valid_aucs.append(auc_i)
                    else:
                        per_label_auc_dict[f"label_{i}"] = 50.0
                except Exception:
                    per_label_auc_dict[f"label_{i}"] = 50.0

            macro_auc = float(np.mean(valid_aucs) * 100) if valid_aucs else 50.0
            try:
                micro_auc = float(roc_auc_score(all_targets, all_probs, average="micro") * 100)
            except Exception:
                micro_auc = 50.0

            metrics = {
                "task": "multi-label",
                "accuracy": round(hamming_acc, 2),  # Element-wise Hamming accuracy
                "hamming_accuracy": round(hamming_acc, 2),
                "subset_accuracy": round(subset_acc, 2),
                "macro_f1": round(macro_f1, 2),
                "micro_f1": round(micro_f1, 2),
                "per_label_f1": per_label_f1_dict,
                "roc_auc": round(macro_auc, 2),  # Macro AUC
                "macro_auc": round(macro_auc, 2),
                "micro_auc": round(micro_auc, 2),
                "per_label_auc": per_label_auc_dict,
                "eval_loss": round(avg_eval_loss, 4),
                "total_samples": len(all_targets)
            }

        # -------------------------------------------------------------
        # Single-Label Metrics (RetinaMNIST, PathMNIST, Derma, Pneumonia)
        # -------------------------------------------------------------
        else:
            acc = float(accuracy_score(all_targets, all_preds))
            macro_f1 = float(f1_score(all_targets, all_preds, average="macro", zero_division=0))
            num_classes = all_probs.shape[1] if all_probs.ndim > 1 else 2

            if num_classes == 2:
                binary_f1 = float(f1_score(all_targets, all_preds, average="binary", zero_division=0))
                sensitivity = float(recall_score(all_targets, all_preds, pos_label=1, zero_division=0))
                cm = confusion_matrix(all_targets, all_preds, labels=[0, 1])
                if cm.shape == (2, 2):
                    tn, fp, fn, tp = cm.ravel()
                    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
                else:
                    specificity = 0.0

                try:
                    auc = float(roc_auc_score(all_targets, all_probs[:, 1]))
                except Exception:
                    auc = 50.0
            else:
                binary_f1 = macro_f1
                sensitivity = float(recall_score(all_targets, all_preds, average="macro", zero_division=0))
                cm = confusion_matrix(all_targets, all_preds, labels=list(range(num_classes)))
                specificity = 0.0
                try:
                    auc = float(roc_auc_score(all_targets, all_probs, multi_class="ovr"))
                except Exception:
                    auc = 50.0

            # Per-class F1
            per_class_f1 = f1_score(all_targets, all_preds, labels=list(range(num_classes)), average=None, zero_division=0)
            per_class_f1_dict = {f"class_{i}": round(float(per_class_f1[i] * 100), 2) for i in range(num_classes)}

            metrics = {
                "task": "single-label",
                "accuracy": round(acc * 100, 2),
                "macro_f1": round(macro_f1 * 100, 2),
                "binary_f1": round(binary_f1 * 100, 2),
                "per_class_f1": per_class_f1_dict,
                "sensitivity": round(sensitivity * 100, 2),
                "specificity": round(specificity * 100, 2),
                "roc_auc": round(auc * 100, 2),
                "eval_loss": round(avg_eval_loss, 4),
                "total_samples": len(all_targets),
                "confusion_matrix": cm.tolist()
            }

        # -------------------------------------------------------------
        # Comprehensive Router Telemetry
        # -------------------------------------------------------------
        if is_adaptive and len(all_routing_weights) > 0:
            concat_weights = np.concatenate(all_routing_weights, axis=0)  # [N, L, 2]
            num_stages = concat_weights.shape[1]
            routing_stats = {}
            for l in range(num_stages):
                alpha_l = concat_weights[:, l, 0]
                beta_l = concat_weights[:, l, 1]
                eps = 1e-7
                p_l = np.clip(np.stack([alpha_l, beta_l], axis=-1), eps, 1.0 - eps)
                entropy_l = -np.sum(p_l * np.log(p_l), axis=-1)

                routing_stats[f"stage_{l+1}"] = {
                    "mean_alpha": round(float(np.mean(alpha_l)), 4),
                    "std_alpha": round(float(np.std(alpha_l)), 4),
                    "median_alpha": round(float(np.median(alpha_l)), 4),
                    "min_alpha": round(float(np.min(alpha_l)), 4),
                    "max_alpha": round(float(np.max(alpha_l)), 4),
                    "mean_beta": round(float(np.mean(beta_l)), 4),
                    "std_beta": round(float(np.std(beta_l)), 4),
                    "median_beta": round(float(np.median(beta_l)), 4),
                    "routing_entropy": round(float(np.mean(entropy_l)), 4),
                    "percentiles_alpha": {
                        "p10": round(float(np.percentile(alpha_l, 10)), 4),
                        "p25": round(float(np.percentile(alpha_l, 25)), 4),
                        "p50": round(float(np.percentile(alpha_l, 50)), 4),
                        "p75": round(float(np.percentile(alpha_l, 75)), 4),
                        "p90": round(float(np.percentile(alpha_l, 90)), 4)
                    },
                    "frac_alpha_gt_0_6": round(float(np.mean(alpha_l > 0.6)), 4),
                    "frac_alpha_gt_0_7": round(float(np.mean(alpha_l > 0.7)), 4),
                    "frac_alpha_lt_0_4": round(float(np.mean(alpha_l < 0.4)), 4),
                    "frac_alpha_lt_0_3": round(float(np.mean(alpha_l < 0.3)), 4),
                    "sum_check_passed": bool(np.allclose(alpha_l + beta_l, 1.0, atol=1e-5))
                }
            metrics["routing_telemetry"] = routing_stats
            metrics["router_telemetry"] = routing_stats

        return metrics
