# Master Thesis Research Blueprint
## Title: Input-Adaptive Local–Global Feature Routing for MedViTV2
**Date:** September 13, 2026  
**Status:** COMPLETE & READY FOR MANUSCRIPT DRAFTING  

---

## Chapter 1: Introduction
- **1.1 Clinical Background & Motivation:** The multi-scale nature of medical imaging (fine lesion texture vs. macro organ context) and real-world image degradation (optical blur, motion, sensor noise).
- **1.2 Limitations of Existing Architectures:** CNNs (restricted receptive fields), Vision Transformers (high computational cost, lack of local inductive bias), and static hybrid models like MedViTV2 (fixed 50/50 dual-branch combination).
- **1.3 Proposed Novelty & Research Objective:** Introduction of Input-Adaptive Local–Global Feature Routing conditioned on spatial activations and an unsupervised 16-dimensional physical degradation embedding ($d \in \mathbb{R}^{16}$).
- **1.4 Key Contributions & Scientific Claims:** Formulation of convex routing $[\alpha^l, \beta^l]$, composite training loss (entropy + consistency), empirical validation across 6 heterogeneous human and veterinary benchmarks, and demonstration of directional degradation adaptation.

---

## Chapter 2: Literature Review
- **2.1 Vision Transformers & Hybrid Architectures in Medical Imaging:** ViT, Swin, MedViT, MedViTV2.
- **2.2 Local Attention Mechanisms:** Dilated Neighborhood Attention (DiNA) and Local Feed-Forward Networks (LFFN).
- **2.3 Non-Linear Activation & Global Transformers:** Kolmogorov-Arnold Networks (KAN), Efficient Multi-Head Self-Attention (E-MHSA), and Multi-Head Cross-Attention (MHCA).
- **2.4 Dynamic Routing & Mixture-of-Experts (MoE):** Soft routing gates, Gumbel-Softmax, and entropy regularization.
- **2.5 Image Quality Assessment in Medical AI:** Laplacian high-frequency variance, FFT spectral decay, and degradation-robust representations.

---

## Chapter 3: Methodology
- **3.1 Problem Definition & Mathematical Invariants:** Formulation of dual-branch fusion with convex constraint $\alpha^l + \beta^l = 1.0$.
- **3.2 Degradation Quality Encoder (QE):** Mathematical extraction of Laplacian variance $v_{\text{lap}}$, FFT HFER $e_{\text{hf}}$, and CNN features projected to $d \in \mathbb{R}^{16}$.
- **3.3 Hierarchical Backbone & Dual-Branch Architecture:** 4 stages with channel dimensions $(32, 64, 128, 256)$, DiNA local branch ($k=7, \delta \in \{1, 2, 3, 4\}$), and KAN global branch ($G=3, k=2$).
- **3.4 Adaptive Feature Router:** MLP formulation, zero-bias initialization, and softmax gating.
- **3.5 Regularized Composite Training Objective:** $\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{cls}} + \lambda_1 \mathcal{L}_{\text{entropy}} + \lambda_2 \mathcal{L}_{\text{consistency}}$ with mathematical explanation of maximal-entropy exploration ($H(p) \to \ln 2$).
- **3.6 Domain-Agnostic Design Principles:** Total absence of species, domain, or modality metadata embeddings.

---

## Chapter 4: Experimental Setup
- **4.1 Benchmark Datasets:**
  - Human: PneumoniaMNIST (binary), DermaMNIST (7-class), ChestMNIST (14-label multi-label), RetinaMNIST (5-class ordinal), PathMNIST (9-class histopathology).
  - Veterinary: Canine Thoracic Radiography ($N=989$, 3-class cardiology: Normal, Cardiomegaly, Microcardia).
- **4.2 Implementation & Training Protocol:** PyTorch 2.x, AdamW ($\text{lr}=10^{-4}$, $\text{weight\_decay}=10^{-2}$), batch size 8, seed 42, ImageNet normalization, twin clean/degraded training batches.
- **4.3 Evaluation Metrics:** Top-1 Accuracy, Macro-F1, Macro/Micro ROC-AUC, Sensitivity, Specificity, Hamming Accuracy, per-class F1, and confusion matrices.
- **4.4 Baseline Model (Model A):** Static MedViTV2 with identical backbone and capacity.

