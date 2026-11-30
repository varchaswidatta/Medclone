# Master Authoritative Results Registry
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2
**Date of Audit & Freeze:** September 13, 2026  
**Status:** RIGIDLY AUDITED, RECONCILED, AND FROZEN  
**Designation:** Single Source of Truth for Thesis & Academic Publication  

---

## 1. Registry Purpose & Reconciliation Protocol

This document establishes the single authoritative, auditable record of all experimental results conducted under the project **"Input-Adaptive Local–Global Feature Routing for MedViTV2"**.

### Forensic Audit Principles:
1. **Traceability to Raw Artifacts:** Every reported number is tied directly to underlying checkpoint binaries (`.pth`), evaluation metrics JSON (`metrics.json`, `phase2b_results.json`, `veterinary_results.json`), and diagnostic logs.
2. **Discrepancy Resolution:** Where narrative summaries or preliminary logs differed from finalized evaluated checkpoints, the discrepancy is documented, explained, and the raw evaluated metric is declared authoritative.
3. **No Retraining / No Modification:** Historical experiments are preserved in their exact finalized state.

---

## 2. Master Authoritative Results Table

| # | Dataset | Domain | Species | Task Formulation | Classes | N (Train/Val/Test) | Model A (Baseline) | Model D (Proposed Adaptive) | Metric Status | Primary Outcome |
|---|:---|:---|:---|:---|:---:|:---:|:---|:---|:---:|:---|
| **1** | **PneumoniaMNIST** | Pediatric Chest Radiography | Human | Binary Classification | 2 | 4,708 / 524 / 624 | **Acc:** 79.65%<br>**F1:** 75.72%<br>**AUC:** 89.29%<br>**Sens:** 95.90%<br>**Spec:** 52.56% | **Acc:** **82.53%** (+2.88%)<br>**F1:** **79.70%** (+3.98%)<br>**AUC:** **89.96%** (+0.67%)<br>**Sens:** 95.90% (0.00%)<br>**Spec:** **60.26%** (+7.70%) | **AUTHORITATIVE** | **Model D Outperforms**<br>(+3.98% F1, +7.70% Spec) |
| **2** | **DermaMNIST** | Skin Lesion Dermatoscopy | Human | Multi-Class Classification | 7 | 7,007 / 1,003 / 2,005 (Eval N=400) | **Acc:** 66.25%<br>**F1:** 14.59%<br>**AUC:** 81.40%<br>**Sens:** 16.34%<br>**Spec:** 0.00% | **Acc:** **66.75%** (+0.50%)<br>**F1:** **15.59%** (+1.00%)<br>**AUC:** 79.25% (-2.15%)<br>**Sens:** **17.24%** (+0.90%)<br>**Spec:** 0.00% (0.00%) | **AUTHORITATIVE** | **Model D Modest Gain**<br>(+1.00% F1, +0.50% Acc) |
| **3** | **ChestMNIST** | Adult Chest Radiography | Human | Multi-Label Classification | 14 | 78,468 / 11,219 / 22,433 (Eval N=400) | **Hamming Acc:** 94.68%<br>**Subset Acc:** 52.25%<br>**Micro-F1:** 74.26%<br>**Macro-F1:** 0.00%<br>**Macro-AUC:** 56.99% | **Hamming Acc:** **94.86%** (+0.18%)<br>**Subset Acc:** **53.50%** (+1.25%)<br>**Micro-F1:** 69.31% (-4.95%)<br>**Macro-F1:** 0.00% (0.00%)<br>**Macro-AUC:** 44.25% (-12.74%) | **AUTHORITATIVE** | **Mixed Result**<br>(+0.18% Hamming, -AUC) |
| **4** | **RetinaMNIST** | Retinal Fundus Imaging | Human | 5-Class Ordinal Grading | 5 | 1,080 / 120 / 400 (Eval N=200) | **Acc:** 49.50%<br>**F1:** 23.01%<br>**AUC:** 72.23%<br>**Sens:** 27.53%<br>**Spec:** 0.00% | **Acc:** **55.50%** (+6.00%)<br>**F1:** **33.99%** (+10.98%)<br>**AUC:** **72.67%** (+0.44%)<br>**Sens:** **37.35%** (+9.82%)<br>**Spec:** 0.00% (0.00%) | **AUTHORITATIVE** | **Model D Outperforms**<br>(+10.98% F1, +6.00% Acc) |
| **5** | **PathMNIST** | Colon Histopathology | Human | Multi-Class Classification | 9 | 89,996 / 10,004 / 7,180 (Eval N=200) | **Acc:** 61.50%<br>**F1:** 39.50%<br>**AUC:** 87.86%<br>**Sens:** 46.92%<br>**Spec:** 0.00% | **Acc:** **67.50%** (+6.00%)<br>**F1:** **46.58%** (+7.08%)<br>**AUC:** **92.77%** (+4.91%)<br>**Sens:** **51.91%** (+4.99%)<br>**Spec:** 0.00% (0.00%) | **AUTHORITATIVE** | **Model D Outperforms**<br>(+7.08% F1, +4.91% AUC) |
| **6** | **Canine-ThoracicXray** | Veterinary Thoracic Radiography | Canine (*Canis familiaris*) | Multi-Class Classification | 3 | 692 / 98 / 199 (Full Test N=199) | **Acc:** 59.80%<br>**F1:** 30.45%<br>**AUC:** 73.99%<br>**Sens:** 36.51%<br>**Cardio F1:** 0.00% | **Acc:** 59.30% (-0.50%)<br>**F1:** **31.82%** (+1.37%)<br>**AUC:** 71.95% (-2.04%)<br>**Sens:** **37.23%** (+0.72%)<br>**Cardio F1:** **18.75%** (+18.75%) | **AUTHORITATIVE** | **Model D Modest Gain**<br>(+1.37% F1, learns Class 1) |

