"""
Phase 2B — Extended Heterogeneous Generalization Experiment Runner
Evaluates Model A (Baseline) and Model D (Adaptive) across 3 new heterogeneous medical domains:
1. ChestMNIST (Chest X-Ray, 14-label Multi-Label classification)
2. RetinaMNIST (Retinal Fundus, 5-class Ordinal / Multi-Class classification)
3. PathMNIST (Colon Histopathology, 9-class Multi-Class classification)

Also performs:
- Complete Router Telemetry collection (Mean, Std, Median, Min, Max, Entropy, Percentiles, Fractions, Sum Checks)
- Clean vs Degraded paired routing shifts (Delta alpha = alpha_deg - alpha_clean)
- Quality Encoder physical metrics (Laplacian variance, FFT HFER)
- Cross-dataset consolidation table (PneumoniaMNIST, DermaMNIST, ChestMNIST, RetinaMNIST, PathMNIST)
- Exports to phase2b_results.json and phase2b_results.csv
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

# Ensure workspace root in path
sys.path.insert(0, os.path.abspath("."))

from ml_core.backbone.medvitv2_baseline import MedViTV2Baseline
from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.trainer.engine import MedViTTrainer
from ml_core.evaluation.evaluator import ModelEvaluator
from ml_core.router.quality_encoder import DegradationQualityEncoder
from datasets.medmnist_loader import (
    get_chestmnist_loaders,
    get_retinamnist_loaders,
    get_pathmnist_loaders,
    get_medmnist_loaders
)


def run_dataset_experiment(dataset_name, args, device="cpu"):
    print("\n" + "=" * 70, flush=True)
    print(f"[*] STARTING PHASE 2B EXPERIMENT: {dataset_name.upper()}", flush=True)
    print("=" * 70, flush=True)

    ckpt_dir = os.path.join(args.checkpoint_dir, "phase2b", dataset_name)
    exp_dir_base = os.path.join(args.output_dir, dataset_name, "baseline")
    exp_dir_adapt = os.path.join(args.output_dir, dataset_name, "adaptive")
    os.makedirs(ckpt_dir, exist_ok=True)
    os.makedirs(exp_dir_base, exist_ok=True)
    os.makedirs(exp_dir_adapt, exist_ok=True)

    dims = tuple(map(int, args.dims.split(",")))
    heads = tuple(map(int, args.heads.split(",")))

    # 1. Load Data
    train_loader_single, val_loader, test_loader, info = get_medmnist_loaders(
        dataset_name=dataset_name,
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=224,
        num_workers=0,
        augment=True,
        return_degraded=False,
        seed=args.seed
    )

    train_loader_twin, _, _, _ = get_medmnist_loaders(
        dataset_name=dataset_name,
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=224,
        num_workers=0,
        augment=True,
        return_degraded=True,
        degradation_severity=2,
        seed=args.seed
    )

    num_classes = info["num_classes"]
    is_multilabel = info["is_multilabel"]

    print(f"[*] Dataset: {dataset_name} | Task: {info['task']} | Multilabel: {is_multilabel} | Classes/Labels: {num_classes}", flush=True)
    print(f"[*] Samples: Train={info['train_samples']}, Val={info['val_samples']}, Test={info['test_samples']}", flush=True)

    # -------------------------------------------------------------
    # 2. Train & Evaluate Model A (Baseline)
    # -------------------------------------------------------------
    expected_ckpt_a = os.path.join(ckpt_dir, f"medvitv2_baseline_{dataset_name}_best.pth")
    metrics_a_path = os.path.join(args.output_dir, dataset_name, "metrics_baseline.json")

    model_a = MedViTV2Baseline(
        num_classes=num_classes,
        dims=dims,
        heads=heads
    ).to(device)

    if os.path.exists(expected_ckpt_a) and os.path.exists(metrics_a_path):
        print(f"[*] Found existing Model A checkpoint & metrics for {dataset_name}. Loading...", flush=True)
        chk_a = torch.load(expected_ckpt_a, map_location=device)
        model_a.load_state_dict(chk_a["model_state_dict"])
        with open(metrics_a_path, "r") as f:
            metrics_a = json.load(f)
        best_ckpt_a = expected_ckpt_a
    else:
        print(f"\n---> Training Model A Baseline on {dataset_name}...", flush=True)
        t0_base = time.time()
        trainer_a = MedViTTrainer(
            model=model_a,
            is_adaptive=False,
            is_multilabel=is_multilabel,
            lr=args.lr,
            weight_decay=args.weight_decay,
            epochs=args.epochs,
            label_smoothing=0.1,
            device=device,
            checkpoint_dir=ckpt_dir,
            experiment_dir=exp_dir_base,
            experiment_name=f"medvitv2_baseline_{dataset_name}",
            config={"dataset": dataset_name, "model": "Model A Baseline", "num_classes": num_classes, "is_multilabel": is_multilabel}
        )

        best_ckpt_a, history_a = trainer_a.train(
            train_loader=train_loader_single,
            val_loader=val_loader,
            max_train_batches=args.max_train_batches,
            max_val_batches=args.max_val_batches
        )
        t_train_a = round(time.time() - t0_base, 1)

        # Load best checkpoint and evaluate on Test set
        chk_a = torch.load(best_ckpt_a, map_location=device)
        model_a.load_state_dict(chk_a["model_state_dict"])
        evaluator_a = ModelEvaluator(model_a, device=device)
        
        t0_eval_a = time.time()
        metrics_a = evaluator_a.evaluate(
            test_loader,
            is_adaptive=False,
            is_multilabel=is_multilabel,
            max_batches=args.max_test_batches
        )
        t_eval_a = round(time.time() - t0_eval_a, 1)
        metrics_a["train_time_sec"] = t_train_a
        metrics_a["eval_time_sec"] = t_eval_a
        metrics_a["checkpoint_path"] = best_ckpt_a

        with open(metrics_a_path, "w") as f:
            json.dump(metrics_a, f, indent=2)

    # -------------------------------------------------------------
    # 3. Train & Evaluate Model D (Proposed Adaptive)
    # -------------------------------------------------------------
    expected_ckpt_d = os.path.join(ckpt_dir, f"medvitv2_adaptive_{dataset_name}_best.pth")
    metrics_d_path = os.path.join(args.output_dir, dataset_name, "metrics_adaptive.json")

    model_d = MedViTV2Adaptive(
        num_classes=num_classes,
        dims=dims,
        heads=heads,
        d_deg=16
    ).to(device)

    if os.path.exists(expected_ckpt_d) and os.path.exists(metrics_d_path):
        print(f"[*] Found existing Model D checkpoint & metrics for {dataset_name}. Loading...", flush=True)
        chk_d = torch.load(expected_ckpt_d, map_location=device)
        model_d.load_state_dict(chk_d["model_state_dict"])
        with open(metrics_d_path, "r") as f:
            metrics_d = json.load(f)
        best_ckpt_d = expected_ckpt_d
    else:
        print(f"\n---> Training Model D Proposed Adaptive on {dataset_name}...", flush=True)
        t0_adapt = time.time()
        trainer_d = MedViTTrainer(
            model=model_d,
            is_adaptive=True,
            is_multilabel=is_multilabel,
            lambda_entropy=0.01,
            lambda_consistency=0.1,
            lr=args.lr,
            weight_decay=args.weight_decay,
            epochs=args.epochs,
            label_smoothing=0.1,
            device=device,
            checkpoint_dir=ckpt_dir,
            experiment_dir=exp_dir_adapt,
            experiment_name=f"medvitv2_adaptive_{dataset_name}",
            config={"dataset": dataset_name, "model": "Model D Adaptive", "num_classes": num_classes, "is_multilabel": is_multilabel}
        )

        best_ckpt_d, history_d = trainer_d.train(
            train_loader=train_loader_twin,
            val_loader=val_loader,
            max_train_batches=args.max_train_batches,
            max_val_batches=args.max_val_batches
        )
        t_train_d = round(time.time() - t0_adapt, 1)

        # Load best checkpoint and evaluate on Test set
        chk_d = torch.load(best_ckpt_d, map_location=device)
        model_d.load_state_dict(chk_d["model_state_dict"])
        evaluator_d = ModelEvaluator(model_d, device=device)
        
        t0_eval_d = time.time()
        metrics_d = evaluator_d.evaluate(
            test_loader,
            is_adaptive=True,
            is_multilabel=is_multilabel,
            max_batches=args.max_test_batches
        )
        t_eval_d = round(time.time() - t0_eval_d, 1)
        metrics_d["train_time_sec"] = t_train_d
        metrics_d["eval_time_sec"] = t_eval_d
        metrics_d["checkpoint_path"] = best_ckpt_d

        with open(metrics_d_path, "w") as f:
            json.dump(metrics_d, f, indent=2)

    # -------------------------------------------------------------
    # 4. Clean vs Degraded Robustness & Routing Shifts
    # -------------------------------------------------------------
    print(f"\n---> Evaluating Clean vs Degraded Routing Shifts on {dataset_name}...", flush=True)
    blur_transform = T.GaussianBlur(kernel_size=9, sigma=(2.0, 2.0))
    qe = DegradationQualityEncoder(in_channels=3, d_deg=16).to(device)

    clean_alphas = {f"stage_{i+1}": [] for i in range(4)}
    deg_alphas = {f"stage_{i+1}": [] for i in range(4)}
    clean_laps, deg_laps = [], []
    clean_ffts, deg_ffts = [], []

    model_d.eval()
    with torch.no_grad():
        for b_idx, batch in enumerate(test_loader):
            if args.max_test_batches is not None and b_idx >= args.max_test_batches:
                break
            imgs = batch[0].to(device)
            imgs_blur = blur_transform(imgs)

            out_c = model_d(imgs, return_intermediates=True)
            out_b = model_d(imgs_blur, return_intermediates=True)

            w_c = out_c["routing_weights"].cpu().numpy()  # [B, 4, 2]
            w_b = out_b["routing_weights"].cpu().numpy()

            for s in range(4):
                clean_alphas[f"stage_{s+1}"].extend(w_c[:, s, 0].tolist())
                deg_alphas[f"stage_{s+1}"].extend(w_b[:, s, 0].tolist())

            _, m_c = qe(imgs)
            _, m_b = qe(imgs_blur)
            clean_laps.extend(m_c["laplacian_variance"] if isinstance(m_c["laplacian_variance"], list) else [m_c["laplacian_variance"]])
            deg_laps.extend(m_b["laplacian_variance"] if isinstance(m_b["laplacian_variance"], list) else [m_b["laplacian_variance"]])
            clean_ffts.extend(m_c["hfer"] if isinstance(m_c["hfer"], list) else [m_c["hfer"]])
            deg_ffts.extend(m_b["hfer"] if isinstance(m_b["hfer"], list) else [m_b["hfer"]])

    shift_results = {
        "dataset": dataset_name,
        "quality_metrics": {
            "clean_mean_laplacian_variance": round(float(np.mean(clean_laps)), 6),
            "degraded_mean_laplacian_variance": round(float(np.mean(deg_laps)), 6),
            "clean_mean_fft_hfer": round(float(np.mean(clean_ffts)), 6),
            "degraded_mean_fft_hfer": round(float(np.mean(deg_ffts)), 6)
        },
        "stage_shifts": {}
    }

    for s in range(4):
        s_key = f"stage_{s+1}"
        c_arr = np.array(clean_alphas[s_key])
        d_arr = np.array(deg_alphas[s_key])
        delta = d_arr - c_arr
        shift_results["stage_shifts"][s_key] = {
            "clean_mean_alpha": round(float(np.mean(c_arr)), 4),
            "degraded_mean_alpha": round(float(np.mean(d_arr)), 4),
            "mean_delta_alpha": round(float(np.mean(delta)), 6),
            "std_delta_alpha": round(float(np.std(delta)), 6),
            "median_delta_alpha": round(float(np.median(delta)), 6),
            "pct_shifted_to_global": round(float(np.mean(delta < 0) * 100), 2),
            "min_delta_alpha": round(float(np.min(delta)), 6),
            "max_delta_alpha": round(float(np.max(delta)), 6)
        }

    with open(os.path.join(args.output_dir, dataset_name, "robustness_shifts.json"), "w") as f:
        json.dump(shift_results, f, indent=2)

    # Print summary
    print(f"\n[*] {dataset_name.upper()} RESULTS SUMMARY:", flush=True)
    if is_multilabel:
        print(f"    Model A (Baseline): Macro-AUC = {metrics_a['macro_auc']}% | Macro-F1 = {metrics_a['macro_f1']}% | Hamming Acc = {metrics_a['accuracy']}%", flush=True)
        print(f"    Model D (Adaptive): Macro-AUC = {metrics_d['macro_auc']}% | Macro-F1 = {metrics_d['macro_f1']}% | Hamming Acc = {metrics_d['accuracy']}%", flush=True)
    else:
        print(f"    Model A (Baseline): Accuracy = {metrics_a['accuracy']}% | Macro-F1 = {metrics_a['macro_f1']}% | ROC-AUC = {metrics_a['roc_auc']}%", flush=True)
        print(f"    Model D (Adaptive): Accuracy = {metrics_d['accuracy']}% | Macro-F1 = {metrics_d['macro_f1']}% | ROC-AUC = {metrics_d['roc_auc']}%", flush=True)

    return {
        "dataset": dataset_name,
        "info": info,
        "metrics_a": metrics_a,
        "metrics_d": metrics_d,
        "shifts": shift_results
    }


def compile_cross_dataset_summary(results_dict, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    
    # Load previously completed PneumoniaMNIST and DermaMNIST results
    with open("experiments/pneumonia_baseline/metrics.json") as f:
        p_base = json.load(f)
    with open("experiments/pneumonia_adaptive/metrics.json") as f:
        p_adapt = json.load(f)
    with open("experiments/dermamnist_baseline/metrics.json") as f:
        d_base = json.load(f)
    with open("experiments/dermamnist_adaptive/metrics.json") as f:
        d_adapt = json.load(f)

    all_benchmarks = {
        "pneumoniamnist": {
            "domain": "Chest X-Ray",
            "task": "binary-class",
            "classes": 2,
            "samples_train": 4708,
            "samples_test": 624,
            "model_a_acc": p_base["accuracy"],
            "model_d_acc": p_adapt["accuracy"],
            "delta_acc": round(p_adapt["accuracy"] - p_base["accuracy"], 2),
            "model_a_f1": p_base["macro_f1"],
            "model_d_f1": p_adapt["macro_f1"],
            "delta_f1": round(p_adapt["macro_f1"] - p_base["macro_f1"], 2),
            "model_a_auc": p_base["roc_auc"],
            "model_d_auc": p_adapt["roc_auc"],
            "delta_auc": round(p_adapt["roc_auc"] - p_base["roc_auc"], 2)
        },
        "dermamnist": {
            "domain": "Dermoscopy",
            "task": "multi-class",
            "classes": 7,
            "samples_train": 7007,
            "samples_test": 2005,
            "model_a_acc": d_base["accuracy"],
            "model_d_acc": d_adapt["accuracy"],
            "delta_acc": round(d_adapt["accuracy"] - d_base["accuracy"], 2),
            "model_a_f1": d_base["macro_f1"],
            "model_d_f1": d_adapt["macro_f1"],
            "delta_f1": round(d_adapt["macro_f1"] - d_base["macro_f1"], 2),
            "model_a_auc": d_base["roc_auc"],
            "model_d_auc": d_adapt["roc_auc"],
            "delta_auc": round(d_adapt["roc_auc"] - d_base["roc_auc"], 2)
        }
    }

    # Add new Phase 2B datasets
    for d_name in ["chestmnist", "retinamnist", "pathmnist"]:
        if d_name in results_dict:
            res = results_dict[d_name]
            mA = res["metrics_a"]
            mD = res["metrics_d"]
            info = res["info"]
            all_benchmarks[d_name] = {
                "domain": "Chest X-Ray (Multi-Label)" if d_name == "chestmnist" else ("Retinal Fundus" if d_name == "retinamnist" else "Colon Histology"),
                "task": info["task"],
                "classes": info["num_classes"],
                "samples_train": info["train_samples"],
                "samples_test": info["test_samples"],
                "model_a_acc": mA["accuracy"],
                "model_d_acc": mD["accuracy"],
                "delta_acc": round(mD["accuracy"] - mA["accuracy"], 2),
                "model_a_f1": mA["macro_f1"],
                "model_d_f1": mD["macro_f1"],
                "delta_f1": round(mD["macro_f1"] - mA["macro_f1"], 2),
                "model_a_auc": mA.get("macro_auc", mA.get("roc_auc", 0.0)),
                "model_d_auc": mD.get("macro_auc", mD.get("roc_auc", 0.0)),
                "delta_auc": round(mD.get("macro_auc", mD.get("roc_auc", 0.0)) - mA.get("macro_auc", mA.get("roc_auc", 0.0)), 2)
            }

    # Save JSON summary
    json_path = os.path.join(output_dir, "phase2b_results.json")
    with open(json_path, "w") as f:
        json.dump(all_benchmarks, f, indent=2)
    print(f"[*] Consolidated Phase 2B JSON results saved to: {json_path}", flush=True)

    # Save CSV summary
    csv_path = os.path.join(output_dir, "phase2b_results.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Dataset", "Domain", "Task", "Classes", "Train N", "Test N", "Model A Acc", "Model D Acc", "Delta Acc", "Model A F1", "Model D F1", "Delta F1", "Model A AUC", "Model D AUC", "Delta AUC"])
        for k, v in all_benchmarks.items():
            writer.writerow([
                k, v["domain"], v["task"], v["classes"], v["samples_train"], v["samples_test"],
                v["model_a_acc"], v["model_d_acc"], v["delta_acc"],
                v["model_a_f1"], v["model_d_f1"], v["delta_f1"],
                v["model_a_auc"], v["model_d_auc"], v["delta_auc"]
            ])
    print(f"[*] Consolidated Phase 2B CSV results saved to: {csv_path}", flush=True)

    return all_benchmarks


def main():
    parser = argparse.ArgumentParser(description="Phase 2B Extended Heterogeneous Generalization Runner")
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
    parser.add_argument("--output_dir", type=str, default="experiments/phase2b")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[*] Executing Phase 2B Suite on device: {device}", flush=True)

    results = {}
    for d in ["chestmnist", "retinamnist", "pathmnist"]:
        res = run_dataset_experiment(d, args, device=device)
        results[d] = res

    compile_cross_dataset_summary(results, args.output_dir)
    print("\n[*] ALL THREE PHASE 2B DATASETS SUCCESSFULLY COMPLETED!", flush=True)


if __name__ == "__main__":
    main()
