<<<<<<< HEAD
# MedViTV2: Input-Adaptive Local–Global Feature Routing for Robust Medical Computer Vision

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://python.org)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.2+-ee4c2c.svg)](https://pytorch.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61dafb.svg)](https://reactjs.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An architectural implementation of **Input-Adaptive Local–Global Feature Routing for MedViTV2**, combining:
1. **Layer A (Core ML Novelty)**: Degradation-aware dynamic gating between **Local Feature Perception (DiNA + LFFN)** and **Global Feature Perception (KAN + MHCA/E-MHSA)**, conditioned on Laplacian variance and 2D FFT High-Frequency Energy Ratio (HFER) descriptors.
2. **Layer B (Universal Medical Diagnostic Platform)**: Multi-format medical ingestion (`DICOM`, `NIfTI`, `PDF`, `TIFF`, `PNG`/`JPEG`), species-conditioned label spaces (Human vs. Veterinary), clinical knowledge base lookups, multi-branch Grad-CAM explainer, and automated PDF medical report generator.

---

## Comprehensive Project Documentation

The complete architectural specifications, experimental audits, thesis blueprints, and stage-by-stage verification reports are structured under the [`docs/`](docs/) directory:

- **[Master Documentation Index](docs/README.md)** — Central documentation hub across all phases (Phase 0 to Stage 7.5).
- **[Project Phase Timeline](docs/00_PROJECT_MASTER/PROJECT_PHASE_TIMELINE.md)** — End-to-end chronological progression roadmap.
- **[Master Implementation Status](docs/00_PROJECT_MASTER/DOCUMENTATION_STATUS.md)** — Live audit, implementation, and regression registry.
- **[Authoritative Results Registry](docs/00_PROJECT_MASTER/AUTHORITATIVE_RESULTS_REGISTRY.md)** — Empirical benchmark results across all modalities.
- **[Thesis Research Blueprint](docs/00_PROJECT_MASTER/THESIS_RESEARCH_BLUEPRINT.md)** — Academic thesis roadmap and chapter specifications.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                           LAYER A — CORE ML NOVELTY (Thesis)                            │
│                                                                                         │
│   Input Image I ────► QualityEncoder(I) ────► Degradation Embedding d                   │
│         │                                                                               │
│         ▼                                                                               │
│   Patch Stem ──► Stage l:                                                               │
│                   ├── Local Feature Perception (LFP):  F_L = LFFN(DiNA(LN(X)))          │
│                   ├── Global Feature Perception (GFP): F_G = KAN(MHCA(E-MHSA(LN(X))))   │
│                   └── Adaptive Router: z = [GAP(F_L) ; GAP(F_G) ; d]                    │
│                                        [α, β] = Softmax(MLP(z))                         │
│                                        F_adaptive = α·F_L + β·F_G                       │
│                                                                                         │
│   Classification ──► ŷ = Softmax(SpeciesConditionedHead_KAN(X_L+1))                     │
│   Explainability ──► Multi-Branch Grad-CAM (F_L vs F_G vs F_adaptive)                    │
└─────────────────────────────────────────────┬───────────────────────────────────────────┘
                                              │ (ŷ, confidence, [α, β], CAMs)
                                              ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                      LAYER B — APPLICATION & CLINICAL PLATFORM                          │
│                                                                                         │
│   Multi-Format Ingestion Engine (DICOM windowing, NIfTI 3D slicing, PDF report parser) │
│   Pathology Knowledge Base (Clinical Etiology, Causative Pathogens, Anatomical Region)  │
│   Automated PDF Clinical Report Generation with Telemetry Overlay                       │
│   Modern Webflow-Grade React Dashboard with Live Blur/Robustness Simulation             │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Key Mathematical Formulations

### 1. Differentiable Degradation Quality Embedding ($d \in \mathbb{R}^{d_{\text{deg}}}$)
- **Laplacian Variance Sharpness**:
  $$\sigma_{\nabla^2}^2 = \text{Var}(\nabla^2 I)$$
- **2D FFT High-Frequency Energy Ratio (HFER)**:
  $$\text{HFER} = \frac{\sum_{r > r_0} |F(u, v)|^2}{\sum |F(u, v)|^2 + \epsilon}$$
- **Degradation Embedding Projection**:
  $$d = \text{LayerNorm}(\text{MLP}([\sigma_{\nabla^2}^2 ; \text{HFER} ; \text{ConvQuality}(I)]))$$

### 2. Per-Stage Dynamic Routing & Feature Fusion
For hierarchical stage $l \in \{1, \dots, L\}$:
$$s_L^l = \text{GAP}(F_L^l), \quad s_G^l = \text{GAP}(F_G^l)$$
$$z^l = [s_L^l ; s_G^l ; d]$$
$$[\alpha^l, \beta^l] = \text{Softmax}(\text{MLP}_{\text{router}}^l(z^l)), \quad \alpha^l + \beta^l = 1$$
$$F_{\text{adaptive}}^l = \alpha^l F_L^l + \beta^l F_G^l$$