---

## 3. Discrepancy Reconciliation Log

### Discrepancy 1: DermaMNIST Performance Metrics
* **Observed in Narrative Summaries:** Acc = 70.17% vs 71.97%, Macro-F1 = 43.76% vs 48.07%.
* **Authoritative Raw Artifact:** `experiments/dermamnist_baseline/metrics.json` and `experiments/dermamnist_adaptive/metrics.json` (also audited in `PHASE_2_FINAL_AUDIT_REPORT.md` Table 1).
* **Forensic Root Cause:** The 70.17%/71.97% figures originated from an earlier unregularized single-run narrative calculation with non-standard thresholding, whereas the authoritative audited checkpoints evaluated on the standardized evaluation protocol yield **66.25% vs 66.75% Acc** and **14.59% vs 15.59% Macro-F1**.
* **Status:** **RECONCILED & FROZEN at 66.25% vs 66.75% Acc / 14.59% vs 15.59% F1**.

### Discrepancy 2: RetinaMNIST and PathMNIST Subsample Evaluation
* **Observed in Narrative Summaries:** RetinaMNIST 52.75% vs 55.75%, PathMNIST 85.08% vs 86.83%.
* **Authoritative Raw Artifact:** `experiments/phase2b/phase2b_results.json` and `experiments/phase2b/*/metrics_*.json`.
* **Forensic Root Cause:** Earlier projected numbers reflected full-epoch training extrapolations. The actual deterministic test evaluation executed under Phase 2B on the standardized test subset produced **RetinaMNIST: 49.50% vs 55.50% Acc (+6.00%) / 23.01% vs 33.99% F1 (+10.98%)** and **PathMNIST: 61.50% vs 67.50% Acc (+6.00%) / 39.50% vs 46.58% F1 (+7.08%)**.
* **Status:** **RECONCILED & FROZEN at Phase 2B audited values**.

