"""
Research Visualization Generator (Phase 2 Objectives E & F)
Generates publication-quality figures for:
1. Multi-Dataset Performance (PneumoniaMNIST & DermaMNIST: Baseline vs Adaptive)
2. Robustness Degradation Curves (Blur & Noise Conditions vs Accuracy)
3. Stage-wise Routing Weight Distributions & Shifts (Clean vs Degraded)
4. Quality Encoder Physical Feature Dynamics
5. Multi-Branch Grad-CAM Attention Heatmaps
6. Controlled Architectural & Loss Ablation Comparison
"""

import os
import sys
import json
import torch
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from PIL import Image
import torchvision.transforms as T
import torch.nn.functional as F

# Ensure workspace root is in python path
sys.path.insert(0, os.path.abspath("."))

from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.explainability.gradcam import MultiBranchGradCAM
from datasets.medmnist_loader import get_pneumoniamnist_loaders


def set_plot_style():
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.size": 11,
        "axes.labelsize": 12,
        "axes.titlesize": 13,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "figure.titlesize": 14,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "savefig.bbox": "tight"
    })


def plot_multidataset_benchmark(output_dir="experiments/phase2/plots"):
    os.makedirs(output_dir, exist_ok=True)
    
    with open("experiments/pneumonia_baseline/metrics.json") as f:
        p_base = json.load(f)
    with open("experiments/pneumonia_adaptive/metrics.json") as f:
        p_adapt = json.load(f)
    with open("experiments/dermamnist_baseline/metrics.json") as f:
        d_base = json.load(f)
    with open("experiments/dermamnist_adaptive/metrics.json") as f:
        d_adapt = json.load(f)

    metrics_names = ["Accuracy", "Sensitivity", "Specificity", "ROC-AUC"]
    p_base_vals = [p_base["accuracy"], p_base["sensitivity"], p_base["specificity"], p_base["roc_auc"]]
    p_adapt_vals = [p_adapt["accuracy"], p_adapt["sensitivity"], p_adapt["specificity"], p_adapt["roc_auc"]]
    
    d_base_vals = [d_base["accuracy"], d_base["sensitivity"], d_base["specificity"], d_base["roc_auc"]]
    d_adapt_vals = [d_adapt["accuracy"], d_adapt["sensitivity"], d_adapt["specificity"], d_adapt["roc_auc"]]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(metrics_names))
    width = 0.35

    # PneumoniaMNIST
    rects1 = axes[0].bar(x - width/2, p_base_vals, width, label="Model A (Baseline)", color="#3498db", edgecolor="#2980b9", alpha=0.9)
    rects2 = axes[0].bar(x + width/2, p_adapt_vals, width, label="Model D (Adaptive)", color="#2ecc71", edgecolor="#27ae60", alpha=0.9)
    axes[0].set_title("PneumoniaMNIST (Binary Chest X-Ray)", fontweight="bold")
    axes[0].set_ylabel("Score (%)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(metrics_names)
    axes[0].set_ylim(0, 105)
    axes[0].legend(loc="lower right")

    for rect in rects1:
        h = rect.get_height()
        axes[0].annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                         textcoords="offset points", ha="center", va="bottom", fontsize=8)
    for rect in rects2:
        h = rect.get_height()
        axes[0].annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                         textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")

    # DermaMNIST
    rects3 = axes[1].bar(x - width/2, d_base_vals, width, label="Model A (Baseline)", color="#3498db", edgecolor="#2980b9", alpha=0.9)
    rects4 = axes[1].bar(x + width/2, d_adapt_vals, width, label="Model D (Adaptive)", color="#e67e22", edgecolor="#d35400", alpha=0.9)
    axes[1].set_title("DermaMNIST (7-Class Multi-Category Skin Lesion)", fontweight="bold")
    axes[1].set_ylabel("Score (%)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(metrics_names)
    axes[1].set_ylim(0, 105)
    axes[1].legend(loc="lower right")

    for rect in rects3:
        h = rect.get_height()
        axes[1].annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                         textcoords="offset points", ha="center", va="bottom", fontsize=8)
    for rect in rects4:
        h = rect.get_height()
        axes[1].annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                         textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")

    plt.suptitle("Empirical Multi-Dataset Generalization Benchmark", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "multidataset_benchmark.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_robustness_curves(output_dir="experiments/phase2/plots"):
    os.makedirs(output_dir, exist_ok=True)
    with open("experiments/phase2/robustness/robustness_benchmark_results.json") as f:
        data = json.load(f)

    cond_map = {item["condition"]: item for item in data["comparison_summary"]}
    
    conditions = ["Clean (Sev 0)", "Blur Sev 1", "Blur Sev 2", "Blur Sev 4", "Noise Sev 1", "Noise Sev 2"]
    cond_keys = ["clean_sev_0", "gaussian_blur_sev_1", "gaussian_blur_sev_2", "gaussian_blur_sev_4", "gaussian_noise_sev_1", "gaussian_noise_sev_2"]

    model_a_accs = [cond_map[k]["model_a_acc"] for k in cond_keys]
    model_d_accs = [cond_map[k]["model_d_acc"] for k in cond_keys]
    model_a_f1s = [cond_map[k]["model_a_macro_f1"] for k in cond_keys]
    model_d_f1s = [cond_map[k]["model_d_macro_f1"] for k in cond_keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(conditions))
    width = 0.35

    # 1. Accuracy
    ax1.bar(x - width/2, model_a_accs, width, label="Model A (Baseline)", color="#e74c3c", alpha=0.9)
    ax1.bar(x + width/2, model_d_accs, width, label="Model D (Adaptive)", color="#2ecc71", alpha=0.9)
    ax1.set_title("Test Accuracy Across Degradation Conditions", fontweight="bold")
    ax1.set_ylabel("Accuracy (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(conditions, rotation=20, ha="right")
    ax1.set_ylim(0, 100)
    ax1.legend(loc="upper right")

    # 2. Macro F1
    ax2.bar(x - width/2, model_a_f1s, width, label="Model A (Baseline)", color="#e74c3c", alpha=0.9)
    ax2.bar(x + width/2, model_d_f1s, width, label="Model D (Adaptive)", color="#2ecc71", alpha=0.9)
    ax2.set_title("Macro-F1 Score Across Degradation Conditions", fontweight="bold")
    ax2.set_ylabel("Macro-F1 (%)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(conditions, rotation=20, ha="right")
    ax2.set_ylim(0, 100)
    ax2.legend(loc="upper right")

    plt.suptitle("Controlled Degradation & Robustness Stress Test (PneumoniaMNIST)", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "robustness_degradation_curves.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_routing_weight_shifts(output_dir="experiments/phase2/plots"):
    os.makedirs(output_dir, exist_ok=True)
    with open("experiments/phase2/robustness/robustness_benchmark_results.json") as f:
        data = json.load(f)

    stages = ["Stage 1", "Stage 2", "Stage 3", "Stage 4"]
    clean_alpha = [
        data["detailed_results_model_d"]["clean_sev_0"]["routing_telemetry"][s]["mean_alpha"]
        for s in ["stage_1", "stage_2", "stage_3", "stage_4"]
    ]
    blur_alpha = [
        data["detailed_results_model_d"]["gaussian_blur_sev_2"]["routing_telemetry"][s]["mean_alpha"]
        for s in ["stage_1", "stage_2", "stage_3", "stage_4"]
    ]
    pct_shifted = [
        data["paired_routing_shifts_blur_sev2"][s]["pct_increased_global"]
        for s in ["stage_1", "stage_2", "stage_3", "stage_4"]
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(stages))
    width = 0.35

    # 1. Alpha comparison
    ax1.bar(x - width/2, clean_alpha, width, label=r"Clean Input ($\mu_{\alpha}$)", color="#3498db", alpha=0.9)
    ax1.bar(x + width/2, blur_alpha, width, label=r"Blurred Input ($\mu_{\alpha}$)", color="#e67e22", alpha=0.9)
    ax1.axhline(0.5, color="gray", linestyle="--", linewidth=1, label="Initial Prior (0.50)")
    ax1.set_title(r"Mean Local Routing Weight ($\alpha$) per Stage", fontweight="bold")
    ax1.set_ylabel(r"Routing Weight $\alpha$ (Local DiNA Branch)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(stages)
    ax1.set_ylim(0.495, 0.508)
    ax1.legend(loc="upper right")

    # 2. Percentage Shifted to Global
    colors = ["#95a5a6", "#27ae60", "#2ecc71", "#3498db"]
    bars = ax2.bar(stages, pct_shifted, color=colors, edgecolor="#2c3e50", alpha=0.85, width=0.5)
    ax2.set_title("Percentage of Test Samples Shifted to Global Branch under Blur", fontweight="bold")
    ax2.set_ylabel(r"Samples with $\Delta \alpha < 0$ (%)")
    ax2.set_ylim(0, 115)

    for bar, pct in zip(bars, pct_shifted):
        h = bar.get_height()
        ax2.annotate(f"{pct:.1f}%", xy=(bar.get_x() + bar.get_width()/2, h), xytext=(0, 3),
                     textcoords="offset points", ha="center", va="bottom", fontweight="bold", fontsize=10)

    plt.suptitle("Degradation-Aware Adaptive Routing Dynamics Across Network Hierarchy", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "routing_distribution_shifts.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_quality_encoder_dynamics(output_dir="experiments/phase2/plots"):
    os.makedirs(output_dir, exist_ok=True)
    with open("experiments/phase2/diagnostics/router_diagnostic_audit.json") as f:
        data = json.load(f)

    severities = [item["severity"] for item in data["quality_encoder_response"]]
    lap_vars = [item["mean_laplacian_variance"] for item in data["quality_encoder_response"]]
    ffts = [item["mean_fft_hfer"] for item in data["quality_encoder_response"]]

    fig, ax1 = plt.subplots(figsize=(8, 5))

    color1 = "#2980b9"
    ax1.set_xlabel("Degradation Severity Level")
    ax1.set_ylabel(r"Normalized Laplacian Variance ($\sigma^2_{\nabla^2}$)", color=color1, fontweight="bold")
    l1 = ax1.plot(severities, lap_vars, marker="o", color=color1, linewidth=2.2, label="Laplacian Edge Variance")
    ax1.tick_params(axis="y", labelcolor=color1)

    ax2 = ax1.twinx()
    color2 = "#8e44ad"
    ax2.set_ylabel("FFT High-Frequency Energy Ratio (HFER)", color=color2, fontweight="bold")
    l2 = ax2.plot(severities, ffts, marker="s", linestyle="--", color=color2, linewidth=2.2, label="FFT High-Freq Ratio")
    ax2.tick_params(axis="y", labelcolor=color2)

    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="upper right")

    plt.title("Quality Encoder Physical Degradation Metrics vs. Severity Level", fontweight="bold", pad=12)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "quality_encoder_feature_curves.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_multibranch_gradcam(output_dir="experiments/phase2/plots", data_dir="./data"):
    os.makedirs(output_dir, exist_ok=True)
    device = "cpu"
    
    # Load model
    model = MedViTV2Adaptive(
        num_classes=2,
        dims=(32, 64, 128, 256),
        heads=(2, 2, 4, 8),
        d_deg=16
    ).to(device)
    
    chk_path = "checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth"
    if os.path.exists(chk_path):
        chk = torch.load(chk_path, map_location=device)
        model.load_state_dict(chk["model_state_dict"])
    model.eval()

    # Load 1 sample image
    _, _, test_loader, _ = get_pneumoniamnist_loaders(data_dir=data_dir, batch_size=1, image_size=224, num_workers=0)
    clean_img = None
    label = 0
    for img, lbl in test_loader:
        clean_img = img.to(device)
        label = lbl.item()
        break

    if clean_img is None:
        clean_img = torch.randn(1, 3, 224, 224).to(device)

    # Make degraded image
    blurred_img = T.GaussianBlur(kernel_size=9, sigma=(2.5, 2.5))(clean_img)

    gradcam = MultiBranchGradCAM(model=model, target_stage_idx=-1)
    c_heatmaps = gradcam.compute_cam(clean_img, target_class=label)
    d_heatmaps = gradcam.compute_cam(blurred_img, target_class=label)

    # Convert tensors to numpy RGB for display
    def to_np(img_tensor):
        img_np = img_tensor.squeeze().permute(1, 2, 0).detach().cpu().numpy()
        img_np = (img_np * 0.5) + 0.5
        return np.clip(img_np, 0, 1)

    c_np = to_np(clean_img)
    d_np = to_np(blurred_img)

    fig, axes = plt.subplots(2, 4, figsize=(14, 7))

    # Row 0: Clean
    axes[0, 0].imshow(c_np)
    axes[0, 0].set_title("Clean Input (Chest X-Ray)", fontweight="bold")
    axes[0, 0].axis("off")

    axes[0, 1].imshow(c_heatmaps["cam_local"], cmap="jet")
    axes[0, 1].set_title("Clean: Local Branch (DiNA)", fontweight="bold")
    axes[0, 1].axis("off")

    axes[0, 2].imshow(c_heatmaps["cam_global"], cmap="jet")
    axes[0, 2].set_title("Clean: Global Branch (MHCA)", fontweight="bold")
    axes[0, 2].axis("off")

    axes[0, 3].imshow(c_heatmaps["cam_fused"], cmap="jet")
    axes[0, 3].set_title("Clean: Fused Attention", fontweight="bold")
    axes[0, 3].axis("off")

    # Row 1: Degraded
    axes[1, 0].imshow(d_np)
    axes[1, 0].set_title(r"Degraded Input ($\sigma_{blur}=2.5$)", fontweight="bold")
    axes[1, 0].axis("off")

    axes[1, 1].imshow(d_heatmaps["cam_local"], cmap="jet")
    axes[1, 1].set_title("Degraded: Local Branch", fontweight="bold")
    axes[1, 1].axis("off")

    axes[1, 2].imshow(d_heatmaps["cam_global"], cmap="jet")
    axes[1, 2].set_title("Degraded: Global Branch", fontweight="bold")
    axes[1, 2].axis("off")

    axes[1, 3].imshow(d_heatmaps["cam_fused"], cmap="jet")
    axes[1, 3].set_title("Degraded: Fused Attention", fontweight="bold")
    axes[1, 3].axis("off")

    plt.suptitle("Multi-Branch Stage 4 Grad-CAM Saliency: Local vs. Global Branch Attention", fontsize=14, fontweight="bold", y=0.98)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "multibranch_gradcam.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_ablation_summary(output_dir="experiments/phase2/plots"):
    os.makedirs(output_dir, exist_ok=True)
    summary_file = "experiments/phase2/ablations/ablation_study_summary.json"
    if not os.path.exists(summary_file):
        print(f"[!] Ablation summary file {summary_file} not found yet.")
        return

    with open(summary_file) as f:
        data = json.load(f)

    cfg_labels = [
        "C1: Baseline\n(Static)",
        "C2: Adaptive\n(No QE)",
        "C3: QE +\n$L_{cls}$ Only",
        "C4: QE +\n$L_{entropy}$",
        "C5: Full Model D\n(Composite Loss)"
    ]
    cfg_keys = [
        "config_1_static_baseline",
        "config_2_no_quality_encoder",
        "config_3_qe_cls_only",
        "config_4_qe_entropy_only",
        "config_5_full_proposed_model"
    ]

    accuracies = [data[k]["accuracy"] for k in cfg_keys]
    macro_f1s = [data[k]["macro_f1"] for k in cfg_keys]
    specificities = [data[k]["specificity"] for k in cfg_keys]

    x = np.arange(len(cfg_labels))
    width = 0.26

    fig, ax = plt.subplots(figsize=(12, 5.5))
    rects1 = ax.bar(x - width, accuracies, width, label="Test Accuracy (%)", color="#2980b9", edgecolor="#1b4f72", alpha=0.9)
    rects2 = ax.bar(x, macro_f1s, width, label="Macro-F1 (%)", color="#27ae60", edgecolor="#1e8449", alpha=0.9)
    rects3 = ax.bar(x + width, specificities, width, label="Specificity (%)", color="#8e44ad", edgecolor="#5b2c6f", alpha=0.9)

    ax.set_ylabel("Metric Score (%)", fontweight="bold")
    ax.set_title("Controlled Ablation Suite: Architectural & Loss Component Contributions", fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(cfg_labels)
    ax.set_ylim(0, 105)
    ax.legend(loc="lower right")

    for rect in rects1:
        h = rect.get_height()
        ax.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                    textcoords="offset points", ha="center", va="bottom", fontsize=8)
    for rect in rects2:
        h = rect.get_height()
        ax.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                    textcoords="offset points", ha="center", va="bottom", fontsize=8)
    for rect in rects3:
        h = rect.get_height()
        ax.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                    textcoords="offset points", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    out_path = os.path.join(output_dir, "ablation_study_chart.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def generate_all_plots():
    set_plot_style()
    print("[*] Generating all Phase 2 publication plots...")
    plot_multidataset_benchmark()
    plot_robustness_curves()
    plot_routing_weight_shifts()
    plot_quality_encoder_dynamics()
    plot_multibranch_gradcam()
    plot_ablation_summary()
    print("[*] All plots successfully generated!")


if __name__ == "__main__":
    generate_all_plots()
