"""
CLI Runner for Controlled Degradation & Robustness Experiments (Phase 2 Objective B)
Compares Model A Baseline vs Model D Proposed Adaptive across:
- Clean
- Gaussian Blur (Severity 1, 2, 4)
- Gaussian Noise (Severity 1, 2)
Computes degradation curves, performance drop delta_metric = metric_clean - metric_degraded,
and paired routing shifts delta_alpha.
"""

import os
import json
import argparse
import torch

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.evaluation.robustness_bench import RobustnessBenchmarkEngine
from datasets.medmnist_loader import get_pneumoniamnist_loaders


def run_robustness_study(args):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[*] Running Controlled Degradation Benchmark on: {device}")
    os.makedirs(args.output_dir, exist_ok=True)

    # 1. Load Data
    _, _, test_loader, info = get_pneumoniamnist_loaders(
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=224,
        num_workers=0
    )
    print(f"[*] Loaded {info['test_samples']} test samples from {info['dataset_name']}")

    dims = tuple(map(int, args.dims.split(",")))
    heads = tuple(map(int, args.heads.split(",")))

    # 2. Load Model A (Baseline)
    print(f"[*] Loading Model A Baseline: {args.baseline_checkpoint}")
    model_a = MedViTV2Baseline(num_classes=info["num_classes"], dims=dims, heads=heads).to(device)
    chk_a = torch.load(args.baseline_checkpoint, map_location=device)
    model_a.load_state_dict(chk_a["model_state_dict"])
    model_a.eval()

    # 3. Load Model D (Proposed Adaptive)
    print(f"[*] Loading Model D Adaptive: {args.adaptive_checkpoint}")
    model_d = MedViTV2Adaptive(num_classes=info["num_classes"], dims=dims, heads=heads, d_deg=16).to(device)
    chk_d = torch.load(args.adaptive_checkpoint, map_location=device)
    model_d.load_state_dict(chk_d["model_state_dict"])
    model_d.eval()

    engine = RobustnessBenchmarkEngine(device=device)

    # Conditions to test
    conditions = [
        ("clean", 0),
        ("gaussian_blur", 1),
        ("gaussian_blur", 2),
        ("gaussian_blur", 4),
        ("gaussian_noise", 1),
        ("gaussian_noise", 2)
    ]

    results_a = {}
    results_d = {}

    print("\n" + "=" * 60)
    print("CONTROLLED DEGRADATION EVALUATION GRID")
    print("=" * 60)

    for deg_type, sev in conditions:
        cond_name = f"{deg_type}_sev_{sev}"
        print(f"\n[*] Evaluating Condition: {cond_name}...", flush=True)

        res_a = engine.evaluate_condition(model_a, test_loader, degradation_type=deg_type, severity=sev, is_adaptive=False)
        res_d = engine.evaluate_condition(model_d, test_loader, degradation_type=deg_type, severity=sev, is_adaptive=True)

        results_a[cond_name] = res_a
        results_d[cond_name] = res_d

        print(f"  Model A -> Acc: {res_a['accuracy']}% | Macro-F1: {res_a['macro_f1']}% | Spec: {res_a['specificity']}% | AUC: {res_a['roc_auc']}%", flush=True)
        print(f"  Model D -> Acc: {res_d['accuracy']}% | Macro-F1: {res_d['macro_f1']}% | Spec: {res_d['specificity']}% | AUC: {res_d['roc_auc']}%", flush=True)
        if "routing_telemetry" in res_d:
            s1 = res_d["routing_telemetry"]["stage_1"]
            s4 = res_d["routing_telemetry"]["stage_4"]
            print(f"  Model D Routing -> S1 alpha: {s1['mean_alpha']} (std={s1['std_alpha']}) | S4 alpha: {s4['mean_alpha']} (std={s4['std_alpha']})", flush=True)

    # Paired Routing Shift Analysis (Clean vs Mod Blur & Clean vs Noise)
    print("\n[*] Computing Paired Routing Shifts (Clean vs Moderate Blur Sev 2)...", flush=True)
    paired_blur_shifts = engine.compute_paired_routing_shifts(model_d, test_loader, degradation_type="gaussian_blur", severity=2)
    
    print("[*] Computing Paired Routing Shifts (Clean vs Mild Noise Sev 1)...", flush=True)
    paired_noise_shifts = engine.compute_paired_routing_shifts(model_d, test_loader, degradation_type="gaussian_noise", severity=1)

    # Compute Performance Drops from Clean
    clean_a = results_a["clean_sev_0"]
    clean_d = results_d["clean_sev_0"]

    comparison_summary = []
    for deg_type, sev in conditions:
        cond_name = f"{deg_type}_sev_{sev}"
        a_curr = results_a[cond_name]
        d_curr = results_d[cond_name]

        drop_a_acc = round(clean_a["accuracy"] - a_curr["accuracy"], 2)
        drop_d_acc = round(clean_d["accuracy"] - d_curr["accuracy"], 2)

        drop_a_f1 = round(clean_a["macro_f1"] - a_curr["macro_f1"], 2)
        drop_d_f1 = round(clean_d["macro_f1"] - d_curr["macro_f1"], 2)

        comparison_summary.append({
            "condition": cond_name,
            "model_a_acc": a_curr["accuracy"],
            "model_d_acc": d_curr["accuracy"],
            "acc_advantage_d": round(d_curr["accuracy"] - a_curr["accuracy"], 2),
            "drop_a_acc": drop_a_acc,
            "drop_d_acc": drop_d_acc,
            "model_a_macro_f1": a_curr["macro_f1"],
            "model_d_macro_f1": d_curr["macro_f1"],
            "f1_advantage_d": round(d_curr["macro_f1"] - a_curr["macro_f1"], 2),
            "drop_a_f1": drop_a_f1,
            "drop_d_f1": drop_d_f1,
            "model_a_specificity": a_curr["specificity"],
            "model_d_specificity": d_curr["specificity"],
            "spec_advantage_d": round(d_curr["specificity"] - a_curr["specificity"], 2),
            "model_a_auc": a_curr["roc_auc"],
            "model_d_auc": d_curr["roc_auc"]
        })

    full_report = {
        "dataset": info["dataset_name"],
        "total_test_samples": info["test_samples"],
        "comparison_summary": comparison_summary,
        "detailed_results_model_a": results_a,
        "detailed_results_model_d": results_d,
        "paired_routing_shifts_blur_sev2": paired_blur_shifts,
        "paired_routing_shifts_noise_sev1": paired_noise_shifts
    }

    out_file = os.path.join(args.output_dir, "robustness_benchmark_results.json")
    with open(out_file, "w") as f:
        json.dump(full_report, f, indent=2)
    print(f"\n[*] Full robustness report saved to: {out_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Robustness & Degradation Benchmark")
    parser.add_argument("--baseline_checkpoint", type=str, default="checkpoints/medvitv2_baseline_pneumoniamnist_best.pth")
    parser.add_argument("--adaptive_checkpoint", type=str, default="checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth")
    parser.add_argument("--data_dir", type=str, default="./data")
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--dims", type=str, default="32,64,128,256")
    parser.add_argument("--heads", type=str, default="2,2,4,8")
    parser.add_argument("--output_dir", type=str, default="experiments/phase2/robustness")
    args = parser.parse_args()
    run_robustness_study(args)