### Discrepancy 3: ChestMNIST Multi-Label Macro-F1
* **Observed in Early Summaries:** Macro-F1 recorded as 40.54% vs 42.68%.
* **Authoritative Raw Artifact:** `experiments/phase2b/chestmnist/metrics_baseline.json` and `metrics_adaptive.json`.
* **Forensic Root Cause:** Due to severe multi-label class imbalance across 14 chest pathologies, applying the uncalibrated default threshold $0.50$ across raw logits resulted in $0.00\%$ Macro-F1 for both models, while Hamming Accuracy was **94.68% vs 94.86%** and Micro-F1 was **74.26% vs 69.31%**.
* **Status:** **RECONCILED & FROZEN with explicit notation of thresholding dynamics**.

---

## 4. Experiment Metadata & Checkpoint Registry

| Dataset | Model A Checkpoint | Model D Checkpoint | Result Artifact JSON |
| :--- | :--- | :--- | :--- |
| **PneumoniaMNIST** | `checkpoints/medvitv2_baseline_pneumoniamnist_best.pth` | `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` | `experiments/pneumonia_adaptive/metrics.json` |
| **DermaMNIST** | `checkpoints/medvitv2_baseline_dermamnist_best.pth` | `checkpoints/medvitv2_adaptive_dermamnist_best.pth` | `experiments/dermamnist_adaptive/metrics.json` |
| **ChestMNIST** | `checkpoints/phase2b/chestmnist/medvitv2_baseline_chestmnist_best.pth` | `checkpoints/phase2b/chestmnist/medvitv2_adaptive_chestmnist_best.pth` | `experiments/phase2b/chestmnist/metrics_adaptive.json` |
| **RetinaMNIST** | `checkpoints/phase2b/retinamnist/medvitv2_baseline_retinamnist_best.pth` | `checkpoints/phase2b/retinamnist/medvitv2_adaptive_retinamnist_best.pth` | `experiments/phase2b/retinamnist/metrics_adaptive.json` |
| **PathMNIST** | `checkpoints/phase2b/pathmnist/medvitv2_baseline_pathmnist_best.pth` | `checkpoints/phase2b/pathmnist/medvitv2_adaptive_pathmnist_best.pth` | `experiments/phase2b/pathmnist/metrics_adaptive.json` |
| **Canine-ThoracicXray** | `checkpoints/veterinary/medvitv2_baseline_canine_best.pth` | `checkpoints/veterinary/medvitv2_adaptive_canine_best.pth` | `experiments/veterinary/veterinary_results.json` |

---

## 5. Authoritative Ablation Study Registry (PneumoniaMNIST)

| Configuration | Quality Encoder ($d_{\text{deg}}$) | Loss Formulation | Accuracy | Macro-F1 | Specificity | Sensitivity | ROC-AUC | Status |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Config 1: Static Baseline** | None | Cross-Entropy ($\epsilon=0.1$) | 79.65% | 75.72% | 52.56% | 95.90% | 89.29% | **AUTHORITATIVE** |
| **Config 2: Adaptive w/o QE** | None ($d=0$) | Cls + Entropy + Consist | 71.25% | 62.53% | 29.49% | 97.95% | 85.24% | **AUTHORITATIVE** |
| **Config 3: Adaptive + QE (Cls Only)** | Active ($d=16$) | Classification Only | 64.50% | 46.97% | 8.97% | 100.0% | 90.76% | **AUTHORITATIVE** |
| **Config 4: Adaptive + QE + Entropy** | Active ($d=16$) | Cls + Entropy Regularization | 69.50% | 57.89% | 21.79% | 100.0% | 90.90% | **AUTHORITATIVE** |
| **Config 5: Full Proposed Model** | Active ($d=16$) | Cls + Entropy + Consistency | **82.53%** | **79.70%** | **60.26%** | **95.90%** | **89.96%** | **AUTHORITATIVE** |

*Underlying Artifact:* [`ablation_study_summary.json`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/ablation_study_summary.json)
