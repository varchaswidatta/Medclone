# PHASE 5 — STAGE 2: REPOSITORY OCCURRENCE AUDIT
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Current Stage:** Phase 5 — Stage 2 (Frozen ML Inference Service & Checkpoint Binding)  
**Status:** COMPLETE & AUDITED  
**Core Rule:** The research ML layer (`ml_core/`, `checkpoints/`, `experiments/`) is **FROZEN** and protected. Application adapts to model.

---

## 1. Executive Summary of Occurrence Scan

A complete repository scan was conducted across all files to identify occurrences of model architectures, inference mechanisms, checkpoint handling, preprocessing contracts, output schemas, and Grad-CAM hooks.

The repository contains three distinct domains:
1. **Frozen ML Research (`ml_core/`, `experiments/`, `checkpoints/`):** Original research implementation from Phases 1, 2, 2B, and Veterinary validation. Strictly protected and immutable.
2. **Foundational Application Persistence (`backend/storage/`, `backend/db/`):** Implemented and verified in Stage 1.
3. **Application ML Adapter Layer (`backend/ml/`):** Implemented in Stage 2 to encapsulate frozen models without modifying research code.

---

## 2. Comprehensive Occurrence Inventory

### 2.1 Model Architecture Occurrences

| File | Location | Purpose | Current User | Input | Output | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ml_core/models/medvitv2_adaptive.py` | `class MedViTV2Adaptive` | Core proposed hybrid architecture with DiNA, KAN, QualityEncoder, and AdaptiveRouters across 4 stages. | ML Research / Evaluator | `(B, 3, 224, 224)` tensor, `return_intermediates: bool` | Logits `(B, num_classes)` or Dict with intermediates | **PROTECT** | Authoritative frozen research architecture. Never modify for application convenience. |
| `ml_core/models/baseline_medvitv2.py` | `class MedViTV2Baseline` | Model A baseline architecture with fixed static weighting. | ML Research Baselines | `(B, 3, 224, 224)` tensor | Logits `(B, num_classes)` | **PROTECT** | Research baseline. Immutable. |
| `ml_core/models/dina_lfp.py` | `class DiNALocalFeatureProcessor` | Dilated Neighborhood Attention block for high-frequency local extraction. | `MedViTV2Adaptive` / `Stage` | Stage features `(B, C, H, W)` | Local features `(B, C, H, W)` | **PROTECT** | Sub-module of core research model. |
| `ml_core/models/kan_gfp.py` | `class KANGlobalFeatureProcessor` | Kolmogorov-Arnold Network global projection block. | `MedViTV2Adaptive` / `Stage` | Stage features `(B, C, H, W)` | Global features `(B, C, H, W)` | **PROTECT** | Sub-module of core research model. |
| `ml_core/models/adaptive_router.py` | `class AdaptiveLocalGlobalRouter` | 2-layer MLP generating $\alpha, \beta$ weights with softmax simplex enforcement ($\alpha+\beta=1$). | `MedViTV2Adaptive` / `Stage` | Concatenated feature summary + quality embedding $d$ `(B, 2C + 16)` | Routing weights $\alpha, \beta$ `(B, 2, 1, 1, 1)` | **PROTECT** | Core algorithmic contribution. Immutable. |
| `ml_core/models/quality_encoder.py` | `class PhysicalDegradationQualityEncoder` | Computes Laplacian variance, HFER, downsampled statistics, outputs $d \in \mathbb{R}^{16}$. | `MedViTV2Adaptive` | Image tensor `(B, 3, 224, 224)` | Degradation embedding $d \in \mathbb{R}^{B \times 16}$ | **PROTECT** | Immutable quality encoder. |

---

### 2.2 Inference & Evaluation Occurrences

| File | Location | Purpose | Current User | Input | Output | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ml_core/evaluator.py` | `class Evaluator` | Research evaluation loop computing AUC, Macro-F1, Sensitivity, Specificity. | Historical research test scripts | Test DataLoader, Model | Dict of scientific metrics | **PROTECT** | Scientific benchmark evaluation. Not suited for single-image web requests. |
| `backend/ml/inference_service.py` | `class InferenceService` | Application-side singleton service for single-image deterministic inference. | Application backend (Stage 2+) | `InferenceInput` (Tensor `(1, 3, 224, 224)`) | `InferenceResult` dataclass | **NEW / REUSE** | Safe adapter wrapping frozen research model without mutating parameters or graphs. |
| `backend/ml/preprocessing_contract.py` | `validate_inference_tensor` | Validates input tensor shape, dtype, channels, and value range. | `InferenceService` | `torch.Tensor` | Validated `torch.Tensor` | **NEW** | Enforces strict model contracts at the application boundary. |

---

### 2.3 Checkpoint & Weight Loading Occurrences

