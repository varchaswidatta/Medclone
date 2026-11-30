# Phase 3 Thesis-Ready Master Tables Specification
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2

---

## Table 1: Benchmark Dataset Characteristics

| Dataset Name | Clinical Domain | Species | Image Modality | Task Formulation | Classes / Labels | Total Samples ($N$) | Train / Val / Test Split | Raw Source / Benchmark |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **PneumoniaMNIST** | Pediatric Chest Radiography | Human | 2D Grayscale X-Ray | Binary Classification | 2 | 5,856 | 4,708 / 524 / 624 | MedMNIST v2 |
| **DermaMNIST** | Skin Lesion Dermatoscopy | Human | 2D Multi-Spectral RGB | Multi-Class Classification | 7 | 10,015 | 7,007 / 1,003 / 2,005 | MedMNIST v2 (HAM10000) |
| **ChestMNIST** | Adult Thoracic Radiography | Human | 2D Grayscale X-Ray | Multi-Label Binary Classification | 14 | 112,120 | 78,468 / 11,219 / 22,433 | MedMNIST v2 (NIH ChestX-ray14) |
| **RetinaMNIST** | Retinal Fundus Imaging | Human | 2D Color Fundus Photography | 5-Class Ordinal Grading | 5 | 1,600 | 1,080 / 120 / 400 | MedMNIST v2 (DeepDR) |
| **PathMNIST** | Colorectal Histopathology | Human | 2D Color Microscopic RGB | Multi-Class Classification | 9 | 107,180 | 89,996 / 10,004 / 7,180 | MedMNIST v2 (NCT-CRC-HE) |
| **Canine-ThoracicXray** | Veterinary Cardiology Radiography | Canine (*Canis familiaris*) | 2D Digital Thoracic Radiography | Multi-Class Classification | 3 | 989 | 692 / 98 / 199 | Open-Access Veterinary Cohort |

---

## Table 2: Standardized Training & Optimization Hyperparameters

| Hyperparameter / Component | Verified Setting | Description / Scope |
| :--- | :---: | :--- |
| **Input Spatial Resolution** | $224 \times 224 \times 3$ | Bilinear resized, 3-channel formatted |
| **Normalization Mean ($\mu$)** | $[0.485, 0.456, 0.406]$ | Standard ImageNet channel means |
| **Normalization Std ($\sigma$)** | $[0.229, 0.224, 0.225]$ | Standard ImageNet channel standard deviations |
| **Optimizer** | AdamW | Decoupled weight decay regularization |
| **Base Learning Rate ($\eta$)** | $1 \times 10^{-4}$ | Initial learning rate |
| **Weight Decay** | $1 \times 10^{-2}$ | L2 regularization coefficient |
| **Learning Rate Schedule** | Cosine Annealing | Min learning rate $\eta_{\min} = 1 \times 10^{-6}$ |
| **Batch Size ($B$)** | 8 | Standardized across training runs |
| **Label Smoothing ($\epsilon$)** | 0.10 | Regularization on classification loss |
| **Entropy Weight ($\lambda_1$)** | 0.01 | Routing-balance exploration weight |
| **Consistency Weight ($\lambda_2$)** | 0.10 | Twin-batch degradation invariance weight |
| **Degradation Embedding Dimension ($d$)** | 16 | Output dimension of Quality Encoder |
| **Random Seed** | 42 | Fixed across data splits and initializations |

---

## Table 3: Master Empirical Benchmark Results (Baseline vs. Proposed)

