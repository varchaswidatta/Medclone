# PHASE 5 — STAGES 3 + 4: COMPREHENSIVE REPOSITORY OCCURRENCE AUDIT
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Current Phase:** Phase 5 (Local Application Implementation)  
**Stages Under Review:** Stage 3 (Medical Image Ingestion) & Stage 4 (Multi-Branch Grad-CAM Explainability)  
**Status:** AUDIT COMPLETE & FROZEN BOUNDARIES CONFIRMED  

---

## 1. Executive Summary

A comprehensive repository-wide occurrence audit was executed across all Python source modules, configuration files, test fixtures, and documentation to identify every instance of:
- **Stage 3 Ingestion Components:** Raster image loading (PIL/Pillow), DICOM handling (`pydicom`, tags, windowing, `MONOCHROME1/2`), NIfTI handling (`nibabel`, 3D volume slicing), magic-byte validation, MIME verification, path traversal defenses, ImageNet normalization, and tensor standardization.
- **Stage 4 Explainability Components:** Multi-Branch Grad-CAM (`MultiBranchGradCAM`), forward/backward activation hooks, gradient tracking, DiNA local branch attribution, KAN/E-MHSA global branch attribution, adaptive fused representation, heatmap interpolation, colormap overlays, and Quad-CAM artifact generation.
- **Foundational Integrations:** Stage 1 database models (`Upload`, `Prediction`, `RoutingTelemetry`, `QualityMetric`, `Explanation`), Stage 1 `StorageManager`, and Stage 2 `InferenceService` / `preprocessing_contract`.

---

## 2. Stage 3 (Ingestion & Preprocessing) Occurrence Inventory

| File Path | Component / Function | Purpose | Input / Output | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `backend/ingestion/file_parsers.py` | `MedicalFileIngestionPipeline` | Prototype file parser handling DICOM, NIfTI, PDF, and standard rasters. | `file_bytes` $\to$ `dict` with `tensor_raw`, `img_np_rgb`, `metadata` | **REFACTOR / MODULARIZE** | Refactor into dedicated modular loaders (`raster_loader.py`, `dicom_loader.py`, `nifti_loader.py`, `preprocessor.py`, `security.py`) while preserving backward-compatibility for existing tests. |
| `backend/ml/preprocessing_contract.py` | `validate_inference_tensor` | Strict Stage 2 validation enforcing `(1, 3, 224, 224)` shape and `torch.float32`. | `torch.Tensor` $\to$ `torch.Tensor` | **PROTECT / BIND** | Stage 2 frozen contract. Stage 3 canonical preprocessor directly outputs tensors validated by this function. |
| `backend/storage/storage_manager.py` | `StorageManager` | Stage 1 secure storage manager with UUID generation, SHA-256 computation, and path traversal guards. | Bytes/Path $\to$ Stored file metadata | **REUSE** | Direct reuse for storing uploads in `storage/uploads/` and explanations in `storage/explanations/`. |
| `backend/database/models.py` | `class Upload` | Stage 1 SQLAlchemy entity for physical image upload tracking and metadata. | DB Session $\to$ `Upload` instance | **REUSE** | Integrates directly with Stage 3 ingestion pipeline. |
| `ml_core/dataset.py` | `get_transforms()` | Research transform pipeline with ImageNet normalization $\mu=[0.485, 0.456, 0.406], \sigma=[0.229, 0.224, 0.225]$. | PIL Image $\to$ Normalized Tensor | **PROTECT** | Authoritative research normalization formula. Kept strictly frozen in `ml_core/`. |
| `tests/test_ingestion.py` | `test_standard_image_ingestion` | Legacy sanity test for prototype pipeline. | `bytes` $\to$ Assertion checks | **PRESERVE** | Must continue to pass 100%. |

---

## 3. Stage 4 (Multi-Branch Grad-CAM) Occurrence Inventory

