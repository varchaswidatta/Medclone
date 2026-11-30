"""
Training Engine for MedViTV2 Baseline (Model A) and Proposed Adaptive Model (Model D).
Supports:
- AdamW optimizer & CosineAnnealingLR scheduler
- CrossEntropyLoss (Model A single-label), BCEWithLogitsLoss (Model A multi-label)
- CompositeRoutingLoss (Model D with clean/degraded twin batching)
- Epoch progress, training history logging, best model checkpointing
- Clean fallback to CPU or GPU acceleration
"""

import os
import time
import json
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from ml_core.losses.composite_loss import CompositeRoutingLoss
from ml_core.evaluation.evaluator import ModelEvaluator


class MedViTTrainer:
    """
    Standardized trainer for medical vision experiments.
    """
    def __init__(
        self,
        model,
        is_adaptive=False,
        is_multilabel=False,
        lr=1e-4,
        weight_decay=1e-2,
        epochs=10,
        lambda_entropy=0.01,
        lambda_consistency=0.1,
        label_smoothing=0.1,
        device="cpu",
        checkpoint_dir="./checkpoints",
        experiment_dir="./experiments/default",
        experiment_name="medvit_experiment",
        config=None
    ):
        self.model = model.to(device)
        self.is_adaptive = is_adaptive
        self.is_multilabel = is_multilabel
        self.epochs = epochs
        self.device = device
        self.checkpoint_dir = checkpoint_dir
        self.experiment_dir = experiment_dir
        self.experiment_name = experiment_name
        self.config = config or {}

        os.makedirs(self.checkpoint_dir, exist_ok=True)
        os.makedirs(self.experiment_dir, exist_ok=True)

        # Optimizer
        self.optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=lr,
            weight_decay=weight_decay
        )

        # Scheduler
        self.scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
            self.optimizer,
            T_max=epochs,
            eta_min=1e-6
        )

        # Loss function
        if is_adaptive:
            self.criterion = CompositeRoutingLoss(
                lambda_entropy=lambda_entropy,
                lambda_consistency=lambda_consistency,
                label_smoothing=label_smoothing,
                is_multilabel=is_multilabel
            )
        else:
            if is_multilabel:
                self.criterion = nn.BCEWithLogitsLoss()
            else:
                self.criterion = nn.CrossEntropyLoss(label_smoothing=label_smoothing)

        self.evaluator = ModelEvaluator(self.model, device=self.device)

        self.train_history = {
            "epoch": [],
            "train_loss": [],
            "val_loss": [],
            "val_accuracy": [],
            "val_macro_f1": [],
            "lr": []
        }

    def train_epoch(self, train_loader, max_batches=None):
        """Runs one training epoch"""
        self.model.train()
        total_loss = 0.0
        num_batches = 0

        for batch_idx, batch in enumerate(train_loader):
            if max_batches is not None and batch_idx >= max_batches:
                break

            self.optimizer.zero_grad()

            if self.is_adaptive:
                # Twin batching: clean and degraded
                if len(batch) == 3:
                    images_clean, images_deg, targets = batch
                    images_clean = images_clean.to(self.device)
                    images_deg = images_deg.to(self.device)
                    targets = targets.to(self.device)

                    out_clean = self.model(images_clean, return_intermediates=True)
                    out_deg = self.model(images_deg, return_intermediates=True)

                    loss_dict = self.criterion(
                        logits=out_clean["logits"],
                        targets=targets,
                        routing_weights=out_clean["routing_weights"],
                        logits_blur=out_deg["logits"],
                        feat_clean=out_clean.get("final_features"),
                        feat_blur=out_deg.get("final_features")
                    )
                    loss = loss_dict["loss_total"]
                else:
                    images, targets = batch
                    images = images.to(self.device)
                    targets = targets.to(self.device)

                    out = self.model(images, return_intermediates=True)
                    loss_dict = self.criterion(
                        logits=out["logits"],
                        targets=targets,
                        routing_weights=out["routing_weights"]
                    )
                    loss = loss_dict["loss_total"]
            else:
                # Model A baseline
                if len(batch) == 3:
                    images, _, targets = batch
                else:
                    images, targets = batch

                images = images.to(self.device)
                targets = targets.to(self.device)

                logits = self.model(images)
                if self.is_multilabel:
                    targets_float = targets.float() if not targets.is_floating_point() else targets
                    loss = self.criterion(logits, targets_float)
                else:
                    targets_long = targets.long() if targets.is_floating_point() else targets
                    loss = self.criterion(logits, targets_long)

            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            self.optimizer.step()

            total_loss += loss.item()
            num_batches += 1

            if num_batches % 5 == 0 or (max_batches and num_batches == max_batches):
                print(f"    Batch [{num_batches}/{max_batches or len(train_loader)}] Loss: {loss.item():.4f}", flush=True)

        avg_loss = total_loss / max(num_batches, 1)
        return avg_loss

    def validate(self, val_loader, max_val_batches=None):
        """Runs validation in a single unified pass and computes loss & metrics"""
        self.model.eval()
        metrics = self.evaluator.evaluate(
            val_loader,
            is_adaptive=self.is_adaptive,
            is_multilabel=self.is_multilabel,
            criterion=self.criterion,
            max_batches=max_val_batches
        )
        return metrics

    def train(self, train_loader, val_loader, max_train_batches=None, max_val_batches=None):
        """
        Executes full training loop across self.epochs.
        Saves best model based on validation Macro-F1 or Macro-AUC.
        """
        best_score = -1.0
        best_checkpoint_path = os.path.join(self.checkpoint_dir, f"{self.experiment_name}_best.pth")

        print(f"\n[*] Starting training: {self.experiment_name}", flush=True)
        print(f"[*] Total Epochs: {self.epochs} | Adaptive: {self.is_adaptive} | Multilabel: {self.is_multilabel} | Device: {self.device}", flush=True)

        for epoch in range(1, self.epochs + 1):
            t_start = time.time()
            print(f"\n--- Epoch {epoch}/{self.epochs} ---", flush=True)
            train_loss = self.train_epoch(train_loader, max_batches=max_train_batches)
            val_metrics = self.validate(val_loader, max_val_batches=max_val_batches)
            current_lr = float(self.optimizer.param_groups[0]["lr"])

            self.scheduler.step()
            t_elapsed = time.time() - t_start

            val_f1 = val_metrics["macro_f1"]
            val_acc = val_metrics["accuracy"]
            val_loss = val_metrics.get("eval_loss", val_metrics.get("val_loss", 0.0))
            score_to_track = val_f1 if not self.is_multilabel else val_metrics.get("macro_auc", val_f1)

            self.train_history["epoch"].append(epoch)
            self.train_history["train_loss"].append(round(train_loss, 4))
            self.train_history["val_loss"].append(val_loss)
            self.train_history["val_accuracy"].append(val_acc)
            self.train_history["val_macro_f1"].append(val_f1)
            self.train_history["lr"].append(current_lr)

            is_best = score_to_track > best_score
            if is_best or epoch == 1:
                best_score = score_to_track
                save_dict = {
                    "epoch": epoch,
                    "model_state_dict": self.model.state_dict(),
                    "optimizer_state_dict": self.optimizer.state_dict(),
                    "val_metrics": val_metrics,
                    "config": self.config
                }
                torch.save(save_dict, best_checkpoint_path)
                status_str = f"Time: {t_elapsed:.1f}s * [BEST MODEL SAVED]"
            else:
                status_str = f"Time: {t_elapsed:.1f}s"

            print(
                f"Epoch [{epoch:02d}/{self.epochs:02d}] Summary: "
                f"Train Loss: {train_loss:.4f} | "
                f"Val Loss: {val_loss:.4f} | "
                f"Val Acc: {val_acc:.2f}% | "
                f"Val F1: {val_f1:.2f}% | "
                f"{status_str}",
                flush=True
            )

        print(f"[*] Training finished. Best Checkpoint: {best_checkpoint_path}", flush=True)

        # Save training history
        history_path = os.path.join(self.experiment_dir, "train_history.json")
        with open(history_path, "w") as f:
            json.dump(self.train_history, f, indent=2)

        return best_checkpoint_path, self.train_history
