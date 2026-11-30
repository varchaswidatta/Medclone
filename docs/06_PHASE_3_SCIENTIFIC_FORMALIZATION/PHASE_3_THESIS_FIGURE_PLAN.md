# Phase 3 Thesis-Ready Master Figure Plan
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2

---

## Master Figure Mapping to Verified Workspace Artifacts

| Figure # | Title & Description | Primary Thesis Purpose | Source File / Workspace Artifact Path | Figure Status |
| :---: | :--- | :--- | :--- | :---: |
| **Figure 1** | **Overall Proposed Architecture Schematic**<br>Full MedViTV2 backbone with 4 hierarchical stages, dual-branch pathways, and Quality Encoder. | Methodology (Chapter 3)<br>Architectural overview | ASCII/Vector Layout specified in Chapter 3 Methodology | **SCHEMATIC SPECIFIED**<br>*(Vector Rendering Required for LaTeX)* |
| **Figure 2** | **Input-Adaptive Feature Router Mechanism**<br>Detailed view of conditioning vector $z^l = [s_L^l, s_G^l, d]$, MLP, and Softmax gating. | Methodology (Chapter 3)<br>Mathematical routing flow | Structural Diagram specified in Chapter 3 Methodology | **SCHEMATIC SPECIFIED**<br>*(Vector Rendering Required for LaTeX)* |
| **Figure 3** | **Degradation Quality Encoder Physical Response Curves**<br>Monotonic response of Laplacian variance, FFT HFER, and feature norms across degradation severities (0–5). | Methodology & Robustness (Chapters 3 & 6) | `experiments/phase2/plots/quality_encoder_feature_curves.png` | **VERIFIED & AVAILABLE** |
| **Figure 4** | **Master Multi-Dataset Performance Comparison**<br>Bar charts comparing Model A (Baseline) vs Model D (Adaptive) across accuracy, Macro-F1, and ROC-AUC. | Results (Chapter 5)<br>Cross-domain benchmark comparison | `experiments/phase2b/plots/phase2b_multidataset_comparison.png` | **VERIFIED & AVAILABLE** |
| **Figure 5** | **5-Way Architectural Ablation Study Chart**<br>Evaluation of Configurations 1–5 on PneumoniaMNIST isolating QE, entropy, and consistency loss. | Ablation (Chapter 6)<br>Component contribution proof | `experiments/phase2/plots/ablation_study_chart.png` | **VERIFIED & AVAILABLE** |
| **Figure 6** | **Controlled Degradation & Directional Routing Shifts**<br>Clean vs degraded routing shifts ($\Delta\alpha$) demonstrating global branch prioritization under optical blur. | Robustness (Chapter 6)<br>Empirical proof of routing adaptation | `experiments/phase2b/plots/phase2b_clean_vs_degraded_shifts.png` | **VERIFIED & AVAILABLE** |
| **Figure 7** | **Multi-Branch Grad-CAM Explainability (Veterinary & Human)**<br>Isolated visual comparison: Local CAM (DiNA), Global CAM (KAN/MHCA), and Fused Adaptive CAM. | Explainability (Chapters 5 & 7)<br>Qualitative attention localization | `experiments/veterinary/plots/veterinary_gradcam_stage4.png`<br>`experiments/phase2/plots/multibranch_gradcam.png` | **VERIFIED & AVAILABLE** |
| **Figure 8** | **Veterinary Diagnostic Confusion Matrices & Class F1**<br>Canine thoracic radiograph confusion matrices and per-class F1 showing Cardiomegaly collapse mitigation. | Veterinary Validation (Chapter 7)<br>Diagnostic distribution breakdown | `experiments/veterinary/plots/veterinary_confusion_matrices.png`<br>`experiments/veterinary/plots/veterinary_per_class_f1.png` | **VERIFIED & AVAILABLE** |

---

## Detailed Captions for Thesis Manuscript

### Caption for Figure 3 (`quality_encoder_feature_curves.png`):
> **Figure 3.3:** *Physical signal response curves of the Degradation Quality Encoder across synthetic degradation severities ($0 = \text{clean}, 1..5 = \text{increasing blur}$). The differentiable Laplacian variance $\ln(1 + \text{Var}(\nabla^2 I))$ and 2D FFT High-Frequency Energy Ratio (HFER) exhibit monotonic attenuation under high-frequency degradation, providing a continuous, unsupervised signal that informs the adaptive routing MLPs without requiring external metadata.*

### Caption for Figure 4 (`phase2b_multidataset_comparison.png`):
> **Figure 5.1:** *Comparative diagnostic performance of Baseline MedViTV2 (Model A, blue) versus Proposed Adaptive MedViTV2 (Model D, green) across five human medical imaging benchmarks. Model D demonstrates consistent Macro-F1 improvements across modalities, achieving the largest relative gains on multi-scale tissue morphology tasks (RetinaMNIST +10.98% F1; PathMNIST +7.08% F1).*

### Caption for Figure 5 (`ablation_study_chart.png`):
> **Figure 6.1:** *5-Way Architectural Ablation Study on PneumoniaMNIST. Removing the Quality Encoder (Config 2) degrades Macro-F1 by $-17.17\%$, while training without entropy and consistency regularization (Config 3) results in optimization instability and majority-class collapse. The full proposed configuration (Config 5) achieves optimal balance across Accuracy (82.53%), Macro-F1 (79.70%), and Specificity (60.26%).*

### Caption for Figure 6 (`phase2b_clean_vs_degraded_shifts.png`):
> **Figure 6.2:** *Directional routing weight shifts ($\Delta\alpha = \alpha_{\text{degraded}} - \alpha_{\text{clean}}$) across hierarchical stages under controlled Gaussian blur. High-frequency degradation systematically induces $\Delta\alpha < 0$, shifting feature weight away from corrupted localized DiNA attention windows toward the broader global transformer context ($\beta \uparrow$).*

### Caption for Figure 7 (`veterinary_gradcam_stage4.png`):
> **Figure 7.1:** *Multi-Branch Grad-CAM visualizations on representative canine thoracic radiographs. The local branch ($\text{CAM}_{\text{local}}$) focuses on acute rib borders and sharp cardiac boundaries, while the global branch ($\text{CAM}_{\text{global}}$) captures broad thoracic cavity context. The adaptive fused map ($\text{CAM}_{\text{fused}}$) combines both representations to localize cardiac enlargement.*