| File Path | Component / Function | Purpose | Input / Output | Decision | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ml_core/explainability/gradcam.py` | `class MultiBranchGradCAM` | Core research multi-branch Grad-CAM extracting $F_{\text{local}}$ (DiNA), $F_{\text{global}}$ (KAN), and $F_{\text{adaptive}}$. | Model, Tensor $\to$ CAM maps | **PROTECT / WRAP** | Authoritative frozen research explainer. Wrap cleanly in `backend/explainability/gradcam_service.py` to add temporary gradient management without altering research code. |
| `ml_core/backbone/medvitv2.py` | `forward(..., return_intermediates=True)` | Exposes `stage_outputs` containing `F_adaptive`, `F_L`, `F_G`, `alpha`, `beta`. | Image tensor $\to$ Dict with intermediate activation maps | **PROTECT** | Frozen research architecture. Intermediate representations are read non-destructively. |
| `backend/database/models.py` | `class Explanation` | Stage 1 SQLAlchemy entity linking Grad-CAM paths to `Prediction`. | DB Session $\to$ `Explanation` instance | **REUSE** | Stage 4 explanation pipeline populates this table. |
| `backend/storage/config.py` | `STORAGE_DIRS["explanations"]` | Dedicated storage directory `storage/explanations/`. | Path configuration | **REUSE** | Target directory for generated Quad-CAM PNGs. |
| `tests/test_phase2_experiments.py` | `test_multibranch_gradcam_heatmaps` | Historical research test verifying CAM shapes and range $[0, 1]$. | Tensor $\to$ CAM assertion checks | **PROTECT** | Part of the 43 frozen historical ML regression tests. |

---

## 4. Protected vs. Extended Boundaries

### 4.1 Strictly Protected Files (ZERO Modifications Allowed)
- `ml_core/**` (All architectures, backbones, routers, losses, datasets, and research explainers)
- `checkpoints/**` (All 6 trained checkpoint weights)
- `experiments/**` (All experimental analysis and ablation scripts)
- `backend/ml/**` (Stage 2 frozen ML inference service and contracts)
- Historical test suites: `tests/test_ml_core.py`, `tests/test_phase1_pipeline.py`, `tests/test_phase2_experiments.py`, `tests/test_phase2b_experiments.py`, `tests/test_veterinary_experiments.py`.

### 4.2 Application Modules Implemented / Extended in Stages 3 + 4
- `backend/ingestion/` (Modular medical image ingestion, DICOM windowing, NIfTI slicing, security guards, canonical preprocessor)
- `backend/explainability/` (Application Grad-CAM adapter, Quad-CAM composite generator, visualization pipeline, database/storage binder)
- `tests/test_stage3_ingestion.py` (New Stage 3 test suite)
- `tests/test_stage4_explainability.py` (New Stage 4 test suite)
- `tests/test_stages3_4_golden.py` (Golden end-to-end integration test)

---

## 5. Security & Privacy Audit Findings

1. **Patient De-Identification (PHI Boundary):**
   - DICOM files contain rich metadata tags (PatientName, PatientID, PatientBirthDate).
   - The ingestion pipeline must strictly strip/isolate identifying tags. Technical parameters (Modality, BodyPart, RescaleSlope/Intercept, WindowCenter/Width) may be stored, but PHI must never enter ML tensors, explanation artifacts, logs, or database columns.
2. **Path Traversal & Ingestion Attacks:**
   - File uploads must be validated via magic bytes and MIME checks before any decoding.
   - File system storage must use UUID-based filenames and `StorageManager.resolve_safe_path()` to ensure zero directory escape.
3. **Model Weight Immutability during Explainability:**
   - Grad-CAM requires backward gradients w.r.t. target class scores.
   - All weights must remain frozen (`eval()` mode, zero parameter updates, zero optimizer steps). Checkpoint SHA-256 and parameter hashes before and after CAM computation must match with 100% bit-level precision.
