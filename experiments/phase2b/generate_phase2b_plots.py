"""
Publication Plot Generator for Phase 2B: Extended Heterogeneous Generalization
Generates publication-quality figures for:
1. Cross-Dataset Performance (5 datasets: Pneumonia, Derma, Chest, Retina, Path)
2. Stage-wise Routing Distributions across Heterogeneous Domains
3. Clean vs Degraded Routing Shifts (Delta alpha)
4. RetinaMNIST 5x5 Confusion Matrix
5. PathMNIST 9x9 Confusion Matrix
6. ChestMNIST 14-Label ROC-AUC Breakdown
"""

import os
import sys
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns

# Ensure workspace root in path
sys.path.insert(0, os.path.abspath("."))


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


def plot_5dataset_summary(output_dir="experiments/phase2b/plots"):
    os.makedirs(output_dir, exist_ok=True)
    results_file = "experiments/phase2b/phase2b_results.json"
    if not os.path.exists(results_file):
        print(f"[!] {results_file} not found yet.")
        return

    with open(results_file) as f:
        data = json.load(f)

    d_keys = ["pneumoniamnist", "dermamnist", "chestmnist", "retinamnist", "pathmnist"]
    d_labels = ["PneumoniaMNIST\n(X-Ray binary)", "DermaMNIST\n(Skin 7-class)", "ChestMNIST\n(X-Ray 14-label)", "RetinaMNIST\n(Fundus 5-class)", "PathMNIST\n(Histology 9-class)"]

    model_a_accs = [data[k]["model_a_acc"] for k in d_keys]
    model_d_accs = [data[k]["model_d_acc"] for k in d_keys]
    model_a_f1s = [data[k]["model_a_f1"] for k in d_keys]
    model_d_f1s = [data[k]["model_d_f1"] for k in d_keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5))
    x = np.arange(len(d_keys))
    width = 0.35

    # 1. Accuracy
    rects1 = ax1.bar(x - width/2, model_a_accs, width, label="Model A (Baseline)", color="#3498db", edgecolor="#2980b9", alpha=0.9)
    rects2 = ax1.bar(x + width/2, model_d_accs, width, label="Model D (Adaptive)", color="#2ecc71", edgecolor="#27ae60", alpha=0.9)
    ax1.set_title("Accuracy Across 5 Heterogeneous Medical Domains", fontweight="bold")
    ax1.set_ylabel("Accuracy / Hamming Acc (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(d_labels, fontsize=9)
    ax1.set_ylim(0, 105)
    ax1.legend(loc="lower right")

    for rect in rects1:
        h = rect.get_height()
        ax1.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width()/2, h), xytext=(0, 3),
                     textcoords="offset points", ha="center", va="bottom", fontsize=8)
    for rect in rects2:
        h = rect.get_height()
        ax1.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width()/2, h), xytext=(0, 3),
                     textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")

    # 2. Macro-F1
    rects3 = ax2.bar(x - width/2, model_a_f1s, width, label="Model A (Baseline)", color="#3498db", edgecolor="#2980b9", alpha=0.9)
    rects4 = ax2.bar(x + width/2, model_d_f1s, width, label="Model D (Adaptive)", color="#e67e22", edgecolor="#d35400", alpha=0.9)
    ax2.set_title("Macro-F1 Score Across 5 Heterogeneous Medical Domains", fontweight="bold")
    ax2.set_ylabel("Macro-F1 (%)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(d_labels, fontsize=9)
    ax2.set_ylim(0, 105)
    ax2.legend(loc="lower right")

    for rect in rects3:
        h = rect.get_height()
        ax2.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width()/2, h), xytext=(0, 3),
                     textcoords="offset points", ha="center", va="bottom", fontsize=8)
    for rect in rects4:
        h = rect.get_height()
        ax2.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width()/2, h), xytext=(0, 3),
                     textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")

    plt.suptitle("Phase 2B: Extended Heterogeneous Cross-Dataset Generalization Benchmark", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "phase2b_multidataset_comparison.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_routing_by_dataset(output_dir="experiments/phase2b/plots"):
    os.makedirs(output_dir, exist_ok=True)
    datasets = ["pneumonia_adaptive", "dermamnist_adaptive"]
    d_names = ["Pneumonia", "Derma"]
    
    # Check Phase 2B metrics
    for d in ["chestmnist", "retinamnist", "pathmnist"]:
        m_file = f"experiments/phase2b/{d}/metrics_adaptive.json"
        if os.path.exists(m_file):
            datasets.append(m_file)
            d_names.append(d.capitalize().replace("mnist", ""))

    fig, axes = plt.subplots(1, 4, figsize=(16, 4.5), sharey=True)
    stages = ["stage_1", "stage_2", "stage_3", "stage_4"]

    alphas_by_stage = {s: [] for s in stages}
    loaded_d_names = []

    for d_path, name in zip(datasets, d_names):
        actual_path = d_path if d_path.endswith(".json") else f"experiments/{d_path}/metrics.json"
        if not os.path.exists(actual_path):
            continue
        with open(actual_path) as f:
            data = json.load(f)
        if "routing_telemetry" in data:
            loaded_d_names.append(name)
            for s in stages:
                alphas_by_stage[s].append(data["routing_telemetry"][s]["mean_alpha"])

    x = np.arange(len(loaded_d_names))
    width = 0.55

    for idx, s in enumerate(stages):
        vals = alphas_by_stage[s]
        axes[idx].bar(x, vals, width, color="#2980b9", edgecolor="#1b4f72", alpha=0.85)
        axes[idx].axhline(0.5, color="gray", linestyle="--", linewidth=1, label="Prior (0.50)")
        axes[idx].set_title(f"Stage {idx+1} ($\\alpha$ Local)", fontweight="bold")
        axes[idx].set_xticks(x)
        axes[idx].set_xticklabels(loaded_d_names, rotation=30, ha="right")
        axes[idx].set_ylim(0.495, 0.508)
        if idx == 0:
            axes[idx].set_ylabel(r"Mean Local Weight ($\alpha$)")
            axes[idx].legend(loc="upper right")

    plt.suptitle(r"Naturally Learned Stage Routing Weights ($\alpha$) Across Heterogeneous Domains", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "phase2b_stage_routing_distributions.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_clean_vs_degraded_shifts(output_dir="experiments/phase2b/plots"):
    os.makedirs(output_dir, exist_ok=True)
    datasets = ["chestmnist", "retinamnist", "pathmnist"]
    
    fig, ax = plt.subplots(figsize=(10, 5))
    stages = ["Stage 1", "Stage 2", "Stage 3", "Stage 4"]
    x = np.arange(len(stages))
    width = 0.25

    colors = ["#3498db", "#e67e22", "#9b59b6"]
    plotted = 0

    for idx, d in enumerate(datasets):
        shift_file = f"experiments/phase2b/{d}/robustness_shifts.json"
        if not os.path.exists(shift_file):
            continue
        with open(shift_file) as f:
            data = json.load(f)
        pcts = [data["stage_shifts"][f"stage_{s+1}"]["pct_shifted_to_global"] for s in range(4)]
        ax.bar(x + (plotted - 1) * width, pcts, width, label=f"{d.capitalize()}", color=colors[idx % len(colors)], edgecolor="#2c3e50", alpha=0.85)
        plotted += 1

    ax.set_ylabel(r"Samples Shifted to Global Branch ($\Delta \alpha < 0$) (%)", fontweight="bold")
    ax.set_title("Paired Degradation Shift: Percentage of Samples Moving Toward Global Processing", fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(stages)
    ax.set_ylim(0, 115)
    ax.legend(loc="upper right")

    plt.tight_layout()
    out_path = os.path.join(output_dir, "phase2b_clean_vs_degraded_shifts.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_retinamnist_confusion_matrix(output_dir="experiments/phase2b/plots"):
    os.makedirs(output_dir, exist_ok=True)
    base_file = "experiments/phase2b/retinamnist/metrics_baseline.json"
    adapt_file = "experiments/phase2b/retinamnist/metrics_adaptive.json"
    if not (os.path.exists(base_file) and os.path.exists(adapt_file)):
        return

    with open(base_file) as f:
        m_a = json.load(f)
    with open(adapt_file) as f:
        m_d = json.load(f)

    cm_a = np.array(m_a.get("confusion_matrix", []))
    cm_d = np.array(m_d.get("confusion_matrix", []))
    if cm_a.size == 0 or cm_d.size == 0:
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    labels = ["Grade 0", "Grade 1", "Grade 2", "Grade 3", "Grade 4"]

    sns.heatmap(cm_a, annot=True, fmt="d", cmap="Blues", ax=ax1, xticklabels=labels, yticklabels=labels, cbar=False)
    ax1.set_title("Model A (Baseline) Confusion Matrix", fontweight="bold")
    ax1.set_xlabel("Predicted Label")
    ax1.set_ylabel("True Label")

    sns.heatmap(cm_d, annot=True, fmt="d", cmap="Greens", ax=ax2, xticklabels=labels, yticklabels=labels, cbar=False)
    ax2.set_title("Model D (Adaptive) Confusion Matrix", fontweight="bold")
    ax2.set_xlabel("Predicted Label")
    ax2.set_ylabel("True Label")

    plt.suptitle("RetinaMNIST (5-Class DR Severity) Confusion Matrices", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "phase2b_retinamnist_confusion_matrix.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_pathmnist_confusion_matrix(output_dir="experiments/phase2b/plots"):
    os.makedirs(output_dir, exist_ok=True)
    base_file = "experiments/phase2b/pathmnist/metrics_baseline.json"
    adapt_file = "experiments/phase2b/pathmnist/metrics_adaptive.json"
    if not (os.path.exists(base_file) and os.path.exists(adapt_file)):
        return

    with open(base_file) as f:
        m_a = json.load(f)
    with open(adapt_file) as f:
        m_d = json.load(f)

    cm_a = np.array(m_a.get("confusion_matrix", []))
    cm_d = np.array(m_d.get("confusion_matrix", []))
    if cm_a.size == 0 or cm_d.size == 0:
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    short_labels = [f"C{i}" for i in range(9)]

    sns.heatmap(cm_a, annot=True, fmt="d", cmap="Blues", ax=ax1, xticklabels=short_labels, yticklabels=short_labels, cbar=False)
    ax1.set_title("Model A (Baseline) Confusion Matrix (9 Classes)", fontweight="bold")
    ax1.set_xlabel("Predicted Class")
    ax1.set_ylabel("True Class")

    sns.heatmap(cm_d, annot=True, fmt="d", cmap="Greens", ax=ax2, xticklabels=short_labels, yticklabels=short_labels, cbar=False)
    ax2.set_title("Model D (Adaptive) Confusion Matrix (9 Classes)", fontweight="bold")
    ax2.set_xlabel("Predicted Class")
    ax2.set_ylabel("True Class")

    plt.suptitle("PathMNIST (9-Class Colon Histology) Confusion Matrices", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(output_dir, "phase2b_pathmnist_confusion_matrix.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def plot_chestmnist_label_aucs(output_dir="experiments/phase2b/plots"):
    os.makedirs(output_dir, exist_ok=True)
    base_file = "experiments/phase2b/chestmnist/metrics_baseline.json"
    adapt_file = "experiments/phase2b/chestmnist/metrics_adaptive.json"
    if not (os.path.exists(base_file) and os.path.exists(adapt_file)):
        return

    with open(base_file) as f:
        m_a = json.load(f)
    with open(adapt_file) as f:
        m_d = json.load(f)

    labels = ["atelectasis", "cardiomegaly", "effusion", "infiltration", "mass", "nodule", "pneumonia", "pneumothorax", "consolidation", "edema", "emphysema", "fibrosis", "pleural", "hernia"]
    auc_a = [m_a["per_label_auc"].get(f"label_{i}", 50.0) for i in range(14)]
    auc_d = [m_d["per_label_auc"].get(f"label_{i}", 50.0) for i in range(14)]

    fig, ax = plt.subplots(figsize=(14, 5.5))
    x = np.arange(len(labels))
    width = 0.35

    rects1 = ax.bar(x - width/2, auc_a, width, label=f"Model A Baseline (Macro-AUC: {m_a['macro_auc']}%)", color="#3498db", edgecolor="#2980b9", alpha=0.9)
    rects2 = ax.bar(x + width/2, auc_d, width, label=f"Model D Adaptive (Macro-AUC: {m_d['macro_auc']}%)", color="#2ecc71", edgecolor="#27ae60", alpha=0.9)

    ax.set_ylabel("ROC-AUC Score (%)", fontweight="bold")
    ax.set_title("ChestMNIST: 14-Label Multi-Label ROC-AUC Breakdown (Model A vs. Model D)", fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=9)
    ax.set_ylim(0, 105)
    ax.legend(loc="lower right")

    plt.tight_layout()
    out_path = os.path.join(output_dir, "phase2b_chestmnist_label_aucs.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[*] Saved: {out_path}")


def generate_all_phase2b_plots():
    set_plot_style()
    print("[*] Generating all Phase 2B publication figures...")
    plot_5dataset_summary()
    plot_routing_by_dataset()
    plot_clean_vs_degraded_shifts()
    plot_retinamnist_confusion_matrix()
    plot_pathmnist_confusion_matrix()
    plot_chestmnist_label_aucs()
    print("[*] Phase 2B figure generation complete!")


if __name__ == "__main__":
    generate_all_phase2b_plots()
