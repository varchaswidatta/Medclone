# Phase 3 Supported Scientific Claims & Thesis Boundary Document
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2

---

## 1. Official Scientific Claims Supported by Empirical Evidence

The following claims are directly verified by the code implementation, deterministic test suite, and experimental artifacts in the repository:

### Claim 1: Architecture Formulation & Input-Adaptive Fusion
> **"The proposed method introduces an input-adaptive local–global feature routing mechanism into MedViTV2 that dynamically computes per-stage convex fusion weights $[\alpha^l, \beta^l]$ conditioned on intermediate spatial representations and an unsupervised 16-dimensional physical degradation embedding."**
- *Verification:* Verified via unit tests (`test_model_d_adaptive_veterinary_forward_and_routing`), mathematical identity checks ($\alpha + \beta = 1.0$, error $< 10^{-6}$), and zero-metadata gating code in `ml_core/router/adaptive_router.py`.

### Claim 2: Unsupervised Quality Representation Integration
> **"The router incorporates physical image signal metrics (Laplacian high-frequency variance and 2D FFT High-Frequency Energy Ratio) alongside learned convolutional descriptors into a 16-dimensional embedding $\mathbf{d} \in \mathbb{R}^{16}$ without requiring domain, species, or patient metadata."**
- *Verification:* Verified via `ml_core/router/quality_encoder.py` and diagnostic gradient backpropagation checks (mean gradient norm $0.00078$).

### Claim 3: Directional Degradation Routing Shifts
> **"Controlled physical degradation experiments provide empirical evidence that the routing mechanism systematically reduces local branch contribution ($\Delta\alpha < 0$) and increases relative global branch reliance ($\beta \uparrow$) when high-frequency localized features are attenuated by blur."**
- *Verification:* Verified on PneumoniaMNIST (100% of samples in Stage 2 with $\Delta\alpha < 0$), PathMNIST (92% with $\Delta\alpha < 0$), and Canine Thoracic Radiography (96.48% with $\Delta\alpha < 0$).

### Claim 4: Component Synergy via Ablation
> **"Ablation experiments on PneumoniaMNIST demonstrate that both the image-derived quality embedding and the regularized composite objective (combining maximal-entropy anti-collapse regularization and degradation consistency loss) are necessary for stable optimization and superior diagnostic performance."**
- *Verification:* Verified in `ablation_study_summary.json` (removing QE drops F1 by $-17.17\%$; omitting entropy/consistency causes majority-class collapse).

### Claim 5: Performance Gains Across Heterogeneous Modalities
> **"The proposed model demonstrates improvements in Macro-F1 across 5 out of 6 heterogeneous medical image classification benchmarks (+1.00% to +10.98% $\Delta\text{F1}$), with the largest relative improvements observed on tasks with intricate multi-scale tissue morphology (RetinaMNIST and PathMNIST)."**
- *Verification:* Verified in `AUTHORITATIVE_RESULTS_REGISTRY.md` and raw result JSONs (`phase2b_results.json`, `metrics.json`).

### Claim 6: Cross-Species Domain-Agnostic Validation
> **"The veterinary experiment provides preliminary empirical evidence that the identical architecture can operate directly on genuine non-human radiographs (*Canis familiaris*) without explicit domain or species metadata, mitigating baseline majority-class collapse on severe pathology (Cardiomegaly F1 increased from 0.00% to 18.75%)."**
- *Verification:* Verified in `experiments/veterinary/veterinary_results.json` and `VETERINARY_VALIDATION_REPORT.md`.

---

## 2. Explicit Negative Findings & Transparent Scientific Boundaries

To preserve strict academic honesty, the thesis must explicitly highlight the following non-claims:

### Non-Claim 1: NO Universal Superiority
- *Observation:* Model D does **not** outperform the baseline across every metric. On ChestMNIST multi-label evaluation, Macro-AUC was lower under default thresholds; on Canine Thoracic Radiography, overall accuracy was $-0.50\%$ lower despite improved Macro-F1 and minority disease detection.

### Non-Claim 2: NO Clinical Diagnostic Readiness
- *Observation:* The research evaluates academic benchmark datasets (MedMNIST v2 and open-access cohorts) in a pair-programming experimental environment. It does **not** constitute a certified clinical diagnostic system, FDA/CE-cleared tool, or prospective clinical trial.

### Non-Claim 3: NO Guaranteed Cross-Species Generalization
- *Observation:* Validation on one canine thoracic radiography dataset demonstrates algorithmic domain-agnostic capability, but does **not** guarantee zero-shot generalization across all animal species, veterinary organs, or unobserved scanner manufacturers.

### Non-Claim 4: NO 3D Volumetric Processing
- *Observation:* All experiments operate on 2D planar images and slices ($224 \times 224$). Extension to 3D volumetric CT/MRI tensors requires future slice aggregation.
