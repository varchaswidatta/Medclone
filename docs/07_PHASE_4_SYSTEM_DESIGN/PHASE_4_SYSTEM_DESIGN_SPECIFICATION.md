# Phase 4: Complete System Design Specification
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2
**Date:** September 13, 2026  
**Status:** COMPLETE SYSTEM DESIGN BLUEPRINT (DESIGN PHASE — NO APPLICATION CODE MODIFIED)  

---

## 1. Executive Summary & Core Principle

The experimental ML research phase for **"Input-Adaptive Local–Global Feature Routing for MedViTV2"** is complete and permanently frozen across 6 medical imaging benchmarks.

This document presents the **complete, production-quality local-first system design** for the clinical diagnostic and decision-support application built around the frozen ML model.

### Core Architectural Principle:
$$\text{THE FROZEN ML MODEL IS THE CORE INTELLIGENCE LAYER}$$
The application is a surrounding decision-support platform providing image ingestion, case management, model inference execution, adaptive routing visualization, multi-branch Grad-CAM explainability, PDF report generation, versioning, doctor feedback, and audit trails **without altering the underlying research architecture or feeding metadata into the model.**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER / CLINICIAN                               │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ (HTTPS / REST)
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     FRONTEND APPLICATION (React + Vite)                     │
│  - Diagnostic Studio    - Routing Visualizer     - Grad-CAM Heatmaps        │
│  - Case History         - Report Generator       - Feedback Interface       │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ (REST API / JSON / Multipart)
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    BACKEND APPLICATION SERVER (FastAPI)                     │
│  - Ingestion & Validation Engine      - Inference Service Orchestrator      │
│  - Grad-CAM Engine                    - Report Generation Engine            │
│  - SQLite / PostgreSQL Repository     - Audit & Versioning Engine           │
└──────────────────┬───────────────────────────────────────┬──────────────────┘
                   │                                       │
                   ▼                                       ▼