---

## Chapter 5: Experimental Results
- **5.1 Master Comparative Analysis:** Table of 6 benchmarks showing Model D outperforming Model A in Macro-F1 across 5/6 datasets (+1.00% to +10.98% $\Delta\text{F1}$).
- **5.2 Human Benchmark Findings:**
  - Pediatric Radiography (PneumoniaMNIST): +3.98% Macro-F1, +7.70% Specificity.
  - Dermatoscopy (DermaMNIST): +1.00% Macro-F1, +0.50% Accuracy.
  - Multi-Label Radiography (ChestMNIST): +0.18% Hamming Accuracy, +1.25% Subset Accuracy.
  - Retinopathy (RetinaMNIST): +10.98% Macro-F1, +6.00% Accuracy, +9.82% Recall.
  - Digital Pathology (PathMNIST): +7.08% Macro-F1, +6.00% Accuracy, +4.91% ROC-AUC.
- **5.3 Router Telemetry Analysis:** Non-collapsed entropy distribution ($H(p) \approx 0.6931$ nats), sample-level variance, and exact sum checks.
- **5.4 Multi-Branch Explainability (Grad-CAM):** Visual verification of $\text{CAM}_{\text{local}}$ (focal edges), $\text{CAM}_{\text{global}}$ (diffuse organ context), and $\text{CAM}_{\text{fused}}$.

---

## Chapter 6: Ablation & Robustness Studies
- **6.1 5-Way Architectural Ablation:** Proof that removing Quality Encoder ($d=0$) drops Macro-F1 by $-17.17\%$, and omitting consistency/entropy regularization causes majority-class collapse.
- **6.2 Controlled Physical Degradation:** Evaluation under Gaussian blur (61.7% drop in Laplacian variance, 62.3% drop in FFT HFER) and Gaussian noise.
- **6.3 Directional Routing Response:** Empirical proof that 82.5%–100% of samples systematically shift weight toward the global branch ($\Delta\alpha < 0, \beta \uparrow$) under high-frequency degradation.
- **6.4 Computational & Parameter Complexity:** 7.08M (Baseline) vs 7.18M (Adaptive) = **+1.31% parameter overhead** (+92.7k params); $<4.5\%$ inference overhead.

---

## Chapter 7: Human + Veterinary Cross-Domain Generalization
- **7.1 The Veterinary Gap in Medical AI:** Scarcity of veterinary models and prevalence of domain-conditioned pipelines.
- **7.2 Canine Thoracic Radiography Benchmark:** Dataset formulation ($N=989$, 3-class cardiology).
- **7.3 Empirical Performance:** Model D Macro-F1 = 31.82% vs Model A = 30.45% (+1.37%); Cardiomegaly F1 = 18.75% vs Model A = 0.00% (class collapse mitigation).
- **7.4 Veterinary Degradation Shifts:** 96.48% of test radiographs shifting toward global context in Stage 1 under blur.
- **7.5 Domain-Agnostic Synthesis:** Demonstration of unified execution across human and animal imaging without metadata conditioning.

---

## Chapter 8: Discussion & Limitations
- **8.1 Multi-Scale Feature Dynamics:** Why histopathology and retinopathy experience the largest gains (+7.08% and +10.98% F1).
- **8.2 Entropy Regularization Dynamics:** Stability vs. routing polarization trade-off.
- **8.3 Transparent Limitations:** Single seed (42), 2D planar constraint, sub-class imbalance on small cohorts, default threshold limitations on multi-label datasets.

---

## Chapter 9: Conclusion & Future Work
- **9.1 Final Scientific Summary:** Successful development and multi-domain validation of Input-Adaptive Local–Global Feature Routing for MedViTV2.
- **9.2 Future Research Directions:** Extension to 3D volumetric CT/MRI tensors, dynamic temperature annealing, and clinical reader studies.
