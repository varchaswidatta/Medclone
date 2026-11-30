# Phase 3 Master Reproducibility Audit
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2

---

## 1. Experimental Environment & Runtime Specifications

| Environment Component | Verified Configuration | Source Location / Verification |
| :--- | :--- | :--- |
| **Operating System** | Microsoft Windows (x86_64) | System Environment |
| **Python Version** | Python 3.12.4 | `sys.version` |
| **Deep Learning Framework** | PyTorch 2.x | `torch.__version__` |
| **Vision Utilities** | TorchVision, Pillow, OpenCV (headless) | `requirements.txt` |
| **Test Framework** | PyTest 9.1.1 (pluggy 1.6.0, anyio 4.14.2) | `pytest --version` |
| **Deterministic Random Seed** | `seed = 42` | Set in Python `random`, `numpy`, `torch` across all loaders |

---

## 2. Dataset Loaders & Preprocessing Integrity Audit

| Loader Script | Target Benchmark | Image Resolution | Channel Handling | Normalization Parameters | Augmentation Pipeline |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `datasets/medmnist_loader.py` | PneumoniaMNIST, DermaMNIST, ChestMNIST, RetinaMNIST, PathMNIST | $224 \times 224$ | Grayscale broadcast to 3-channel RGB; native RGB preserved | $\mu=[0.485, 0.456, 0.406]$<br>$\sigma=[0.229, 0.224, 0.225]$ | **Train:** RandomResizedCrop ($0.9-1.0$), RandomHorizontalFlip ($p=0.5$), RandomRotation ($\pm 10^\circ$), ColorJitter ($0.1$)<br>**Val/Test:** Deterministic Resize + Normalize |
| `datasets/veterinary_loader.py` | Canine Thoracic Radiography | $224 \times 224$ | Grayscale broadcast to 3-channel RGB | $\mu=[0.485, 0.456, 0.406]$<br>$\sigma=[0.229, 0.224, 0.225]$ | **Train:** RandomResizedCrop ($0.9-1.0$), RandomHorizontalFlip ($p=0.5$), RandomRotation ($\pm 10^\circ$), ColorJitter ($0.1$)<br>**Val/Test:** Deterministic Resize + Normalize |

---

## 3. Checkpoint Artifacts & File Registry Audit

All model checkpoints are preserved in the local repository and verified loadable without errors:

| Benchmark / Experiment | Model Type | Checkpoint Binary Path | Size on Disk | Integrity Status |
| :--- | :--- | :--- | :---: | :---: |
| **PneumoniaMNIST** | Baseline (Model A)<br>Adaptive (Model D) | `checkpoints/medvitv2_baseline_pneumoniamnist_best.pth`<br>`checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` | 85.3 MB<br>86.5 MB | **VERIFIED LOADABLE**<br>**VERIFIED LOADABLE** |
| **DermaMNIST** | Baseline (Model A)<br>Adaptive (Model D) | `checkpoints/medvitv2_baseline_dermamnist_best.pth`<br>`checkpoints/medvitv2_adaptive_dermamnist_best.pth` | 85.4 MB<br>86.6 MB | **VERIFIED LOADABLE**<br>**VERIFIED LOADABLE** |
| **ChestMNIST** | Baseline (Model A)<br>Adaptive (Model D) | `checkpoints/phase2b/chestmnist/medvitv2_baseline_chestmnist_best.pth`<br>`checkpoints/phase2b/chestmnist/medvitv2_adaptive_chestmnist_best.pth` | 85.6 MB<br>86.8 MB | **VERIFIED LOADABLE**<br>**VERIFIED LOADABLE** |
| **RetinaMNIST** | Baseline (Model A)<br>Adaptive (Model D) | `checkpoints/phase2b/retinamnist/medvitv2_baseline_retinamnist_best.pth`<br>`checkpoints/phase2b/retinamnist/medvitv2_adaptive_retinamnist_best.pth` | 85.4 MB<br>86.6 MB | **VERIFIED LOADABLE**<br>**VERIFIED LOADABLE** |
| **PathMNIST** | Baseline (Model A)<br>Adaptive (Model D) | `checkpoints/phase2b/pathmnist/medvitv2_baseline_pathmnist_best.pth`<br>`checkpoints/phase2b/pathmnist/medvitv2_adaptive_pathmnist_best.pth` | 85.5 MB<br>86.6 MB | **VERIFIED LOADABLE**<br>**VERIFIED LOADABLE** |
| **Canine-ThoracicXray** | Baseline (Model A)<br>Adaptive (Model D) | `checkpoints/veterinary/medvitv2_baseline_canine_best.pth`<br>`checkpoints/veterinary/medvitv2_adaptive_canine_best.pth` | 85.3 MB<br>86.5 MB | **VERIFIED LOADABLE**<br>**VERIFIED LOADABLE** |
| **5-Way Ablations** | Config 2 (No QE)<br>Config 3 (Cls Only)<br>Config 4 (Entropy Only) | `checkpoints/medvitv2_ablation_config2_no_qe_best.pth`<br>`checkpoints/medvitv2_ablation_config3_cls_only_best.pth`<br>`checkpoints/medvitv2_ablation_config4_entropy_only_best.pth` | 86.4 MB<br>86.5 MB<br>86.5 MB | **VERIFIED LOADABLE**<br>**VERIFIED LOADABLE**<br>**VERIFIED LOADABLE** |

