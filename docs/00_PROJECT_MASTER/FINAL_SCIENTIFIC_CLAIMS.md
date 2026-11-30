# Final Scientific Claims & Demarcation Document
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2
**Date:** September 13, 2026  
**Status:** AUDITED, FROZEN, AND THESIS-READY  

---

## 1. Context and Purpose

This document establishes the exact boundaries of what this research **demonstrates**, what is **supported by empirical evidence**, what remains **plausible but not proven**, and what is explicitly **not claimed**.

---

## 2. Category A: Directly Demonstrated Claims (Mathematically & Experimentally Verified)

These claims are proven directly by reproducible unit tests, deterministic mathematical invariants, and codebase execution:

1. **Unity Invariant of Dynamic Routing:**
   For all inputs $x$ and all stages $l \in \{1, 2, 3, 4\}$, the routing weights satisfy:
   $$\alpha^l + \beta^l = 1.0, \quad \alpha^l \in (0, 1), \quad \beta^l \in (0, 1)$$
   Verified across 100% of samples in all 6 datasets with error $< 10^{-6}$.
2. **Differentiable Quality Embedding Integration:**
   The Quality Encoder extracts physical signal properties (Laplacian variance, FFT High-Frequency Energy Ratio) and lightweight CNN spatial features to produce a $d \in \mathbb{R}^{16}$ vector without domain, species, or metadata tags.
3. **Healthy Backpropagation Gradient Flow:**
   The routing MLPs and Quality Encoder receive non-zero, healthy gradients throughout training across all 4 stages (mean gradient norms: Stage 1 = $0.0357$, Stage 2 = $0.0029$, Stage 3 = $0.00165$, Stage 4 = $0.00198$, QE = $0.00078$).
4. **Minimal Parameter Overhead:**
   The proposed routing mechanism adds exactly 92,696 parameters (+1.31% overhead relative to the 7.08M baseline).
5. **Domain-Agnostic Execution:**
   The identical model architecture, loss function, and training engine execute directly on both human and genuine veterinary medical images (*Canis lupus familiaris*) without requiring human/veterinary indicators, species tags, or domain embeddings.
6. **Multi-Branch Explainability Separation:**
   Multi-Branch Grad-CAM successfully computes isolated local activations ($\text{CAM}_{\text{local}}$ via DiNA), global activations ($\text{CAM}_{\text{global}}$ via MHCA/KAN), and adaptively fused activations ($\text{CAM}_{\text{fused}}$).

---

## 3. Category B: Supported by Empirical Evidence

These claims are supported by rigorous experimental trends across the 6 evaluated benchmarks:

1. **Macro-F1 Diagnostic Improvements:**
   Model D outperforms Model A in Macro-F1 across 5 out of 6 benchmarks:
   - PneumoniaMNIST: **+3.98%** (75.72% $\to$ 79.70%)
   - DermaMNIST: **+1.00%** (14.59% $\to$ 15.59%)
   - RetinaMNIST: **+10.98%** (23.01% $\to$ 33.99%)
   - PathMNIST: **+7.08%** (39.50% $\to$ 46.58%)
   - Canine-ThoracicXray: **+1.37%** (30.45% $\to$ 31.82%)
2. **Directional Degradation Adaptation:**
   When subjected to physical high-frequency blur, the early routing stages dynamically shift weight toward global context ($\Delta\alpha < 0, \beta \uparrow$):
   - In Canine Thoracic Radiography, **96.48%** of test samples in Stage 1 shifted toward the global context branch under blur.
   - In PneumoniaMNIST, **100%** of test samples in Stage 2 shifted toward global context under blur.
3. **Necessity of Quality Encoder & Composite Loss:**
   Ablation on PneumoniaMNIST demonstrated that removing the Quality Encoder ($d=0$) reduced Macro-F1 from 79.70% to 62.53% ($\Delta = -17.17\%$), and training without entropy/consistency regularization caused majority-class collapse (Macro-F1 = 46.97%).
4. **Minority Class Learning in Veterinary Imaging:**
   On the imbalanced Canine Thoracic Radiography dataset, Model A collapsed completely on severe pathology (Cardiomegaly Class 1 F1 = 0.00%), while Model D successfully learned discriminatory representations for Cardiomegaly (Class 1 F1 = 18.75%).

---

## 4. Category C: Plausible But Not Proven (Hypotheses Requiring Further Large-Scale Validation)

1. **Universal Multi-Scale Advantage:**
   While large gains on PathMNIST (+7.08% F1) and RetinaMNIST (+10.98% F1) suggest that adaptive routing is most effective when diagnostic hallmarks exist simultaneously at microscopic and organ scales, full causal verification across dozens of anatomical sites is not proven.
2. **Transferability to 3D Volumetric Imaging:**
   The architecture is verified on 2D planar images and 2D slices. While theoretically extensible to 3D via slice aggregation, 3D volumetric tensor routing is not empirically proven here.
3. **Zero-Shot Modality Robustness:**
   While the model adapts to Gaussian blur and sensor noise, adaptation to complex artifacts like metal streak artifacts or motion ghosting in MRI remains plausible but unverified.

---

## 5. Category D: Explicit Non-Claims & Boundaries

To preserve strict academic integrity, the following are **EXPLICITLY NOT CLAIMED**:

1. **NO Universal Superiority:** We do *not* claim Model D outperforms baselines on every metric or every dataset (e.g., ChestMNIST multi-label AUC was lower on default thresholds; Veterinary overall accuracy was -0.50% lower).
2. **NO Clinical Validation:** We do *not* claim clinical diagnostic equivalence, FDA/CE readiness, or deployment readiness in human or veterinary clinical practice.
3. **NO Guaranteed Veterinary Generalization:** We do *not* claim that training on human data enables zero-shot generalization to all animal species without fine-tuning.
4. **NO "Understanding" of Degradation:** The router does not have cognitive semantic understanding; it responds systematically to statistical physical gradients in feature space.

---

## 6. Official Thesis Novelty Statement

> **"The primary proposed contribution of this thesis is Input-Adaptive Local–Global Feature Routing for MedViTV2, a hybrid architecture that dynamically modulates the fusion between Dilated Neighborhood Attention (local branch) and KAN-enhanced Self-Attention (global branch) conditioned on intermediate spatial representations and an unsupervised 16-dimensional physical degradation embedding, operating in a strictly domain-agnostic manner across heterogeneous human and veterinary imaging benchmarks."**