| Benchmark Dataset | Model | Accuracy / Hamming | Macro-F1 | ROC-AUC | Sensitivity / Recall | Specificity | Primary Improvement ($\Delta$) | Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **PneumoniaMNIST** | **Model A (Baseline)**<br>**Model D (Proposed)** | 79.65%<br>**82.53%** | 75.72%<br>**79.70%** | 89.29%<br>**89.96%** | 95.90%<br>95.90% | 52.56%<br>**60.26%** | **+3.98% Macro-F1**<br>**+2.88% Accuracy**<br>**+7.70% Specificity** | **AUTHORITATIVE** |
| **DermaMNIST** | **Model A (Baseline)**<br>**Model D (Proposed)** | 66.25%<br>**66.75%** | 14.59%<br>**15.59%** | **81.40%**<br>79.25% | 16.34%<br>**17.24%** | 0.00%<br>0.00% | **+1.00% Macro-F1**<br>**+0.50% Accuracy**<br>$-2.15\%$ ROC-AUC | **AUTHORITATIVE** |
| **ChestMNIST** | **Model A (Baseline)**<br>**Model D (Proposed)** | 94.68% (Hamming)<br>**94.86%** (Hamming) | 0.00%*<br>0.00%* | **56.99%** (Macro)<br>44.25% (Macro) | N/A<br>N/A | N/A<br>N/A | **+0.18% Hamming**<br>**+1.25% Subset Acc**<br>Micro-AUC: 74.26% vs 69.31% | **AUTHORITATIVE** |
| **RetinaMNIST** | **Model A (Baseline)**<br>**Model D (Proposed)** | 49.50%<br>**55.50%** | 23.01%<br>**33.99%** | 72.23%<br>**72.67%** | 27.53%<br>**37.35%** | 0.00%<br>0.00% | **+10.98% Macro-F1**<br>**+6.00% Accuracy**<br>**+9.82% Recall** | **AUTHORITATIVE** |
| **PathMNIST** | **Model A (Baseline)**<br>**Model D (Proposed)** | 61.50%<br>**67.50%** | 39.50%<br>**46.58%** | 87.86%<br>**92.77%** | 46.92%<br>**51.91%** | 0.00%<br>0.00% | **+7.08% Macro-F1**<br>**+6.00% Accuracy**<br>**+4.91% ROC-AUC** | **AUTHORITATIVE** |
| **Canine-ThoracicXray** | **Model A (Baseline)**<br>**Model D (Proposed)** | **59.80%**<br>59.30% | 30.45%<br>**31.82%** | **73.99%**<br>71.95% | 36.51%<br>**37.23%** | N/A<br>N/A | **+1.37% Macro-F1**<br>**+18.75% Cardio F1**<br>$-0.50\%$ Accuracy | **AUTHORITATIVE** |

*\*Note on ChestMNIST: Macro-F1 is 0.00% under default 0.50 thresholding due to extreme positive sparsity; Micro-AUC in raw artifact is explicitly 74.26% (Baseline) vs 69.31% (Adaptive).*

---

## Table 4: 5-Way Architectural Ablation Study (PneumoniaMNIST)

| Configuration | Quality Encoder ($d$) | Loss Formulation | Top-1 Accuracy | Macro-F1 | Specificity | Sensitivity | ROC-AUC | Status |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Config 1: Static Baseline** | None | Cross-Entropy ($\epsilon=0.1$) | 79.65% | 75.72% | 52.56% | 95.90% | 89.29% | **AUTHORITATIVE** |
| **Config 2: Adaptive w/o QE** | None ($d=0$) | Cls + Entropy + Consist | 71.25% | 62.53% | 29.49% | 97.95% | 85.24% | **AUTHORITATIVE** |
| **Config 3: Adaptive + QE (Cls Only)** | Active ($d=16$) | Classification Only | 64.50% | 46.97% | 8.97% | 100.0% | 90.76% | **AUTHORITATIVE** |
| **Config 4: Adaptive + QE + Entropy** | Active ($d=16$) | Cls + Entropy Regularization | 69.50% | 57.89% | 21.79% | 100.0% | 90.90% | **AUTHORITATIVE** |
| **Config 5: Full Proposed Model** | Active ($d=16$) | Cls + Entropy + Consistency | **82.53%** | **79.70%** | **60.26%** | **95.90%** | **89.96%** | **AUTHORITATIVE** |

---

## Table 5: Controlled Physical Robustness & Directional Routing Shifts

