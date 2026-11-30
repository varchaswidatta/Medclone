"""
Final Veterinary Validation Experiment Runner
Evaluates Model A (Baseline) and Model D (Adaptive) on Canine Thoracic Radiography.
Strictly domain-agnostic: no species/domain metadata passed to the models.
"""

import os
import sys
import json
import csv
import time
import argparse
import numpy as np
import torch
import torch.nn as nn
import torchvision.transforms as T
import matplotlib.pyplot as plt
import seaborn as sns

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.trainer.engine import MedViTTrainer
from ml_core.evaluation.evaluator import ModelEvaluator
from ml_core.router.quality_encoder import DegradationQualityEncoder
from ml_core.explainability.gradcam import MultiBranchGradCAM
from datasets.veterinary_loader import get_veterinary_loaders


def evaluate_veterinary_robustness_shifts(model_d, test_loader, device="cpu", max_samples=199):
    """
    Evaluates clean vs. degraded paired routing shifts and quality metrics on veterinary test set.
    """
    model_d.eval()
    blur_tf = T.GaussianBlur(kernel_size=11, sigma=(2.0, 2.0))
    qe = DegradationQualityEncoder(in_channels=3, d_deg=16).to(device)

    clean_alphas = {f"stage_{i+1}": [] for i in range(4)}
    deg_alphas = {f"stage_{i+1}": [] for i in range(4)}

    clean_lap_vars, deg_lap_vars = [], []
    clean_hfers, deg_hfers = [], []

    count = 0
    with torch.no_grad():
        for batch in test_loader:
            if count >= max_samples:
                break
            if len(batch) == 3:
                images, _, _ = batch
            else:
                images, _ = batch

            images = images.to(device)
            B = images.shape[0]
            images_deg = blur_tf(images)

            # Measure physical metrics
            _, m_clean = qe(images)
            _, m_deg = qe(images_deg)

            c_lap = m_clean["laplacian_variance"]
            d_lap = m_deg["laplacian_variance"]
            c_hf = m_clean["hfer"]
            d_hf = m_deg["hfer"]

            clean_lap_vars.extend(c_lap if isinstance(c_lap, list) else [c_lap])
            deg_lap_vars.extend(d_lap if isinstance(d_lap, list) else [d_lap])
            clean_hfers.extend(c_hf if isinstance(c_hf, list) else [c_hf])
            deg_hfers.extend(d_hf if isinstance(d_hf, list) else [d_hf])

            out_clean = model_d(images, return_intermediates=True)
            out_deg = model_d(images_deg, return_intermediates=True)

            w_clean = out_clean["routing_weights"].cpu().numpy()  # [B, 4, 2]
            w_deg = out_deg["routing_weights"].cpu().numpy()      # [B, 4, 2]

            for s_idx in range(4):
                clean_alphas[f"stage_{s_idx+1}"].extend(w_clean[:, s_idx, 0].tolist())
                deg_alphas[f"stage_{s_idx+1}"].extend(w_deg[:, s_idx, 0].tolist())

            count += B

    shifts_dict = {
        "dataset": "canine_thoracic_xray",
        "domain": "Veterinary Thoracic Radiography",
        "species": "Canine (Canis lupus familiaris)",
        "quality_metrics": {
            "clean_mean_laplacian_variance": round(float(np.mean(clean_lap_vars)), 6),
            "degraded_mean_laplacian_variance": round(float(np.mean(deg_lap_vars)), 6),
            "clean_mean_fft_hfer": round(float(np.mean(clean_hfers)), 6),
            "degraded_mean_fft_hfer": round(float(np.mean(deg_hfers)), 6)
        },
        "stage_shifts": {}
    }

    for s_idx in range(4):
        k = f"stage_{s_idx+1}"
        c_arr = np.array(clean_alphas[k])
        d_arr = np.array(deg_alphas[k])
        delta = d_arr - c_arr
        pct_global = float(np.mean(delta < 0.0) * 100.0)

        shifts_dict["stage_shifts"][k] = {
            "clean_mean_alpha": round(float(np.mean(c_arr)), 4),
            "degraded_mean_alpha": round(float(np.mean(d_arr)), 4),
            "mean_delta_alpha": float(f"{np.mean(delta):.6g}"),
            "std_delta_alpha": float(f"{np.std(delta):.6g}"),
            "median_delta_alpha": float(f"{np.median(delta):.6g}"),
            "pct_shifted_to_global": round(pct_global, 2),
            "min_delta_alpha": float(f"{np.min(delta):.6g}"),
            "max_delta_alpha": float(f"{np.max(delta):.6g}")
        }

    return shifts_dict


