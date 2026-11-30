"""
Controlled Ablation Study Runner (Phase 2 Objective D)
Evaluates 5 architectural and loss configurations on PneumoniaMNIST under identical seed and optimizer conditions:
1. Config 1 (Model A): Static Baseline (F = F_L + F_G, no router, no quality encoder)
2. Config 2: Adaptive Router WITHOUT Quality Encoder (z = [s_L, s_G], L_cls only)
3. Config 3: Adaptive Router + Quality Encoder with L_cls only (no entropy reg, no consistency loss)
4. Config 4: Adaptive Router + Quality Encoder + Entropy Regularization (L_cls + 0.01 * L_entropy)
5. Config 5 (Model D): Full Proposed Model (Router + Quality + 0.01 * L_entropy + 0.1 * L_consistency with twin batching)
"""

import os
import json
import argparse
import torch
import torch.nn as nn

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.trainer.engine import MedViTTrainer
from ml_core.evaluation.evaluator import ModelEvaluator
from datasets.medmnist_loader import get_pneumoniamnist_loaders


def run_ablation_suite(args):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[*] Running Controlled Ablation Suite on: {device}")
    os.makedirs(args.output_dir, exist_ok=True)
    os.makedirs(args.checkpoint_dir, exist_ok=True)

    dims = tuple(map(int, args.dims.split(",")))
    heads = tuple(map(int, args.heads.split(",")))

    # 1. Load Data
    train_loader_single, val_loader, test_loader, info = get_pneumoniamnist_loaders(
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=224,
        num_workers=0,
        augment=True,
        return_degraded=False,
        seed=args.seed
    )

    ablation_results = {}

    # -------------------------------------------------------------
    # Config 2: Adaptive Router WITHOUT Quality Encoder (d_deg=0)
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("CONFIG 2: Adaptive Router WITHOUT Quality Encoder (z=[s_L, s_G])")
    print("=" * 60)
    
    # Instantiate model with d_deg=0
    model_cfg2 = MedViTV2Adaptive(
        num_classes=info["num_classes"],
        dims=dims,
        heads=heads,
        d_deg=0
    ).to(device)

    trainer_cfg2 = MedViTTrainer(
        model=model_cfg2,
        is_adaptive=False,  # Train with standard L_cls
        lr=args.lr,
        weight_decay=args.weight_decay,
        epochs=args.epochs,
        label_smoothing=0.1,
        device=device,
        checkpoint_dir=args.checkpoint_dir,
        experiment_dir=os.path.join(args.output_dir, "config2_no_qe"),
        experiment_name="medvitv2_ablation_config2_no_qe",
        config={"ablation": "config_2_no_qe"}
    )
    best_chk_cfg2, _ = trainer_cfg2.train(
        train_loader=train_loader_single,
        val_loader=val_loader,
        max_train_batches=args.max_train_batches,
        max_val_batches=args.max_val_batches
    )
    chk2 = torch.load(best_chk_cfg2, map_location=device)
    model_cfg2.load_state_dict(chk2["model_state_dict"])
    evaluator2 = ModelEvaluator(model=model_cfg2, device=device)
    m2 = evaluator2.evaluate(test_loader, is_adaptive=True, max_batches=args.max_test_batches)
    ablation_results["config_2_no_quality_encoder"] = m2
    print(f"[*] Config 2 Test Accuracy: {m2['accuracy']}% | Macro-F1: {m2['macro_f1']}% | Specificity: {m2['specificity']}%")

    # -------------------------------------------------------------
    # Config 3: Adaptive Router + Quality Encoder with L_cls only
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("CONFIG 3: Adaptive Router + Quality Encoder (L_cls only)")
    print("=" * 60)

    model_cfg3 = MedViTV2Adaptive(
        num_classes=info["num_classes"],
        dims=dims,
        heads=heads,
        d_deg=16
    ).to(device)

    trainer_cfg3 = MedViTTrainer(
        model=model_cfg3,
        is_adaptive=False,  # Single batch L_cls only
        lr=args.lr,
        weight_decay=args.weight_decay,
        epochs=args.epochs,
        label_smoothing=0.1,
        device=device,
        checkpoint_dir=args.checkpoint_dir,
        experiment_dir=os.path.join(args.output_dir, "config3_cls_only"),
        experiment_name="medvitv2_ablation_config3_cls_only",
        config={"ablation": "config_3_cls_only"}
    )
    best_chk_cfg3, _ = trainer_cfg3.train(
        train_loader=train_loader_single,
        val_loader=val_loader,
        max_train_batches=args.max_train_batches,
        max_val_batches=args.max_val_batches
    )
    chk3 = torch.load(best_chk_cfg3, map_location=device)
    model_cfg3.load_state_dict(chk3["model_state_dict"])
    evaluator3 = ModelEvaluator(model=model_cfg3, device=device)
    m3 = evaluator3.evaluate(test_loader, is_adaptive=True, max_batches=args.max_test_batches)
    ablation_results["config_3_qe_cls_only"] = m3
    print(f"[*] Config 3 Test Accuracy: {m3['accuracy']}% | Macro-F1: {m3['macro_f1']}% | Specificity: {m3['specificity']}%")

    # -------------------------------------------------------------
    # Config 4: Adaptive Router + Quality Encoder + Entropy Reg (L_cls + 0.01*L_entropy)
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("CONFIG 4: Adaptive Router + Quality Encoder + Entropy Loss")
    print("=" * 60)

    model_cfg4 = MedViTV2Adaptive(
        num_classes=info["num_classes"],
        dims=dims,
        heads=heads,
        d_deg=16
    ).to(device)

    trainer_cfg4 = MedViTTrainer(
        model=model_cfg4,
        is_adaptive=True,
        lambda_entropy=0.01,
        lambda_consistency=0.0,  # No consistency loss
        lr=args.lr,
        weight_decay=args.weight_decay,
        epochs=args.epochs,
        label_smoothing=0.1,
        device=device,
        checkpoint_dir=args.checkpoint_dir,
        experiment_dir=os.path.join(args.output_dir, "config4_entropy_only"),
        experiment_name="medvitv2_ablation_config4_entropy_only",
        config={"ablation": "config_4_entropy_only"}
    )
    best_chk_cfg4, _ = trainer_cfg4.train(
        train_loader=train_loader_single,
        val_loader=val_loader,
        max_train_batches=args.max_train_batches,
        max_val_batches=args.max_val_batches
    )
    chk4 = torch.load(best_chk_cfg4, map_location=device)
    model_cfg4.load_state_dict(chk4["model_state_dict"])
    evaluator4 = ModelEvaluator(model=model_cfg4, device=device)
    m4 = evaluator4.evaluate(test_loader, is_adaptive=True, max_batches=args.max_test_batches)
    ablation_results["config_4_qe_entropy_only"] = m4
    print(f"[*] Config 4 Test Accuracy: {m4['accuracy']}% | Macro-F1: {m4['macro_f1']}% | Specificity: {m4['specificity']}%")

    # Load Config 1 (Baseline) and Config 5 (Full Model D) metrics
    with open("experiments/pneumonia_baseline/metrics.json") as f:
        ablation_results["config_1_static_baseline"] = json.load(f)
    with open("experiments/pneumonia_adaptive/metrics.json") as f:
        ablation_results["config_5_full_proposed_model"] = json.load(f)

    # Save summary table
    summary_file = os.path.join(args.output_dir, "ablation_study_summary.json")
    with open(summary_file, "w") as f:
        json.dump(ablation_results, f, indent=2)
    print(f"\n[*] Full ablation summary saved to: {summary_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Controlled Ablation Suite")
    parser.add_argument("--data_dir", type=str, default="./data")
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--weight_decay", type=float, default=1e-2)
    parser.add_argument("--dims", type=str, default="32,64,128,256")
    parser.add_argument("--heads", type=str, default="2,2,4,8")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max_train_batches", type=int, default=25)
    parser.add_argument("--max_val_batches", type=int, default=15)
    parser.add_argument("--max_test_batches", type=int, default=25)
    parser.add_argument("--checkpoint_dir", type=str, default="./checkpoints")
    parser.add_argument("--output_dir", type=str, default="experiments/phase2/ablations")
    args = parser.parse_args()
    run_ablation_suite(args)
