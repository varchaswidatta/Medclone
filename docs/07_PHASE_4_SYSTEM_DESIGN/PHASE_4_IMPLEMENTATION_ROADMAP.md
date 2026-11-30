# Phase 4 — Implementation Roadmap & Execution Sequence
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Document Type:** Phased Engineering Roadmap & Step-by-Step Implementation Guide  
**Status:** Frozen Design (Phase 4 System Design Blueprint)

---

## 1. Executive Summary & Implementation Principles

This roadmap provides a strict, step-by-step engineering execution plan for building the **MedViTV2 Clinical Decision Support Application** locally. 

### Core Rules for Subsequent Implementation:
1. **Zero ML Modification:** The research core (`ml_core/`), trained checkpoints (`checkpoints/`), and historical experimental outputs are strictly immutable.
2. **Local-First Architecture:** All services, persistence layers, and inference pipelines run on a standard local workstation without requiring cloud infrastructure.
3. **Test-Driven Progression:** Each stage requires passing verification tests before proceeding to subsequent stages.

```mermaid
gantt
    title MedViTV2 Application Implementation Stages
    dateFormat  X
    axisFormat Stage %d
    
    section Foundation & ML Adapter
    Stage 1: Storage & Database Initialization    :active, s1, 0, 1
    Stage 2: ML Inference & Invariance Adapter     :crit, s2, 1, 2
    Stage 3: Medical Ingestion & Preprocessing     :s3, 2, 3
    
    section Core Services & API
    Stage 4: Multi-Branch Grad-CAM Engine          :s4, 3, 4
    Stage 5: FastAPI Application & Endpoints       :s5, 4, 5
    Stage 6: ReportLab PDF Compilation Engine      :s6, 5, 6
    
    section Clinical Frontend & E2E
    Stage 7: React/Vite Clinical Workstation UI    :s7, 6, 7
    Stage 8: Comprehensive Local Testing & QA      :crit, s8, 7, 8
    Stage 9: Final Sign-off & Thesis Mapping       :s9, 8, 9
```

---

## 2. Detailed Step-by-Step Execution Sequence

---

### Stage 1: Foundation, Local Storage & Database Initialization
* **Objectives:**
  1. Create the local storage directory hierarchy (`storage/uploads/`, `storage/processed/`, `storage/explanations/`, `storage/reports/`, `storage/logs/`).
  2. Implement SQLAlchemy ORM models matching `PHASE_4_DATABASE_DESIGN.md` (`User`, `Case`, `Upload`, `Prediction`, `RoutingTelemetry`, `QualityMetric`, `Explanation`, `ClinicalReport`, `DoctorFeedback`, `AuditLog`).
  3. Initialize SQLite database schema (`medvit_clinical.db`) and seed default clinician/admin accounts.
* **Verification Gate:**
  * Run database initialization script; verify all 10 tables exist and test CRUD operations on `User` and `Case` models.

---

### Stage 2: Frozen Model & ML Inference Service Integration
* **Objectives:**
  1. Build `backend/ml/inference_service.py` to wrap `ml_core.models.medvit_routing.MedViTV2_Adaptive`.
  2. Implement checkpoint registry loader reading from `checkpoints/best_checkpoint.pt`.
  3. Enforce the inference output contract (logits, class probabilities, $\|d\|_2$, $\alpha$, $\beta$).
  4. Ensure strict float precision and verify $|\alpha + \beta - 1.0| < 10^{-6}$.
* **Verification Gate:**
  * Execute `test_research_invariance.py`; assert zero numerical drift compared to `AUTHORITATIVE_RESULTS_REGISTRY.md` and 100% pass rate across historical tests (43/43).

---

### Stage 3: Medical Ingestion & Preprocessing Pipeline
* **Objectives:**
  1. Build `backend/imaging/validator.py` for file sanitization, MIME/magic verification, and size checks.
  2. Implement `backend/imaging/dicom_parser.py` using `pydicom` to extract 2D frames and apply Hounsfield Unit (HU) windowing.
  3. Implement `backend/imaging/nifti_parser.py` using `nibabel` for 2D slice selection.
  4. Build `backend/imaging/preprocessor.py` for $224 \times 224$ aspect-preserving resizing and ImageNet normalization.
