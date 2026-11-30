# Phase 4 — Local Testing & Quality Assurance Plan
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Document Type:** Test Strategy, Test Cases, Regression Protocols & Local Verification Blueprint  
**Status:** Frozen Design (Phase 4 System Design Blueprint)

---

## 1. Executive Summary & Verification Strategy

The MedViTV2 application layer surrounding the frozen ML research model must undergo rigorous local testing to guarantee stability, security, clinical presentation accuracy, and data integrity prior to any external deployment.

This document establishes a **3-Tier Local Testing Strategy**:
1. **Tier 1: Unit Tests** (Isolated testing of image parsers, inference adapters, report generators, and security filters).
2. **Tier 2: Integration Tests** (End-to-end API workflows, database transactions, and disk I/O coordination).
3. **Tier 3: System Regression & ML Invariance Verification** (Ensuring the frozen model produces identical outputs to the audited Phase 3 research registry).

```mermaid
graph TD
    subgraph TestingPyramid [Local QA Hierarchy]
        E2E[Tier 3: E2E Clinical Workflow & ML Invariance]
        Integ[Tier 2: API & Service Integration Tests]
        Unit[Tier 1: Fast Unit Tests - Parsers, Adapters, Reports, Auth]
    end
    
    Unit --> Integ --> E2E
```

---

## 2. Test Environment & Tooling Stack

| Component | Tool / Framework | Purpose |
| :--- | :--- | :--- |
| **Backend Testing** | `pytest` + `pytest-asyncio` | Test runner for synchronous and async API endpoints and services. |
| **HTTP Client Testing** | `httpx.AsyncClient` (via `starlette.testclient`) | In-memory API request/response testing without starting a network daemon. |
| **Database Mocking** | SQLite `:memory:` or temporary test DB file | Isolated database state per test session with automatic rollback. |
| **Frontend Testing** | `Vitest` + `@testing-library/react` | Component rendering, state transitions, and UI interaction tests. |
| **E2E Automation** | `Playwright` (Local Headless Chromium) | Full browser-driven clinical workflow automation. |
| **ML Invariance** | `torch.testing` + registry verification | Numerical tolerance checks against authoritative benchmarks ($<10^{-5}$ drift). |

---

## 3. Tier 1: Unit Test Specifications

### 3.1 Image Ingestion & Validation Unit Tests (`test_imaging.py`)
* **`test_validate_valid_png_jpeg_tiff`**: Asserts that valid 2D images pass format detection, dimensions extraction, and magic byte validation.
* **`test_reject_corrupted_image`**: Feeds truncated byte sequences and asserts proper `InvalidImageException` (HTTP 400).
* **`test_reject_polyglot_executable`**: Feeds `.exe` with `.png` extension; asserts magic byte verification catches and rejects the file.
* **`test_reject_oversized_payload`**: Verifies upload files exceeding size limits are rejected with HTTP 413.
* **`test_dicom_slice_extraction`**: Verifies 2D frame extraction from single and multi-frame DICOMs with appropriate windowing ($[-1000, 400]\text{ HU}$).
* **`test_nifti_slice_extraction`**: Verifies middle/designated axial slice extraction from 3D `.nii.gz` volumes.

### 3.2 Preprocessing & Tensor Alignment Tests (`test_preprocessing.py`)
* **`test_aspect_ratio_preserving_resize`**: Asserts images are padded and resized strictly to $224 \times 224 \times 3$.
* **`test_grayscale_to_rgb_expansion`**: Verifies 1-channel medical images are duplicated across 3 channels ($C=3$).
* **`test_imagenet_normalization_range`**: Asserts output tensor has mean $[0.485, 0.456, 0.406]$ and std $[0.229, 0.224, 0.225]$ with floating-point range roughly $[-2.2, 2.7]$.

### 3.3 ML Inference & Routing Adapter Tests (`test_inference_adapter.py`)
* **`test_inference_output_contract`**: Asserts that running inference returns all mandatory fields: `predicted_class_idx`, `predicted_label`, `confidence`, `class_probabilities`, `quality_norm`, `alpha`, `beta`, `routing_bias`, `execution_time_ms`.
* **`test_routing_simplex_constraint`**: Mathematically verifies that $|\alpha + \beta - 1.0| < 10^{-6}$ for all random and real inputs.
* **`test_quality_norm_non_negativity`**: Asserts $\|d\|_2 \ge 0.0$.
* **`test_model_version_metadata`**: Asserts that checkpoint name, model version, and SHA-256 hash are accurately populated.

### 3.4 Multi-Branch Grad-CAM Unit Tests (`test_gradcam.py`)
* **`test_quad_cam_generation`**: Asserts Grad-CAM service generates 4 normalized heatmaps (Input, Local, Global, Adaptive) of identical resolution ($224 \times 224$).
* **`test_cam_value_range`**: Verifies all heatmaps have pixel intensities bounded strictly in $[0.0, 1.0]$.
* **`test_cam_target_class_gradient`**: Verifies backward gradients propagate accurately through the adaptive routing layer to both DiNA and E-MHSA target feature maps.

