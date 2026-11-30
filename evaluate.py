"""
CLI Evaluation Script for MedViTV2 Baseline and Adaptive Models
Loads a trained checkpoint and evaluates independently on the test dataset.

Usage:
    python evaluate.py --model_type baseline --checkpoint checkpoints/medvitv2_baseline_pneumoniamnist_best.pth
    python evaluate.py --model_type adaptive --checkpoint checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth
"""

import os
import json
import argparse
import torch

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.evaluation.evaluator import ModelEvaluator
from datasets.medmnist_loader import get_pneumoniamnist_loaders


def evaluate_checkpoint(
    checkpoint_path,
    model_type="baseline",
    dataset_name="pneumoniamnist",
    data_dir="./data",
    batch_size=32,
    device="cpu",
    output_json=None
):
    if not os.path.exists(checkpoint_path):
        raise FileNotFoundError(f"Checkpoint not found at: {checkpoint_path}")

    print(f"[*] Loading checkpoint from: {checkpoint_path}")
    checkpoint = torch.load(checkpoint_path, map_location=device)

    config = checkpoint.get("config", {})
    num_classes = config.get("num_classes", 2)
    dims = config.get("dims", (32, 64, 128, 256))
    heads = config.get("heads", (2, 2, 4, 8))

    # Construct model
    is_adaptive = (model_type.lower() == "adaptive")
    if is_adaptive:
        model = MedViTV2Adaptive(
            num_classes=num_classes,
            dims=dims,
            heads=heads,
            d_deg=config.get("d_deg", 16)
        )
    else:
        model = MedViTV2Baseline(
            num_classes=num_classes,
            dims=dims,
            heads=heads
        )

    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()

    # Load Test dataset
    _, _, test_loader, info = get_pneumoniamnist_loaders(
        data_dir=data_dir,
        batch_size=batch_size,
        image_size=224,
        num_workers=0
    )

    print(f"[*] Evaluating on {info['test_samples']} test samples from {info['dataset_name']}...")
    evaluator = ModelEvaluator(model=model, device=device)
    metrics = evaluator.evaluate(test_loader, is_adaptive=is_adaptive)

    print("\n" + "=" * 50)
    print(f"EVALUATION RESULTS — {model_type.upper()} ({info['dataset_name']})")
    print("=" * 50)
    print(f"Accuracy:    {metrics['accuracy']}%")
    print(f"Macro-F1:    {metrics['macro_f1']}%")
    print(f"Binary-F1:   {metrics['binary_f1']}%")
    print(f"Sensitivity: {metrics['sensitivity']}% (Recall)")
    print(f"Specificity: {metrics['specificity']}%")
    print(f"ROC-AUC:     {metrics['roc_auc']}%")
    print(f"Confusion Matrix:\n{metrics['confusion_matrix']}")

    if "routing_telemetry" in metrics:
        print("\nRouting Telemetry across Stages:")
        for stage, stats in metrics["routing_telemetry"].items():
            print(f"  {stage}: mean alpha={stats['mean_alpha']} (std={stats['std_alpha']}) | mean beta={stats['mean_beta']} (std={stats['std_beta']}) | alpha+beta=1 check: {stats['sum_check_passed']}")
    print("=" * 50 + "\n")

    if output_json:
        os.makedirs(os.path.dirname(output_json), exist_ok=True)
        with open(output_json, "w") as f:
            json.dump(metrics, f, indent=2)
        print(f"[*] Saved metrics to: {output_json}")

    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate MedViTV2 Checkpoint")
    parser.add_argument("--checkpoint", type=str, required=True, help="Path to .pth checkpoint")
    parser.add_argument("--model_type", type=str, default="baseline", choices=["baseline", "adaptive"])
    parser.add_argument("--dataset", type=str, default="pneumoniamnist")
    parser.add_argument("--data_dir", type=str, default="./data")
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--output_json", type=str, default=None)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    evaluate_checkpoint(
        checkpoint_path=args.checkpoint,
        model_type=args.model_type,
        dataset_name=args.dataset,
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        device=device,
        output_json=args.output_json
    )