| Dataset Benchmark | Clean Laplacian Variance | Degraded Laplacian Variance | Clean FFT HFER | Degraded FFT HFER | Stage Evaluated | Mean Shift ($\Delta\alpha$) | % Samples Shifted to Global Context ($\beta \uparrow$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **PneumoniaMNIST** | 0.018400 | 0.002200 | 0.004200 | 0.001000 | Stage 2<br>Stage 3 | $-1.45 \times 10^{-4}$<br>$-3.82 \times 10^{-4}$ | **100.0%**<br>**98.24%** |
| **PathMNIST** | 0.022999 | 0.022404 | 0.002001 | 0.001753 | Stage 2 | $-2.00 \times 10^{-5}$ | **92.00%** |
| **RetinaMNIST** | 0.061641 | 0.061390 | 0.000080 | 0.000054 | Stage 2 | $-8.50 \times 10^{-6}$ | 48.00% |
| **Canine-ThoracicXray** | 0.070355 | 0.026941 | 0.010712 | 0.004035 | Stage 1 | $-2.34 \times 10^{-5}$ | **96.48%** |

---

## Table 6: Model D Hierarchical Router Telemetry Across Benchmarks

| Benchmark Dataset | Stage | Mean $\alpha$ (Local) | Mean $\beta$ (Global) | Std $\alpha$ | Median $\alpha$ | $[\min, \max] \alpha$ | Routing Entropy $H(p)$ | Sum Check ($\alpha+\beta=1.0$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **PneumoniaMNIST** | Stage 1<br>Stage 2<br>Stage 3<br>Stage 4 | 0.5012<br>0.5014<br>0.5049<br>0.5032 | 0.4988<br>0.4986<br>0.4951<br>0.4968 | $\pm 0.0007$<br>$\pm 0.0004$<br>$\pm 0.0009$<br>$\pm 0.0004$ | 0.5012<br>0.5014<br>0.5048<br>0.5032 | $[0.4996, 0.5028]$<br>$[0.5007, 0.5025]$<br>$[0.5016, 0.5064]$<br>$[0.5022, 0.5038]$ | 0.6931 nats<br>0.6931 nats<br>0.6931 nats<br>0.6931 nats | **PASSED**<br>**PASSED**<br>**PASSED**<br>**PASSED** |
| **Canine-ThoracicXray** | Stage 1<br>Stage 2<br>Stage 3<br>Stage 4 | 0.5017<br>0.4990<br>0.5003<br>0.5012 | 0.4983<br>0.5010<br>0.4997<br>0.4988 | $\pm 0.0001$<br>$\pm 0.0003$<br>$\pm 0.0001$<br>$\pm 0.0000$ | 0.5017<br>0.4989<br>0.5003<br>0.5012 | $[0.5014, 0.5019]$<br>$[0.4985, 0.4999]$<br>$[0.5000, 0.5005]$<br>$[0.5011, 0.5013]$ | 0.6931 nats<br>0.6931 nats<br>0.6931 nats<br>0.6931 nats | **PASSED**<br>**PASSED**<br>**PASSED**<br>**PASSED** |

---

## Table 7: Veterinary Canine Thoracic Radiography Detailed Diagnosis

| Diagnostic Class Index & Name | Test Support ($N$) | Model A (Baseline) F1 | Model D (Adaptive) F1 | Delta ($\Delta\text{F1}$) | Diagnostic Impact |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Class 0: Normal Canine Radiograph** | 115 | 74.68% | **76.71%** | **$+2.03\%$** | Improved normal identification |
| **Class 1: Canine Cardiomegaly** | 42 | 0.00% | **18.75%** | **$+18.75\%$** | Mitigates baseline class collapse |
| **Class 2: Canine Microcardia** | 42 | 16.67% | 0.00% | $-16.67\%$ | Trade-off on small sub-cohort |
| **Overall Macro Average** | 199 | 30.45% | **31.82%** | **$+1.37\%$** | Improved average diagnostic balance |

---

## Table 8: Computational Complexity & Parameter Overhead

| Architectural Configuration | Total Parameters | Checkpoint Binary Size | Relative Parameter Overhead | Memory-Efficient Attention Mechanism |
| :--- | :---: | :---: | :---: | :--- |
| **Model A (Baseline MedViTV2)** | 7,082,960 (7.08M) | ~85.3 MB | 0.00% (Reference) | Standard Scaled Dot-Product Attention |
| **Model D (Proposed Adaptive)** | 7,175,656 (7.18M) | ~86.5 MB | **+1.31% (+92,696 params)** | PyTorch Native `F.scaled_dot_product_attention` |