### 3.5 PDF Report Generation Unit Tests (`test_reports.py`)
* **`test_pdf_report_compilation`**: Compiles a 2-page report from a mocked complete case analysis payload; verifies PDF file is created on disk.
* **`test_pdf_page_budget_constraint`**: Parses generated PDF using `pypdf`/`pymupdf` to strictly assert page count $\le 2$.
* **`test_pdf_versioning_and_checksum`**: Generates v1.0, adds doctor feedback, compiles v1.1, and asserts distinct file paths and valid SHA-256 hashes.

### 3.6 Security & Authentication Unit Tests (`test_security.py`)
* **`test_password_hashing_and_verify`**: Verifies `bcrypt` hashing, salting, and constant-time password verification.
* **`test_jwt_token_creation_and_decode`**: Verifies token creation, claim extraction, and expiration enforcement.
* **`test_path_traversal_sanitization`**: Attempts uploads with filenames like `../../secret.txt`; asserts canonical path containment traps the error.

---

## 4. Tier 2: Integration Test Specifications

### 4.1 End-to-End API Workflows (`test_api_integration.py`)

```mermaid
sequenceDiagram
    autonumber
    actor TestRunner as PyTest Runner
    participant API as FastAPI TestClient
    participant DB as SQLite Test DB
    participant FS as Local Test Storage
    participant ML as Frozen MedViTV2 Engine

    TestRunner->>API: POST /api/cases (Create Case)
    API->>DB: INSERT into cases
    DB-->>API: case_id
    API-->>TestRunner: 201 Created

    TestRunner->>API: POST /api/cases/{id}/images (Upload Sample X-Ray)
    API->>FS: Validate & Save Image
    API->>DB: INSERT into uploads
    API-->>TestRunner: 201 Created (upload_id)

    TestRunner->>API: POST /api/cases/{id}/analyze (Trigger Inference)
    API->>ML: Run Forward Pass + Grad-CAM
    ML-->>API: Prediction, Alpha, Beta, CAM Maps
    API->>FS: Save CAM Overlays (4 PNGs)
    API->>DB: INSERT into predictions, routing_telemetry, quality_metrics, explanations
    API-->>TestRunner: 200 OK (Full Analysis Payload)

    TestRunner->>API: POST /api/analyses/{id}/feedback (Doctor Concurs)
    API->>DB: INSERT into doctor_feedback
    API-->>TestRunner: 201 Created

    TestRunner->>API: POST /api/analyses/{id}/report (Compile PDF)
    API->>FS: Generate 2-Page PDF via ReportLab
    API->>DB: INSERT into clinical_reports
    API-->>TestRunner: 201 Created (report_url, sha256)
```

---

## 5. Tier 3: ML Invariance & Research Regression Protocol

To ensure the application layer introduces zero numerical drift or degradation to the frozen research contribution:

### 5.1 Authoritative Results Regression (`test_research_invariance.py`)
* Load the frozen checkpoint (`checkpoints/best_checkpoint.pt`).
* Execute inference across the standard frozen verification sample tensor.
* Assert:
  $$\text{Target Class Probabilities Drift} < 10^{-5}$$
  $$|\alpha_{\text{app}} - \alpha_{\text{frozen}}| < 10^{-6}$$
  $$|\beta_{\text{app}} - \beta_{\text{frozen}}| < 10^{-6}$$
* Run all historical research tests:
  ```bash
  pytest tests/ -v
  ```
  **Strict Requirement:** All **43/43 existing tests must continue to pass with 0 failures**.

---

## 6. Frontend Test Specifications (`frontend/tests/`)

| Test Suite | Target Component | Verifications |
| :--- | :--- | :--- |
| **`StudioView.test.tsx`** | `/studio` Workspace | Image upload dropzone, DICOM frame slider, Run Analysis button disabling while loading. |
| **`QuadCamViewer.test.tsx`** | Explainability Grid | Renders 4 canvas views (Input, Local, Global, Adaptive), toggle overlays, colormap selector. |
| **`RoutingGauge.test.tsx`** | Telemetry Component | Renders $\alpha$ (Local) and $\beta$ (Global) stacked bars; verifies percentages sum to $100\%$. |
| **`DoctorReviewModal.test.tsx`** | Feedback Form | Concur / Modify / Reject radios, clinical notes text area, submits payload and updates case status badge. |
| **`CaseDetailView.test.tsx`** | `/cases/:id` History | Timeline rendering, historical report download link, audit trail events list. |

---

## 7. Execution Commands & Automation Scripts

### 7.1 Complete Local Test Suite Runner
```bash
# 1. Run Core ML Research Regression (Zero Drift Guarantee)
pytest tests/ -v --tb=short

# 2. Run Backend Unit & Integration Tests
pytest backend/tests/ -v --cov=backend --cov-report=term-missing

# 3. Run Frontend Unit & Component Tests
cd frontend && npm test -- --run

# 4. Run End-to-End Headless Browser Validation
npx playwright test
```

### 7.2 Pass/Fail Criteria
* **Unit & Integration Code Coverage:** $\ge 85\%$ of application layer code.
* **ML Regression:** $100\%$ pass rate across 43 research tests with 0 tolerance for numerical drift.
* **PDF Page Budget:** $100\%$ compliance with 2-page constraint across all test case permutations.
* **Security Checks:** 0 path traversal vulnerabilities, 100% rejection of unauthorized RBAC actions.
