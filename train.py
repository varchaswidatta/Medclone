"""
CLI Training Script for MedViTV2 Baseline (Model A) and Proposed Adaptive (Model D).

Usage:
    # Train Model A (Baseline MedViTV2)
    python train.py --model_type baseline --epochs 5 --batch_size 16 --evaluate_test

    # Train Model D (Proposed Adaptive MedViTV2)
    python train.py --model_type adaptive --epochs 5 --batch_size 16 --evaluate_test
"""

import os
import random
import json
import argparse
import numpy as np
import torch

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.trainer.engine import MedViTTrainer
from ml_core.evaluation.evaluator import ModelEvaluator
from datasets.medmnist_loader import get_pneumoniamnist_loaders


def set_seed(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def run_training(args):
    set_seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[*] Execution device: {device}")

    is_adaptive = (args.model_type.lower() == "adaptive")
    exp_name = f"{args.dataset.lower()}_{args.model_type.lower()}"
    exp_dir = os.path.join(args.experiment_dir, exp_name)
    os.makedirs(exp_dir, exist_ok=True)
    os.makedirs(args.checkpoint_dir, exist_ok=True)

    # 1. Load Data
    print(f"[*] Loading dataset: {args.dataset} (return_degraded={is_adaptive})...")
    from datasets.medmnist_loader import get_medmnist_loaders
    train_loader, val_loader, test_loader, dataset_info = get_medmnist_loaders(
        dataset_name=args.dataset.lower(),
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=args.image_size,
        num_workers=args.num_workers,
        augment=True,
        return_degraded=is_adaptive,
        degradation_severity=2,
        seed=args.seed
    )
    print(f"[*] Dataset info: {dataset_info}")

    dims = tuple(map(int, args.dims.split(",")))
    heads = tuple(map(int, args.heads.split(",")))

    config = {
        "model_type": args.model_type,
        "is_adaptive": is_adaptive,
        "dataset": args.dataset,
        "num_classes": dataset_info["num_classes"],
        "dims": dims,
        "heads": heads,
        "epochs": args.epochs,
        "batch_size": args.batch_size,
        "lr": args.lr,
        "weight_decay": args.weight_decay,
        "seed": args.seed,
        "image_size": args.image_size,
        "device": device
    }

    # 2. Build Model
    if is_adaptive:
        model = MedViTV2Adaptive(
            num_classes=dataset_info["num_classes"],
            dims=dims,
            heads=heads,
            d_deg=16
        )
    else:
        model = MedViTV2Baseline(
            num_classes=dataset_info["num_classes"],
            dims=dims,
            heads=heads
        )

    total_params = sum(p.numel() for p in model.parameters())
    print(f"[*] Model built: {model.__class__.__name__} | Total Parameters: {total_params:,}")

    # 3. Train
    trainer = MedViTTrainer(
        model=model,
        is_adaptive=is_adaptive,
        lr=args.lr,
        weight_decay=args.weight_decay,
        epochs=args.epochs,
        lambda_entropy=args.lambda_entropy,
        lambda_consistency=args.lambda_consistency,
        label_smoothing=args.label_smoothing,
        device=device,
        checkpoint_dir=args.checkpoint_dir,
        experiment_dir=exp_dir,
        experiment_name=f"medvitv2_{args.model_type.lower()}_{args.dataset.lower()}",
        config=config
    )

    best_checkpoint_path, history = trainer.train(
        train_loader=train_loader,
        val_loader=val_loader,
        max_train_batches=args.max_train_batches,
        max_val_batches=args.max_val_batches
    )

    # 4. Optional Test Evaluation
    if args.evaluate_test:
        print(f"\n[*] Evaluating best checkpoint on official test split...")
        eval_checkpoint = torch.load(best_checkpoint_path, map_location=device)
        model.load_state_dict(eval_checkpoint["model_state_dict"])
        evaluator = ModelEvaluator(model=model, device=device)
        test_metrics = evaluator.evaluate(test_loader, is_adaptive=is_adaptive, max_batches=args.max_test_batches)

        print("\n" + "=" * 50)
        print(f"TEST RESULTS — {args.model_type.upper()} ({args.dataset.upper()})")
        print("=" * 50)
        print(f"Accuracy:    {test_metrics['accuracy']}%")
        print(f"Macro-F1:    {test_metrics['macro_f1']}%")
        print(f"Binary-F1:   {test_metrics['binary_f1']}%")
        print(f"Sensitivity: {test_metrics['sensitivity']}% (Recall)")
        print(f"Specificity: {test_metrics['specificity']}%")
        print(f"ROC-AUC:     {test_metrics['roc_auc']}%")
        print(f"Confusion Matrix:\n{test_metrics['confusion_matrix']}")

        metrics_file = os.path.join(exp_dir, "metrics.json")
        with open(metrics_file, "w") as f:
            json.dump(test_metrics, f, indent=2)
        print(f"[*] Saved test metrics to: {metrics_file}")
        print("=" * 50)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MedViTV2 Baseline or Adaptive Model")
    parser.add_argument("--model_type", type=str, default="baseline", choices=["baseline", "adaptive"])
    parser.add_argument("--dataset", type=str, default="pneumoniamnist")
    parser.add_argument("--data_dir", type=str, default="./data")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--weight_decay", type=float, default=1e-2)
    parser.add_argument("--dims", type=str, default="32,64,128,256")
    parser.add_argument("--heads", type=str, default="2,2,4,8")
    parser.add_argument("--image_size", type=int, default=224)
    parser.add_argument("--num_workers", type=int, default=0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--lambda_entropy", type=float, default=0.01)
    parser.add_argument("--lambda_consistency", type=float, default=0.1)
    parser.add_argument("--label_smoothing", type=float, default=0.1)
    parser.add_argument("--max_train_batches", type=int, default=None)
    parser.add_argument("--max_val_batches", type=int, default=None)
    parser.add_argument("--max_test_batches", type=int, default=None)
    parser.add_argument("--checkpoint_dir", type=str, default="./checkpoints")
    parser.add_argument("--experiment_dir", type=str, default="./experiments")
    parser.add_argument("--evaluate_test", action="store_true", default=True)
    args = parser.parse_args()

    run_training(args)