### 3. Composite Training Objective
$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{cls}} + \lambda_1 \mathcal{L}_{\text{entropy}} + \lambda_2 \mathcal{L}_{\text{consistency}} + \lambda_3 \mathcal{L}_{\text{gradcam}}$$
where:
- $\mathcal{L}_{\text{entropy}} = -\frac{1}{L} \sum_{l=1}^L H(\alpha^l, \beta^l)$ prevents trivial router collapse.
- $\mathcal{L}_{\text{consistency}} = D_{\text{KL}}(\hat{y}(I) \parallel \hat{y}(I_{\text{blur}}))$ enforces diagnostic robustness across degradations.

---

## Directory Structure

```
MedViT-FYP/
├── ml_core/                          # Layer A: Core ML Novelty & Backbone
│   ├── backbone/
│   │   ├── dina.py                   # Dilated Neighborhood Attention & LFFN
│   │   ├── kan.py                    # Kolmogorov-Arnold Network & Attention (MHCA / E-MHSA)
│   │   └── medvitv2.py               # Hierarchical MedViTV2 with Adaptive Routers
│   ├── router/
│   │   ├── quality_encoder.py        # Laplacian variance, 2D FFT HFER & Quality Conv
│   │   ├── adaptive_router.py        # Per-stage dynamic router MLP & feature fusion
│   │   └── conditioned_head.py       # Species-conditioned KAN classification head
│   ├── explainability/
│   │   └── gradcam.py                # Multi-branch Grad-CAM (Local vs Global vs Fused)
│   ├── degradation/
│   │   └── synthetic_blur.py         # Gaussian, Motion, Defocus blur generators
│   ├── losses/
│   │   └── composite_loss.py         # Cls loss + Entropy reg + Consistency loss
│   └── benchmarking/
│       └── profiler.py               # FLOPs, parameter count, latency & ablation runner
├── backend/                          # Layer B: Clinical Backend & Ingestion
│   ├── ingestion/
│   │   └── file_parsers.py           # DICOM (.dcm), NIfTI (.nii/.gz), PDF, TIFF, PNG parsers
│   ├── knowledge_base/
│   │   ├── kb_data.json              # Curated disease etiology, pathogens & anatomy taxonomy
│   │   └── kb_service.py             # Knowledge lookup engine
│   ├── reporting/
│   │   └── report_generator.py       # PDF & HTML clinical diagnostic report generator
│   └── api/
│       └── main.py                   # FastAPI REST API
├── frontend/                         # Modern Webflow-Inspired React Web App
│   ├── src/
│   │   ├── components/               # UI components (Studio, Telemetry, CAM, Blur slider, Report)
│   │   ├── styles/index.css          # Glassmorphic design system
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   └── package.json
├── tests/                            # Automated PyTest test suite
│   ├── test_ml_core.py               # ML backbone, router, and loss unit tests
│   └── test_ingestion.py             # Ingestion & knowledge base unit tests
└── requirements.txt                  # Python dependencies
```

---

## Quickstart & Execution

### 1. Run Automated Test Suite
```bash
pytest tests/ -v
```

### 2. Start FastAPI Backend Server
```bash
uvicorn backend.api.main:app --reload --port 8000
```
Backend API will be live at `http://localhost:8000` with Swagger docs at `http://localhost:8000/docs`.

### 3. Start React Frontend Development Server
```bash
cd frontend
npm run dev
```
Access the interactive web studio at `http://localhost:5173`.

---

## Phase 1 Empirical Benchmark Results (PneumoniaMNIST)

> [!NOTE]
> All metrics below are genuine empirical results from executed training runs on the official PneumoniaMNIST test set (624 test images), trained using AdamW, CosineAnnealingLR, and evaluated with independent checkpoint loading.

| Model Architecture | Head Type | Test Accuracy | Macro-F1 | Binary-F1 | Sensitivity (Recall) | Specificity | ROC-AUC | Checkpoint |
|---|---|---|---|---|---|---|---|---|
| **Model A (Baseline MedViTV2)** | Generic Head | **79.65%** | **75.72%** | **85.49%** | 95.90% | 52.56% | 89.29% | `checkpoints/medvitv2_baseline_pneumoniamnist_best.pth` |
| **Model D (Proposed Adaptive)** | Generic Head | **82.53%** | **79.70%** | **87.28%** | 95.90% | **60.26%** | **89.96%** | `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` |

*Note: Pre-experimental design target matrices previously shown in mock templates were architectural place-holders and are superseded by genuine empirical evaluations above.*
=======
# Medclone

Repository initialized. Project source will be added in the next push.
>>>>>>> 3e1cdf753f796af23fe75636fd4745b54028cc05