def generate_veterinary_figures(metrics_a, metrics_d, shifts, model_d, test_loader, output_dir, device="cpu"):
    """
    Generates high-resolution 300 DPI publication figures for the veterinary benchmark.
    """
    plots_dir = os.path.join(output_dir, "plots")
    os.makedirs(plots_dir, exist_ok=True)
    sns.set_theme(style="whitegrid", font="sans-serif")
    class_names = ["Normal", "Cardiomegaly", "Microcardia"]

    # 1. Veterinary Confusion Matrices (Model A vs Model D)
    cm_a = np.array(metrics_a["confusion_matrix"])
    cm_d = np.array(metrics_d["confusion_matrix"])
    cm_a_norm = cm_a.astype('float') / (cm_a.sum(axis=1)[:, np.newaxis] + 1e-7)
    cm_d_norm = cm_d.astype('float') / (cm_d.sum(axis=1)[:, np.newaxis] + 1e-7)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5), dpi=300)
    sns.heatmap(cm_a_norm, annot=True, fmt=".2%", cmap="Blues", ax=axes[0],
                xticklabels=class_names, yticklabels=class_names, cbar=False)
    axes[0].set_title(f"Model A (Baseline)\nAccuracy: {metrics_a['accuracy']:.2f}% | Macro-F1: {metrics_a['macro_f1']:.2f}%", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("True Canine Pathology", fontsize=10)
    axes[0].set_xlabel("Predicted Class", fontsize=10)

    sns.heatmap(cm_d_norm, annot=True, fmt=".2%", cmap="Greens", ax=axes[1],
                xticklabels=class_names, yticklabels=class_names, cbar=False)
    axes[1].set_title(f"Model D (Proposed Adaptive)\nAccuracy: {metrics_d['accuracy']:.2f}% | Macro-F1: {metrics_d['macro_f1']:.2f}%", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("True Canine Pathology", fontsize=10)
    axes[1].set_xlabel("Predicted Class", fontsize=10)

    plt.suptitle("Canine Thoracic Radiography: Diagnostic Confusion Matrix Comparison", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, "veterinary_confusion_matrices.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # 2. Per-Class F1 Score Comparison
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)
    x = np.arange(len(class_names))
    width = 0.35

    f1_a = [metrics_a["per_class_f1"][f"class_{i}"] for i in range(len(class_names))]
    f1_d = [metrics_d["per_class_f1"][f"class_{i}"] for i in range(len(class_names))]

    rects1 = ax.bar(x - width/2, f1_a, width, label='Model A (Baseline)', color='#4A90E2', alpha=0.9)
    rects2 = ax.bar(x + width/2, f1_d, width, label='Model D (Adaptive)', color='#2ECC71', alpha=0.9)

    ax.set_ylabel('F1 Score (%)', fontsize=11, fontweight="bold")
    ax.set_title('Per-Class Diagnostic Performance on Canine Thoracic Radiographs', fontsize=12, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(class_names, fontsize=10)
    ax.legend(loc='upper right')
    ax.set_ylim(0, 100)

    for rect in rects1:
        h = rect.get_height()
        ax.annotate(f'{h:.1f}%', xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=9)
    for rect in rects2:
        h = rect.get_height()
        ax.annotate(f'{h:.1f}%', xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=9, fontweight="bold")

    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, "veterinary_per_class_f1.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # 3. Clean vs. Degraded Routing Shift Distribution across Stages
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)
    stages = ["Stage 1", "Stage 2", "Stage 3", "Stage 4"]
    pct_global = [shifts["stage_shifts"][f"stage_{i+1}"]["pct_shifted_to_global"] for i in range(4)]
    mean_shifts = [shifts["stage_shifts"][f"stage_{i+1}"]["mean_delta_alpha"] * 1e5 for i in range(4)]

    bars = ax.bar(stages, pct_global, color=['#E67E22', '#E74C3C', '#9B59B6', '#3498DB'], alpha=0.85, width=0.5)
    ax.axhline(50.0, color='gray', linestyle='--', label='Neutral Shift Baseline (50%)')
    ax.set_ylabel('% of Samples Shifted Towards Global Context (β ↑)', fontsize=10, fontweight="bold")
    ax.set_title('Veterinary Degradation Response: Directional Routing Shifts under Physical Blur', fontsize=11, fontweight="bold")
    ax.set_ylim(0, 100)

    for bar, pct in zip(bars, pct_global):
        ax.annotate(f'{pct:.1f}%',
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=9, fontweight="bold")

    ax.legend(loc='upper right')
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, "veterinary_routing_shifts.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # 4. Multi-Branch Grad-CAM for Representative Veterinary Sample
    try:
        gradcam = MultiBranchGradCAM(model=model_d, target_stage_idx=-1)
        sample_batch = next(iter(test_loader))
        if len(sample_batch) == 3:
            s_img, _, s_lbl = sample_batch
        else:
            s_img, s_lbl = sample_batch

        x_single = s_img[0:1].to(device)
        target_cls = int(s_lbl[0])
        cam_dict = gradcam.compute_cam(x_single, target_class=target_cls)

        fig, axes = plt.subplots(1, 4, figsize=(16, 4), dpi=300)
        
        # Denormalize image for display
        img_np = x_single[0].permute(1, 2, 0).cpu().numpy()
        img_np = (img_np * np.array([0.229, 0.224, 0.225])) + np.array([0.485, 0.456, 0.406])
        img_np = np.clip(img_np, 0.0, 1.0)

        axes[0].imshow(img_np)
        axes[0].set_title(f"Canine Radiograph\nTrue: {class_names[target_cls]}", fontsize=10, fontweight="bold")
        axes[0].axis("off")

        axes[1].imshow(img_np)
        axes[1].imshow(cam_dict["cam_local"], cmap="jet", alpha=0.5)
        axes[1].set_title(f"Local CAM (DiNA)\nFocal Rib/Cardia Edges", fontsize=10)
        axes[1].axis("off")

        axes[2].imshow(img_np)
        axes[2].imshow(cam_dict["cam_global"], cmap="jet", alpha=0.5)
        axes[2].set_title(f"Global CAM (KAN/MHCA)\nThorax Cavity Context", fontsize=10)
        axes[2].axis("off")

        axes[3].imshow(img_np)
        axes[3].imshow(cam_dict["cam_fused"], cmap="jet", alpha=0.5)
        axes[3].set_title(f"Adaptive CAM (Fused)\nWeighted Salience", fontsize=10, fontweight="bold")
        axes[3].axis("off")

        plt.suptitle("Multi-Branch Explainability on Veterinary Radiograph", fontsize=12, fontweight="bold", y=1.02)
        plt.tight_layout()
        plt.savefig(os.path.join(plots_dir, "veterinary_gradcam_stage4.png"), dpi=300, bbox_inches="tight")
        plt.close()
        print(f"[*] Saved veterinary Grad-CAM figure to: {plots_dir}/veterinary_gradcam_stage4.png")
    except Exception as e:
        print(f"[*] Grad-CAM generation warning: {e}")

    print(f"[*] All publication plots saved to: {plots_dir}")


def run_veterinary_experiment(args):
    print("=" * 75, flush=True)
    print("[*] LAUNCHING FINAL VETERINARY VALIDATION EXTENSION", flush=True)
    print("=" * 75, flush=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[*] Device: {device} | Seed: {args.seed} | Batch Size: {args.batch_size}", flush=True)

    ckpt_dir = os.path.join(args.checkpoint_dir, "veterinary")
    output_dir = args.output_dir
    os.makedirs(ckpt_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    # 1. Load Data
    train_loader_single, val_loader, test_loader, info = get_veterinary_loaders(
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=224,
        augment=True,
        return_degraded=False,
        seed=args.seed
    )

    train_loader_twin, _, _, _ = get_veterinary_loaders(
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=224,
        augment=True,
        return_degraded=True,
        seed=args.seed
    )

    print(f"[*] Veterinary Benchmark: {info['dataset_name']}")
    print(f"[*] Domain: {info['domain']} | Species: {info['species']}")
    print(f"[*] Task: {info['task']} (3-Class: Normal, Cardiomegaly, Microcardia)")
    print(f"[*] Samples: Train={info['train_samples']}, Val={info['val_samples']}, Test={info['test_samples']}")

    dims = tuple(map(int, args.dims.split(",")))
    heads = tuple(map(int, args.heads.split(",")))

    # -------------------------------------------------------------
    # 2. Train & Evaluate Model A Baseline
    # -------------------------------------------------------------
    ckpt_a_path = os.path.join(ckpt_dir, "medvitv2_baseline_canine_best.pth")
    metrics_a_path = os.path.join(output_dir, "metrics_baseline.json")

    model_a = MedViTV2Baseline(
        num_classes=3,
        dims=dims,
        heads=heads
    ).to(device)

    print("\n---> Training Model A (Baseline MedViTV2) on Canine Thoracic Radiography...", flush=True)
    t0_base = time.time()
    trainer_a = MedViTTrainer(
        model=model_a,
        is_adaptive=False,
        is_multilabel=False,
        lr=args.lr,
        weight_decay=args.weight_decay,
        epochs=args.epochs,
        label_smoothing=0.1,
        device=device,
        checkpoint_dir=ckpt_dir,
        experiment_dir=os.path.join(output_dir, "baseline"),
        experiment_name="medvitv2_baseline_canine",
        config={"dataset": "canine_thoracic_xray", "model": "Model A Baseline", "num_classes": 3}
    )

    best_ckpt_a, history_a = trainer_a.train(
        train_loader=train_loader_single,
        val_loader=val_loader,
        max_train_batches=args.max_train_batches,
        max_val_batches=args.max_val_batches
    )
    t_train_a = round(time.time() - t0_base, 1)

    chk_a = torch.load(best_ckpt_a, map_location=device)
    model_a.load_state_dict(chk_a["model_state_dict"])
    evaluator_a = ModelEvaluator(model_a, device=device)
    
    t0_eval_a = time.time()
    metrics_a = evaluator_a.evaluate(test_loader, is_adaptive=False, is_multilabel=False)
    t_eval_a = round(time.time() - t0_eval_a, 1)
    metrics_a["train_time_sec"] = t_train_a
    metrics_a["eval_time_sec"] = t_eval_a
    metrics_a["checkpoint_path"] = best_ckpt_a
    metrics_a["total_parameters"] = sum(p.numel() for p in model_a.parameters())

    with open(metrics_a_path, "w") as f:
        json.dump(metrics_a, f, indent=2)

    print(f"[*] Model A Baseline: Acc = {metrics_a['accuracy']:.2f}% | Macro-F1 = {metrics_a['macro_f1']:.2f}% | ROC-AUC = {metrics_a['roc_auc']:.2f}%")

    # -------------------------------------------------------------
    # 3. Train & Evaluate Model D Proposed Adaptive
    # -------------------------------------------------------------
    ckpt_d_path = os.path.join(ckpt_dir, "medvitv2_adaptive_canine_best.pth")
    metrics_d_path = os.path.join(output_dir, "metrics_adaptive.json")

    model_d = MedViTV2Adaptive(
        num_classes=3,
        dims=dims,
        heads=heads,
        d_deg=16
    ).to(device)

    print("\n---> Training Model D (Adaptive MedViTV2) on Canine Thoracic Radiography...", flush=True)
    t0_adapt = time.time()
    trainer_d = MedViTTrainer(
        model=model_d,
        is_adaptive=True,
        is_multilabel=False,
        lambda_entropy=0.01,
        lambda_consistency=0.1,
        lr=args.lr,
        weight_decay=args.weight_decay,
        epochs=args.epochs,
        label_smoothing=0.1,
        device=device,
        checkpoint_dir=ckpt_dir,
        experiment_dir=os.path.join(output_dir, "adaptive"),
        experiment_name="medvitv2_adaptive_canine",
        config={"dataset": "canine_thoracic_xray", "model": "Model D Adaptive", "num_classes": 3}
    )

    best_ckpt_d, history_d = trainer_d.train(
        train_loader=train_loader_twin,
        val_loader=val_loader,
        max_train_batches=args.max_train_batches,
        max_val_batches=args.max_val_batches
    )
    t_train_d = round(time.time() - t0_adapt, 1)

    chk_d = torch.load(best_ckpt_d, map_location=device)
    model_d.load_state_dict(chk_d["model_state_dict"])
    evaluator_d = ModelEvaluator(model_d, device=device)
    
    t0_eval_d = time.time()
    metrics_d = evaluator_d.evaluate(test_loader, is_adaptive=True, is_multilabel=False)
    t_eval_d = round(time.time() - t0_eval_d, 1)
    metrics_d["train_time_sec"] = t_train_d
    metrics_d["eval_time_sec"] = t_eval_d
    metrics_d["checkpoint_path"] = best_ckpt_d
    metrics_d["total_parameters"] = sum(p.numel() for p in model_d.parameters())

    with open(metrics_d_path, "w") as f:
        json.dump(metrics_d, f, indent=2)

    with open(os.path.join(output_dir, "veterinary_router_telemetry.json"), "w") as f:
        json.dump(metrics_d.get("router_telemetry", {}), f, indent=2)

    print(f"[*] Model D Adaptive: Acc = {metrics_d['accuracy']:.2f}% | Macro-F1 = {metrics_d['macro_f1']:.2f}% | ROC-AUC = {metrics_d['roc_auc']:.2f}%")

    # -------------------------------------------------------------
    # 4. Clean vs Degraded Robustness & Routing Shifts
    # -------------------------------------------------------------
    print("\n---> Evaluating Clean vs. Degraded Robustness Shifts on Veterinary Data...", flush=True)
    shifts = evaluate_veterinary_robustness_shifts(model_d, test_loader, device=device)
    with open(os.path.join(output_dir, "veterinary_robustness.json"), "w") as f:
        json.dump(shifts, f, indent=2)

    # -------------------------------------------------------------
    # 5. Consolidated Summary & Figures
    # -------------------------------------------------------------
    delta_acc = round(metrics_d["accuracy"] - metrics_a["accuracy"], 2)
    delta_f1 = round(metrics_d["macro_f1"] - metrics_a["macro_f1"], 2)
    delta_auc = round(metrics_d["roc_auc"] - metrics_a["roc_auc"], 2)
    delta_sens = round(metrics_d["sensitivity"] - metrics_a["sensitivity"], 2)

    results_summary = {
        "dataset": "canine_thoracic_xray",
        "domain": "Veterinary Thoracic Radiography",
        "species": "Canine (Canis lupus familiaris)",
        "task": "3-class classification",
        "classes": {0: "Normal", 1: "Cardiomegaly", 2: "Microcardia"},
        "samples_train": info["train_samples"],
        "samples_val": info["val_samples"],
        "samples_test": info["test_samples"],
        "model_a_baseline": {
            "accuracy": metrics_a["accuracy"],
            "macro_f1": metrics_a["macro_f1"],
            "roc_auc": metrics_a["roc_auc"],
            "sensitivity": metrics_a["sensitivity"],
            "parameters": metrics_a["total_parameters"],
            "per_class_f1": metrics_a["per_class_f1"],
            "confusion_matrix": metrics_a["confusion_matrix"]
        },
        "model_d_adaptive": {
            "accuracy": metrics_d["accuracy"],
            "macro_f1": metrics_d["macro_f1"],
            "roc_auc": metrics_d["roc_auc"],
            "sensitivity": metrics_d["sensitivity"],
            "parameters": metrics_d["total_parameters"],
            "per_class_f1": metrics_d["per_class_f1"],
            "confusion_matrix": metrics_d["confusion_matrix"],
            "router_telemetry": metrics_d.get("router_telemetry", {})
        },
        "improvements": {
            "delta_accuracy": delta_acc,
            "delta_macro_f1": delta_f1,
            "delta_roc_auc": delta_auc,
            "delta_sensitivity": delta_sens,
            "parameter_overhead_pct": round(((metrics_d["total_parameters"] - metrics_a["total_parameters"]) / metrics_a["total_parameters"]) * 100, 2)
        }
    }

    with open(os.path.join(output_dir, "veterinary_results.json"), "w") as f:
        json.dump(results_summary, f, indent=2)

    with open(os.path.join(output_dir, "veterinary_results.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Metric", "Model A Baseline", "Model D Adaptive", "Delta Improvement"])
        writer.writerow(["Accuracy (%)", metrics_a["accuracy"], metrics_d["accuracy"], f"{delta_acc:+.2f}%"])
        writer.writerow(["Macro-F1 (%)", metrics_a["macro_f1"], metrics_d["macro_f1"], f"{delta_f1:+.2f}%"])
        writer.writerow(["ROC-AUC (%)", metrics_a["roc_auc"], metrics_d["roc_auc"], f"{delta_auc:+.2f}%"])
        writer.writerow(["Sensitivity (%)", metrics_a["sensitivity"], metrics_d["sensitivity"], f"{delta_sens:+.2f}%"])
        writer.writerow(["Parameters", metrics_a["total_parameters"], metrics_d["total_parameters"], f"+{results_summary['improvements']['parameter_overhead_pct']:.2f}%"])

    generate_veterinary_figures(metrics_a, metrics_d, shifts, model_d, test_loader, output_dir, device=device)

    print("\n" + "=" * 75)
    print(f"[*] FINAL VETERINARY VALIDATION RESULTS SUMMARY:")
    print(f"    Model A (Baseline): Accuracy = {metrics_a['accuracy']:.2f}% | Macro-F1 = {metrics_a['macro_f1']:.2f}% | ROC-AUC = {metrics_a['roc_auc']:.2f}%")
    print(f"    Model D (Adaptive): Accuracy = {metrics_d['accuracy']:.2f}% | Macro-F1 = {metrics_d['macro_f1']:.2f}% | ROC-AUC = {metrics_d['roc_auc']:.2f}%")
    print(f"    Improvement:        Delta Acc = {delta_acc:+.2f}% | Delta F1 = {delta_f1:+.2f}% | Delta AUC = {delta_auc:+.2f}%")
    print("=" * 75, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Veterinary Medical Image Validation Runner")
    parser.add_argument("--data_dir", type=str, default="data/veterinary")
    parser.add_argument("--checkpoint_dir", type=str, default="./checkpoints")
    parser.add_argument("--output_dir", type=str, default="experiments/veterinary")
    parser.add_argument("--batch_size", type=int, default=8)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--weight_decay", type=float, default=1e-2)
    parser.add_argument("--dims", type=str, default="32,64,128,256")
    parser.add_argument("--heads", type=str, default="2,2,4,8")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max_train_batches", type=int, default=25)
    parser.add_argument("--max_val_batches", type=int, default=15)
    args = parser.parse_args()

    run_veterinary_experiment(args)
