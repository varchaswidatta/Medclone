"""
Composite Loss Formulation for Degradation-Aware Adaptive Routing
L_total = L_cls + lambda1 * L_entropy + lambda2 * L_consistency + lambda3 * L_gradcam
Supports both Single-Label Classification (CrossEntropy) and Multi-Label Classification (BCEWithLogits).
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class CompositeRoutingLoss(nn.Module):
    """
    Composite training objective balancing classification accuracy, router entropy,
    and degradation prediction consistency.
    """
    def __init__(
        self,
        lambda_entropy=0.01,
        lambda_consistency=0.1,
        lambda_gradcam=0.0,
        label_smoothing=0.1,
        is_multilabel=False
    ):
        super().__init__()
        self.lambda_entropy = lambda_entropy
        self.lambda_consistency = lambda_consistency
        self.lambda_gradcam = lambda_gradcam
        self.is_multilabel = is_multilabel

        if is_multilabel:
            self.cls_loss_fn = nn.BCEWithLogitsLoss()
        else:
            self.cls_loss_fn = nn.CrossEntropyLoss(label_smoothing=label_smoothing)

    def router_entropy_loss(self, routing_weights):
        """
        routing_weights: [B, L, 2] containing [alpha^l, beta^l]
        H(p) = - sum(p * log(p))
        Penalizes collapse to trivial static distributions.
        """
        eps = 1e-7
        p = torch.clamp(routing_weights, min=eps, max=1.0 - eps)
        entropy = -(p * torch.log(p)).sum(dim=-1)  # [B, L]
        # Return negative mean entropy (minimizing this encourages higher entropy / exploration)
        return -entropy.mean()

    def consistency_loss(self, logits_clean, logits_blur, feat_clean=None, feat_blur=None):
        """
        Encourages invariant diagnostic predictions under degradation:
        - KL-divergence for single-label softmax distributions
        - Binary Cross Entropy matching for multi-label sigmoid distributions
        """
        if self.is_multilabel:
            p_clean = torch.sigmoid(logits_clean.detach())
            loss_cons = F.binary_cross_entropy_with_logits(logits_blur, p_clean)
        else:
            p_clean = F.softmax(logits_clean.detach(), dim=-1)
            log_p_blur = F.log_softmax(logits_blur, dim=-1)
            loss_cons = F.kl_div(log_p_blur, p_clean, reduction="batchmean")

        if feat_clean is not None and feat_blur is not None:
            # Feature alignment L2
            feat_loss = F.mse_loss(feat_blur, feat_clean.detach())
            return loss_cons + 0.1 * feat_loss

        return loss_cons

    def forward(self, logits, targets, routing_weights, logits_blur=None, feat_clean=None, feat_blur=None):
        """
        logits: [B, num_classes]
        targets: [B] (single-label) or [B, num_classes] (multi-label)
        routing_weights: [B, L, 2]
        logits_blur: optional [B, num_classes] for blurred counterpart
        """
        # 1. Classification Loss
        if self.is_multilabel:
            targets_float = targets.float() if not targets.is_floating_point() else targets
            loss_cls = self.cls_loss_fn(logits, targets_float)
        else:
            targets_long = targets.long() if targets.is_floating_point() else targets
            loss_cls = self.cls_loss_fn(logits, targets_long)

        # 2. Router Entropy Regularization
        loss_entropy = self.router_entropy_loss(routing_weights)

        # 3. Consistency Loss under degradation
        if logits_blur is not None:
            loss_consistency = self.consistency_loss(logits, logits_blur, feat_clean, feat_blur)
        else:
            loss_consistency = torch.tensor(0.0, device=logits.device)

        loss_total = (
            loss_cls
            + self.lambda_entropy * loss_entropy
            + self.lambda_consistency * loss_consistency
        )

        return {
            "loss_total": loss_total,
            "loss_cls": loss_cls.item(),
            "loss_entropy": loss_entropy.item(),
            "loss_consistency": loss_consistency.item() if torch.is_tensor(loss_consistency) else float(loss_consistency)
        }