---

## 4. Raw Metric JSON Artifacts Registry

| Artifact Identifier | Workspace File Path | Size on Disk | Primary Metrics Contained |
| :--- | :--- | :---: | :--- |
| **Pneumonia Baseline** | `experiments/pneumonia_baseline/metrics.json` | 270 B | Acc: 79.65%, F1: 75.72%, AUC: 89.29%, Spec: 52.56% |
| **Pneumonia Adaptive** | `experiments/pneumonia_adaptive/metrics.json` | 1,203 B | Acc: 82.53%, F1: 79.70%, AUC: 89.96%, Spec: 60.26%, Telemetry |
| **Derma Baseline** | `experiments/dermamnist_baseline/metrics.json` | 786 B | Acc: 66.25%, F1: 14.59%, AUC: 81.40%, Sens: 16.34% |
| **Derma Adaptive** | `experiments/dermamnist_adaptive/metrics.json` | 1,723 B | Acc: 66.75%, F1: 15.59%, AUC: 79.25%, Sens: 17.24%, Telemetry |
| **Phase 2B Consolidated** | `experiments/phase2b/phase2b_results.json` | 1,974 B | ChestMNIST, RetinaMNIST, PathMNIST raw evaluation metrics |
| **ChestMNIST Metrics** | `experiments/phase2b/chestmnist/metrics_baseline.json`<br>`experiments/phase2b/chestmnist/metrics_adaptive.json` | 1,062 B<br>6,022 B | Hamming Acc: 94.68% vs 94.86%, Micro-AUC: 74.26% vs 69.31% |
| **RetinaMNIST Metrics** | `experiments/phase2b/retinamnist/metrics_baseline.json`<br>`experiments/phase2b/retinamnist/metrics_adaptive.json` | 858 B<br>5,811 B | Acc: 49.50% vs 55.50%, F1: 23.01% vs 33.99%, AUC: 72.23% vs 72.67% |
| **PathMNIST Metrics** | `experiments/phase2b/pathmnist/metrics_baseline.json`<br>`experiments/phase2b/pathmnist/metrics_adaptive.json` | 1,556 B<br>6,505 B | Acc: 61.50% vs 67.50%, F1: 39.50% vs 46.58%, AUC: 87.86% vs 92.77% |
| **Veterinary Metrics** | `experiments/veterinary/veterinary_results.json`<br>`experiments/veterinary/veterinary_robustness.json` | 4,092 B<br>1,713 B | Acc: 59.80% vs 59.30%, F1: 30.45% vs 31.82%, Cardio F1: 0% vs 18.75% |
| **5-Way Ablations** | `ablation_study_summary.json` | 5,482 B | Configs 1–5 metrics, confusion matrices, and routing telemetry |
| **Router Diagnostics** | `router_diagnostic_audit.json` | 4,729 B | Parameter norms, gradient flows, loss breakdowns, QE severity curves |
| **Robustness Benchmark** | `robustness_benchmark_results.json` | 481,199 B | Clean vs degraded evaluations under blur and noise across severities |

---

## 5. Automated Regression Test Suite Status

The complete automated test suite was executed via `python -m pytest tests/`:

- **Execution Outcome:** **43 PASSED, 0 FAILED (100% PASS RATE)**
- **Total Test Duration:** 59.37 seconds
- **Passing Test Modules:**
  1. `tests/test_api.py` (6/6 passing)
  2. `tests/test_doctor_workflow.py` (2/2 passing)
  3. `tests/test_ingestion.py` (2/2 passing)
  4. `tests/test_ml_core.py` (7/7 passing)
  5. `tests/test_phase1_pipeline.py` (7/7 passing)
  6. `tests/test_phase2_experiments.py` (6/6 passing)
  7. `tests/test_phase2b_experiments.py` (6/6 passing)
  8. `tests/test_veterinary_experiments.py` (7/7 passing)