┌──────────────────────────────────────┐ ┌────────────────────────────────────┐
│      LOCAL STORAGE SUBSYSTEM         │ │        FROZEN ML CORE LAYER        │
│  - storage/uploads/                  │ │  - MedViTV2Adaptive (4 Stages)     │
│  - storage/processed/                │ │  - Degradation Quality Encoder     │
│  - storage/explanations/             │ │  - Adaptive Feature Router MLP     │
│  - storage/reports/                  │ │  - Frozen Checkpoints (*.pth)      │
└──────────────────────────────────────┘ └────────────────────────────────────┘
```

---

## 2. Current Repository & System State Audit

A deep forensic inspection of the existing workspace was conducted to establish the baseline for system design:

| Component / Subsystem | Current Workspace Location | Existing State | Detailed Audit Finding & Design Action |
| :--- | :--- | :---: | :--- |
| **Frozen ML Backbones** | `ml_core/backbone/medvitv2.py`<br>`ml_core/backbone/dina.py`<br>`ml_core/backbone/kan.py` | **EXISTS AND USABLE** | Core neural architecture with DiNA local branch, KAN global branch, and FlashAttention optimizations. **FROZEN.** |
| **Quality Encoder & Router** | `ml_core/router/quality_encoder.py`<br>`ml_core/router/adaptive_router.py` | **EXISTS AND USABLE** | Laplacian variance, FFT HFER, CNN features ($d \in \mathbb{R}^{16}$) and 4-stage Softmax routing. **FROZEN.** |
| **Multi-Branch Grad-CAM** | `ml_core/explainability/gradcam.py` | **EXISTS AND USABLE** | Multi-branch feature activation hooks for local, global, and adaptive maps. Usable directly by Inference Service. |
| **Frozen Checkpoints** | `checkpoints/*.pth`<br>`checkpoints/phase2b/*`<br>`checkpoints/veterinary/*` | **EXISTS AND USABLE** | Checkpoints for PneumoniaMNIST, DermaMNIST, ChestMNIST, RetinaMNIST, PathMNIST, Canine-ThoracicXray. |
| **Medical File Ingestion** | `backend/ingestion/file_parsers.py` | **EXISTS BUT NEEDS REFACTORING** | Implements PIL, pydicom, nibabel, tifffile parsers. Needs formal error sanitization and 2D slice extraction controls. |
| **Database ORM Models** | `backend/database/models.py` | **EXISTS BUT NEEDS REFACTORING** | Models `User`, `Upload`, `Prediction`, `ClinicalReport`, `DoctorFeedback`. Needs schema alignment for multi-model checkpoints. |
| **Database CRUD Layer** | `backend/database/crud.py` | **EXISTS AND USABLE** | Case creation, prediction logging, report versioning, and feedback persistence. Fully operational with SQLite. |
| **FastAPI Server** | `backend/api/main.py` | **EXISTS BUT NEEDS REFACTORING** | Functional monolith API. Needs endpoint decomposition, strict schema validation, and multi-model checkpoint routing. |
| **PDF Report Generator** | `backend/reporting/report_generator.py` | **EXISTS AND USABLE** | Uses ReportLab to generate clinical PDF summaries. Needs aesthetic polish and thesis disclaimer headers. |
| **Knowledge Base Service** | `backend/knowledge_base/kb_service.py` | **EXISTS AND USABLE** | Provides clinical etiology, anatomical references, and pathogen manifests for diagnostic context. |
| **React / Vite Frontend** | `frontend/src/App.jsx`<br>`frontend/src/components/*.jsx` | **EXISTS BUT NEEDS REFACTORING** | Functional studio UI with telemetry gauges and Grad-CAM viewer. Needs unified design system tokens, responsive tabs, and modular routing. |
| **Automated Test Suite** | `tests/*.py` | **EXISTS AND USABLE** | 43 automated tests passing cleanly across ML core, ingestion, doctor workflow, and API. |

---

## 3. System Functional Capabilities (A through V)

The application provides 22 structured functional capabilities:

- **A. User Access & Roles:** Lightweight session access supporting Doctor/Reviewer, Researcher, and Administrator.
- **B. Clinical Dashboard:** High-level metrics on processed cases, diagnostic distributions, and average router telemetry.
- **C. Case Creation:** Structured case registration with anonymized patient identifier, anatomical site, and modality.
- **D. Medical Image Upload:** Multipart upload supporting PNG, JPEG, TIFF, DICOM, and NIfTI files.
- **E. Image Preview:** Immediate browser-side raster preview with windowing/leveling presets for radiological scans.
- **F. Image Validation:** Server-side validation of MIME type, magic bytes, dimensions, and file size ($\le 50\text{ MB}$).
- **G. Image Preprocessing:** Standardization to $224 \times 224 \times 3$ with ImageNet normalization ($\mu, \sigma$) matching ML training.
- **H. Frozen ML Inference:** Dispatch to the selected benchmark checkpoint (Pneumonia, Derma, Chest, Retina, Path, Veterinary).
- **I. Prediction Results:** Top-1 class prediction, class probabilities distribution, and severity grading.
- **J. Confidence Scoring:** Calibrated Softmax probability and margin-of-confidence indicators.
- **K. Image Quality Telemetry:** Laplacian variance sharpness score and FFT High-Frequency Energy Ratio (HFER).
- **L. Adaptive Routing Information:** Hierarchical per-stage local ($\alpha^l$) vs. global ($\beta^l$) routing allocations.
- **M. Local/Global Balance Visualization:** Interactive dynamic gauge displaying feature reliance across stages ($l=1..4$).
- **N. Multi-Branch Grad-CAM Explainability:** Side-by-side 4-pane comparison: Original, Local CAM, Global CAM, Adaptive CAM.
- **O. Analysis History:** Searchable, filterable audit log of historical case analyses with timestamps and model versions.
- **P. Case Detail View:** Comprehensive multi-tab inspection of historical analysis, raw image, telemetry, and notes.
- **Q. Doctor Review & Feedback:** Form for clinical agreement/disagreement, corrected diagnosis, and utility ratings (1–5 stars).
- **R. PDF Report Generation:** Automated generation of multi-page clinical summary reports with embedded Grad-CAM figures.
- **S. Report History & Versioning:** Explicit tracking of report states (`v1.0 AI Draft` $\to$ `v1.1 Doctor Reviewed` $\to$ `v2.0 Final Signed`).
- **T. Audit Logging:** Immutable record of case creation, inference runs, report generation, and doctor sign-offs.
- **U. Graceful Error Handling:** Standardized error codes and user-friendly banners for corrupted files or inference timeouts.
- **V. Local-First Testing:** 100% reproducible local execution using SQLite, local file storage, and mock test clients.

---

## 4. User Roles & Permissions Matrix

| Role | Primary Responsibilities | Permitted Actions | Accessible Views |
| :--- | :--- | :--- | :--- |
| **Doctor / Reviewer** | Review AI predictions, evaluate Grad-CAM, edit notes, sign off reports | Upload images, run inference, view Grad-CAM, submit feedback, approve reports, export PDF | Dashboard, Diagnostic Studio, Case Details, Report Viewer, Feedback Modal |
| **Researcher / Operator** | Inspect router telemetry, benchmark degradation, evaluate model versions | Upload images, toggle model checkpoints, run blur simulations, inspect raw $\alpha/\beta$ vectors | Dashboard, Diagnostic Studio, Benchmark Dashboard, Router Telemetry Drawer |
| **System Administrator** | Manage local storage, monitor audit logs, inspect database records | View system health, inspect audit trail, clear temporary storage, manage database | Admin Console, Audit Log View, Case Management |

*Local Development Note:* For local prototype development, role selection is handled via a lightweight profile switcher in the top navigation bar without requiring complex OAuth/JWT infrastructure.

---

## 5. Complete End-to-End User Workflow

```
[START] Clinician logs in / selects profile
   │
   ▼
[DASHBOARD] Views recent case triage and diagnostic distribution
   │
   ▼
[CREATE CASE & UPLOAD]
   ├── Enter Case ID / Anonymized Patient ID
   ├── Select Anatomical Modality (Chest X-Ray, Dermoscopy, Retinopathy, Histology, Veterinary)
   └── Drag-and-drop Image (PNG, JPEG, TIFF, DICOM, NIfTI)
   │
   ▼
[SERVER VALIDATION & PREPROCESSING]
   ├── Magic byte verification & format decoding
   ├── 2D slice extraction (if DICOM volume / NIfTI)
   ├── Resizing to 224x224 & ImageNet normalization
   └── Persist raw upload in storage/uploads/
   │
   ▼
[FROZEN ML INFERENCE PIPELINE]
   ├── Quality Encoder computes d ∈ R¹⁶ (Laplacian + FFT HFER)
   ├── 4-Stage MedViTV2 computes F_L, F_G, and Softmax [α^l, β^l]
   ├── Convex fusion F_adaptive = α F_L + β F_G
   ├── Classifier head produces diagnostic logits & probabilities
   └── Multi-Branch Grad-CAM computes Local, Global, and Fused heatmaps
   │
   ▼
[DIAGNOSTIC STUDIO RESULTS DISPLAY]
   ├── Diagnostic Prediction & Confidence Bar
   ├── Quality Telemetry (Sharpness & High-Frequency Energy)
   ├── Adaptive Routing Balance (Stage 1–4 α vs. β Gauges)
   └── 4-Pane Grad-CAM Explainability Matrix
   │
   ▼
[CLINICIAN INTERACTION & DECISION SUPPORT]
   ├── Clinician inspects Grad-CAM and telemetry
   ├── Optional: Submits Doctor Feedback (Agreement, Star Rating, Comments)
   └── Optional: Edits Clinical Notes & Final Diagnosis
   │
   ▼
[REPORT GENERATION & EXPORT]
   ├── System compiles ReportLab PDF (v1.0 AI Draft or v2.0 Final Signed)
   ├── Persists report in storage/reports/
   └── Clinician previews, downloads, or emails PDF
   │
   ▼
[CASE ARCHIVED & AUDITED] Case status updated; audit trail recorded. [END]
```

### Exception & Fallback Flows:
- **Unsupported Format / Corrupted File:** Backend rejects file at ingestion with HTTP 400 (`INVALID_IMAGE_FORMAT`); frontend displays a clear upload error banner with supported formats.
- **Volumetric Slice Ambiguity (NIfTI):** Default middle slice ($Z = D // 2$) is extracted automatically with a user notice enabling manual slice selection.
- **Inference Exception:** If GPU/CPU memory error occurs, backend returns HTTP 500 (`INFERENCE_FAILED`); frontend displays retry button.
- **Grad-CAM Computation Failure:** Model prediction is still displayed with a warning flag that explainability maps are temporarily unavailable.

---

## 6. Supported Image Ingestion & 2D Processing Pipeline

```
                                Uploaded Medical File
                                          │
                   ┌──────────────────────┴──────────────────────┐
                   ▼                                             ▼
        Standard 2D Raster Formats                  Specialized Medical Formats
            (PNG, JPEG, TIFF)                            (DICOM, NIfTI)
                   │                                             │
                   ▼                                             ▼
          Pillow / OpenCV Decode                      PyDICOM / NiBabel Reader
                   │                                             │
                   │                                             ├── DICOM: Extract pixel array + Windowing
                   │                                             └── NIfTI: Extract middle 2D axial slice
                   │                                             │
                   └──────────────────────┬──────────────────────┘
                                          │
                                          ▼
                               2D Image Tensor (H x W)
                                          │
                                          ▼
                               Orientation Correction
                                          │
                                          ▼
                               3-Channel RGB Broadcast
                                          │
                                          ▼
                             Bilinear Resize to 224x224
                                          │
                                          ▼
                             ImageNet Tensor Normalization
                              (μ=[0.485, 0.456, 0.406])
                              (σ=[0.229, 0.224, 0.225])
                                          │
                                          ▼
                                Input Tensor to ML Core
                                   [1, 3, 224, 224]
```

*Crucial Technical Boundary:* The research ML model is strictly a **2D vision architecture**. DICOM and NIfTI ingestion extract calibrated **2D planar frames and slices** prior to inference, ensuring 100% mathematical fidelity with the experimental validation protocol.

---

## 7. ML Inference Engine Contract

The application consumes the frozen ML model through a dedicated `InferenceService` wrapper.

### Input Contract:
- `image_tensor`: Preprocessed tensor of shape `[1, 3, 224, 224]` on device (CPU/CUDA).
- `benchmark_name`: Target dataset identifier (`pneumoniamnist`, `dermamnist`, `chestmnist`, `retinamnist`, `pathmnist`, `canine_thoracic_xray`).

### Output Contract:
```json
{
  "model_version": "MedViTV2-Adaptive-v2.1",
  "checkpoint_path": "./checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth",
  "prediction": {
    "class_index": 1,
    "class_name": "Pneumonia",
    "confidence_pct": 82.53,
    "probabilities": {
      "Normal": 0.1747,
      "Pneumonia": 0.8253
    }
  },
  "quality_telemetry": {
    "laplacian_variance": 0.0184,
    "fft_hfer": 0.0042,
    "quality_descriptor_norm": 3.9986,
    "sharpness_label": "High Clarity"
  },
  "router_telemetry": {
    "dominant_pathway": "Balanced Adaptive",
    "stage_1": {"alpha": 0.5012, "beta": 0.4988, "routing_entropy": 0.6931},
    "stage_2": {"alpha": 0.5014, "beta": 0.4986, "routing_entropy": 0.6931},
    "stage_3": {"alpha": 0.5049, "beta": 0.4951, "routing_entropy": 0.6931},
    "stage_4": {"alpha": 0.5032, "beta": 0.4968, "routing_entropy": 0.6931}
  },
  "explainability": {
    "cam_local_path": "/storage/explanations/case_101_local.png",
    "cam_global_path": "/storage/explanations/case_101_global.png",
    "cam_fused_path": "/storage/explanations/case_101_fused.png"
  }
}
```

---

## 8. Adaptive Routing & Quality UI Visualization Design

### 1. Adaptive Routing Telemetry Display
The UI visualizes the dynamic balance between local and global features across stages without misrepresenting routing weights as clinical probabilities:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ADAPTIVE LOCAL–GLOBAL FEATURE ROUTING                    │
│   (Stage-Level Convex Fusion Weights: α = Local DiNA, β = Global KAN/MHCA)   │
├─────────────────────────────────────────────────────────────────────────────┤
│  Stage 1 (Stem / High-Res):     [===== Local: 50.2% =====|===== Global: 49.8% =====] │
│  Stage 2 (Early Morphology):    [===== Local: 50.1% =====|===== Global: 49.9% =====] │
│  Stage 3 (Deep Representation): [===== Local: 50.5% =====|===== Global: 49.5% =====] │
│  Stage 4 (Semantic Fusion):     [===== Local: 50.3% =====|===== Global: 49.7% =====] │
├─────────────────────────────────────────────────────────────────────────────┤
│  Routing Status: Balanced Dynamic Gating  |  Routing Entropy: 0.6931 nats   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2. Multi-Branch Grad-CAM Visualizer
Side-by-side synchronized 4-pane visualizer with opacity slider:

```
┌───────────────────────┬───────────────────────┐
│     ORIGINAL SCAN     │    LOCAL CAM (DiNA)   │
│  [ Raw Radiograph ]   │ [ Focal Rib/Margins ] │
├───────────────────────┼───────────────────────┤
│   GLOBAL CAM (KAN)    │   ADAPTIVE CAM (FUSED)│
│ [ Thoracic Context ]  │ [ Calibrated Salience]│
└───────────────────────┴───────────────────────┘
```

---

## 9. Database & Storage Architecture

### Local Database Technology Choice:
- **Local Development / Prototype:** **SQLite** (`medvit_clinical.db`) with Write-Ahead Logging (WAL) enabled for zero-setup, high-speed local development.
- **Production Readiness:** Schema authored via SQLAlchemy ORM with standard data types to enable seamless migration to **PostgreSQL** by changing the database connection URI.

### Local File Storage Hierarchy:
```
storage/
├── uploads/          # Original uploaded files (DICOM, NIfTI, PNG, JPEG)
├── processed/        # Standardized 224x224 preprocessed raster PNGs
├── explanations/     # Generated Grad-CAM overlay PNGs
├── reports/          # Generated versioned clinical PDF reports
└── temporary/        # Ephemeral scratch files during parsing
```

---

## 10. PDF Clinical Reporting & Versioning

### Report Structure (ReportLab PDF):
1. **Header:** Institution Branding, Document Title, Anonymized Case ID, Generated Timestamp.
2. **Patient / Case Metadata:** Modality, Anatomical Region, Species, Upload Format.
3. **AI Diagnostic Analysis:** Primary Diagnosis, Softmax Confidence, Probability Breakdown Bar Chart.
4. **Physical Image Quality Telemetry:** Laplacian variance, FFT HFER, Clarity Status.
5. **Adaptive Routing Summary:** Stage-level $\alpha/\beta$ table and routing entropy.
6. **Multi-Branch Explainability Figures:** High-resolution 3-pane Grad-CAM printout.
7. **Doctor Review & Sign-Off Section:** Clinician Name, License Number, Diagnostic Notes, Final Approval Signature Block.
8. **Academic Research Disclaimer:** Explicit statement that report is for clinical decision-support and academic research.

### Report Workflow & Versioning:
- `v1.0 AI Draft`: Automatically generated immediately following model inference.
- `v1.1 Doctor Reviewed`: Generated when reviewing clinician updates notes or corrected diagnosis.
- `v2.0 Approved`: Final immutable PDF locked with clinician digital signature and timestamp.

---

## 11. Local Testing & Quality Assurance Plan

1. **Unit Testing:** File parsers, orientation correction, Quality Encoder extraction, routing weight normalization ($\alpha+\beta=1.0$), and database CRUD operations.
2. **Integration Testing:** End-to-end flow: Upload $\to$ Ingestion $\to$ Preprocessing $\to$ Frozen Model Inference $\to$ Grad-CAM Generation $\to$ Database Persistence $\to$ PDF Export.
3. **Regression Safety:** Verified that the 43 existing ML core tests continue to pass with **0 failures**.

---

## 12. Thesis Mapping (Chapter 6)

This complete technical design directly maps to **Chapter 6: System Design and Application Architecture** in the final thesis manuscript:
- **Section 6.1:** System Overview & Multi-Tier Architecture.
- **Section 6.2:** Medical Ingestion Engine & 2D Processing Pipeline.
- **Section 6.3:** Inference Engine Wrapper around Frozen MedViTV2.
- **Section 6.4:** Multi-Branch Grad-CAM & Routing Telemetry Visualization.
- **Section 6.5:** Database Schema & Versioned Report Generation.
- **Section 6.6:** Local-First Testing Strategy & Security Controls.