| File | Location | Purpose | Current User | Input | Output | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` | Root `checkpoints/` | Flagship PneumoniaMNIST trained weights (Acc: 82.53%, AUC: 89.96%). | Research evaluation & App Flagship | Binary file (23.4 MB) | `state_dict` | **PROTECT** | Authoritative application model checkpoint. |
| `checkpoints/medvitv2_adaptive_dermamnist_best.pth` | Root `checkpoints/` | DermaMNIST 7-class multiclass trained weights. | Research evaluation & Multi-domain registry | Binary file (23.4 MB) | `state_dict` | **PROTECT** | Authoritative multiclass checkpoint. |
| `checkpoints/phase2b/*/medvitv2_adaptive_*_best.pth` | `checkpoints/phase2b/` | ChestMNIST, RetinaMNIST, PathMNIST trained checkpoints. | Research evaluation & Multi-domain registry | Binary files | `state_dict` | **PROTECT** | Heterogeneous benchmark checkpoints. |
| `checkpoints/veterinary/medvitv2_adaptive_canine_best.pth` | `checkpoints/veterinary/` | Canine veterinary 3-class thoracic radiograph weights. | Research evaluation & Multi-domain registry | Binary file (23.4 MB) | `state_dict` | **PROTECT** | Veterinary validation checkpoint. |
| `backend/ml/checkpoint_registry.py` | `CHECKPOINT_REGISTRY` | Authoritative mapping of benchmark IDs to file paths, SHA-256 hashes, task types, classes. | Application loader & API | Benchmark key | `ModelCheckpointMetadata` | **NEW** | Enforces cryptographic integrity and prevents arbitrary path execution. |
| `backend/ml/checkpoint_loader.py` | `load_verified_checkpoint` | Loads model state dict with strict key verification and SHA-256 validation. | `InferenceService` | Model instance, Benchmark metadata | Loaded model in `eval()` mode | **NEW** | Isolates checkpoint validation logic. |

---

### 2.4 Preprocessing & Transform Occurrences

| File | Location | Purpose | Current User | Input | Output | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ml_core/dataset.py` | `get_transforms()` | PyTorch transforms for research datasets (ToTensor, Normalize with ImageNet mean/std). | Research DataLoaders | PIL Image / NumPy array | Normalized `(C, H, W)` tensor | **PROTECT** | Research preprocessing contract. |
| `backend/ml/preprocessing_contract.py` | `MODEL_INPUT_SPECS` | Constant specification of shape `(1, 3, 224, 224)`, `float32`, and normalization standard. | Application Ingestion (Stage 3) | N/A | Specification object | **NEW** | Exposes verified research contract to future Stage 3 ingestion pipeline. |

---

### 2.5 Explainability & Grad-CAM Occurrences

| File | Location | Purpose | Current User | Input | Output | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `experiments/gradcam_analysis.py` | `class MultiBranchGradCAM` | Research script for multi-branch Grad-CAM heatmap visualization. | Research paper figures | Model, target layer, image | Heatmap NumPy arrays | **PROTECT** | Research Grad-CAM implementation. |
| `backend/ml/inference_service.py` | Intermediate extraction | Captures `intermediate_features` reference for downstream Stage 4 Grad-CAM hooks. | `InferenceService` | `return_intermediates=True` | Latent activation references | **NEW** | Provides backward compatibility for Stage 4 without model modification. |

---

## 3. Summary of Component Action Plan

- **PROTECTED (No modifications permitted):**
  - `ml_core/models/*.py` (All model definitions)
  - `ml_core/losses/*.py` (Loss functions)
  - `ml_core/evaluator.py`, `ml_core/dataset.py` (Dataset and metric tools)
  - `checkpoints/**/*.pth` (All 6 trained benchmark weights)
  - `experiments/**/*.py` (All research and ablation scripts)
  - `tests/test_ml_core.py`, `tests/test_phase1_pipeline.py`, `tests/test_phase2_experiments.py`, `tests/test_phase2b_experiments.py`, `tests/test_veterinary_experiments.py` (43 Historical regression tests)

- **REUSED / INTEGRATED:**
  - `MedViTV2Adaptive` imported into `backend/ml/checkpoint_loader.py`.
  - Architecture hyper-parameters: `dims=(32, 64, 128, 256)`, `heads=(2, 2, 4, 8)`.
  - Checkpoint files verified via SHA-256.

- **NEW APPLICATION COMPONENTS CREATED (`backend/ml/`):**
  - `backend/ml/config.py`
  - `backend/ml/exceptions.py`
  - `backend/ml/schemas.py`
  - `backend/ml/preprocessing_contract.py`
  - `backend/ml/checkpoint_registry.py`
  - `backend/ml/checkpoint_loader.py`
  - `backend/ml/inference_service.py`
  - `backend/ml/__init__.py`
  - `tests/test_stage2_inference_service.py`

**Audit Conclusion:** Zero protected files were modified. The application adapter architecture strictly conforms to the frozen research baseline.