* **Verification Gate:**
  * Ingest sample PNG, JPEG, DICOM, and NIfTI files; assert output tensors are exactly $1 \times 3 \times 224 \times 224$ with correct normalized values.

---

### Stage 4: Multi-Branch Grad-CAM Service
* **Objectives:**
  1. Integrate `ml_core.explainability.gradcam.MultiBranchGradCAM` into `backend/ml/gradcam_service.py`.
  2. Register forward/backward hooks on the frozen local branch (`local_branch.layers[-1]`) and global branch (`global_branch.layers[-1]`).
  3. Compute Local CAM, Global CAM, and Adaptive Fused CAM ($\alpha \cdot \text{CAM}_{\text{local}} + \beta \cdot \text{CAM}_{\text{global}}$).
  4. Render and save the 4-tuple comparison PNGs to `storage/explanations/{analysis_id}/`.
* **Verification Gate:**
  * Run Grad-CAM service on test image; verify 4 valid image files are created and heatmap values are strictly in range $[0.0, 1.0]$.

---

### Stage 5: Backend REST API Implementation
* **Objectives:**
  1. Implement FastAPI application factory with CORS middleware, JWT auth handlers, and exception handlers.
  2. Implement API routers:
     * `auth.py`: Login, token refresh, user profile.
     * `cases.py`: Case creation, list, detail, status updates.
     * `images.py`: Multipart image upload, DICOM metadata retrieval.
     * `analysis.py`: Synchronous inference execution, routing telemetry retrieval.
     * `feedback.py`: Doctor feedback submission, concordance logging.
     * `reports.py`: PDF report compilation trigger and download.
     * `audit.py`: Admin audit trail viewer.
* **Verification Gate:**
  * Run `pytest backend/tests/test_api_integration.py`; assert all HTTP status codes (200, 201, 400, 403, 404, 422) behave as specified in `PHASE_4_API_SPECIFICATION.md`.

---

### Stage 6: ReportLab PDF Compilation Engine
* **Objectives:**
  1. Build `backend/reports/pdf_generator.py` using ReportLab Platypus.
  2. Implement custom `NumberedCanvas` with dynamic header, footer, and draft watermark.
  3. Assemble the 2-page flowable story: Metadata $\to$ Diagnostic Callout $\to$ Routing Telemetry $\to$ Quad-CAM Figures $\to$ Clinician Attestation $\to$ Disclaimers.
  4. Implement report versioning ($v1.0 \to v1.1 \to v2.0$) and compute SHA-256 file hashes.
* **Verification Gate:**
  * Generate report for sample case; verify PDF compiles without error, is strictly 2 pages long, and contains all required images and signatures.

---

### Stage 7: Clinical Frontend Application (React 18 + Vite)
* **Objectives:**
  1. Refactor/build frontend application components under `frontend/src/`.
  2. Build Core Clinical UI components:
     * `StudioView`: Medical dropzone, DICOM frame selector, Analysis trigger.
     * `QuadCamViewer`: Interactive $2 \times 2$ attention heatmap inspector with overlay blend controls.
     * `RoutingTelemetryGauge`: Animated dual-channel $\alpha/\beta$ contribution meter.
     * `DoctorReviewModal`: Structured clinician agreement, classification override, and notes entry.
     * `ReportViewer`: PDF previewer with download and version history.
     * `CaseHistoryTable`: Patient study registry with status badges and filters.
* **Verification Gate:**
  * Launch Vite dev server (`npm run dev`); verify clean navigation across all views with zero console errors.

---

### Stage 8: Comprehensive Local Testing & Quality Assurance
* **Objectives:**
  1. Execute Tier 1 Unit Tests (Backend and Imaging).
  2. Execute Tier 2 API Integration Tests.
  3. Execute Tier 3 End-to-End browser test (Full clinical workflow from login to PDF download).
  4. Perform security audit (path traversal injection tests, invalid magic bytes, RBAC boundary checks).
* **Verification Gate:**
  * 100% test pass rate across all test suites ($\ge 85\%$ backend test coverage).

---

### Stage 9: Final Thesis Documentation & Sign-off
* **Objectives:**
  1. Capture high-resolution screenshots and diagrams for Thesis Chapter 6 (*System Design and Implementation*).
  2. Document local startup instructions in `README.md`.
  3. Prepare Phase 5 Completion Report.
* **Verification Gate:**
  * Final audit sign-off.
