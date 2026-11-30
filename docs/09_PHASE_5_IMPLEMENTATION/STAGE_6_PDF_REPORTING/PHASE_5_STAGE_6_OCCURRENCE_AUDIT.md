# PHASE 5 — STAGE 6: REPOSITORY OCCURRENCE AUDIT
**PROJECT:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**STAGE:** Phase 5 — Stage 6 (Automated PDF Report Generation Pipeline)  
**STATUS:** COMPLETE & AUDITED  
**DATE:** 2026-09-13  

---

## 1. Executive Summary

Prior to implementing Stage 6, a comprehensive repository-wide occurrence audit was conducted to identify all existing report-related classes, database models, schemas, storage directories, API routes, legacy prototypes, and security conventions across the workspace.

The objective is to ensure that Stage 6 seamlessly builds upon existing persistence (Stage 1), ML inference (Stage 2), image ingestion (Stage 3), Quad-CAM explainability (Stage 4), and FastAPI API endpoints (Stage 5) without creating duplicate PDF engines, conflicting schemas, or parallel storage abstractions.

---

## 2. Identified Repository Occurrences

### 2.1 Database Entities & Models (`backend/database/models.py`)
- **`ClinicalReport` Entity (Table `clinical_reports`):**
  - Primary Key: `id` (UUIDv4 String, 36 chars)
  - Foreign Keys:
    - `case_id` $\rightarrow$ `cases.id`
    - `prediction_id` $\rightarrow$ `predictions.id`
    - `user_id` $\rightarrow$ `users.id` (Authoring/signing clinician)
  - Core Fields: `version` (e.g. `"1.0"`), `status` (`"draft"`, `"reviewed"`, `"approved"`, `"amended"`), `doctor_name`, `doctor_license`, `doctor_notes`, `final_diagnosis`, `final_severity`, `pdf_path`, `file_size_bytes`, `sha256_checksum`, `email_dispatched`, `email_recipient`, `signed_at`, `created_at`.
  - Relationships: Linked with `Case.reports`, `Prediction.reports`, `User.reports`, `DoctorFeedback.report`.
- **Finding:** The existing relational schema is mature and fully supports the two-page PDF report pipeline. No schema migrations or modifications are required.

### 2.2 Data Access & Repositories (`backend/database/repository.py`)
- **`ReportRepository`:**
  - `get_by_id(db, report_id) -> Optional[ClinicalReport]`
  - `create_version(...) -> ClinicalReport`
- **Finding:** Clean data access layer exists. We will utilize `ReportRepository` and extend any needed query helpers (e.g., `get_by_prediction_id`, `list_by_case_id`).

### 2.3 Storage Directories (`backend/storage/`)
- **`StorageManager` & `backend/storage/config.py`:**
  - Directory: `STORAGE_ROOT / "reports"` (`data/reports/`).
  - Accessor: `storage_manager.reports_dir` returns `Path("data/reports")`.
  - Operations: `storage_manager.save_file()`, `storage_manager.read_file()`, `storage_manager.file_exists()`.
- **Finding:** Storage root for reports is already established and sandboxed in `data/reports/`.

### 2.4 Legacy Reporting Prototype (`backend/reporting/report_generator.py`)
- **Existing `ClinicalReportGenerator`:**
  - Implements an early prototype using ReportLab `SimpleDocTemplate`.
  - Uses ad-hoc dictionary structures and single-page rendering.
  - Contains unverified medical assertions (e.g. "Etiology", "Pathogens", "AI Autonomous Triage").
- **Resolution for Stage 6:**
  - Architect a production-grade, thesis-quality **Two-Page PDF Renderer** (`TwoPageReportRenderer`) with strict Platypus document templates, strict pagination controls, and verified neutral scientific language.
  - Maintain backward compatibility with the legacy `ClinicalReportGenerator` interface so legacy tests (e.g., in `test_api.py`) continue to pass without regression.

### 2.5 API Routers & Endpoints (`backend/api/`)
- **Current Endpoints in `backend/api/main.py`:**
  - Legacy routes: `/reports/generate`, `/reports/{report_id}`.
- **Stage 6 Router:**
  - Create dedicated `backend/api/routers/reports.py` with standard REST routes under `/api/v1/reports`:
    - `POST /api/v1/reports/generate`
    - `GET /api/v1/reports/{id}`
    - `GET /api/v1/reports/{id}/artifact` (streams binary PDF)
    - `GET /api/v1/reports/case/{case_id}`
  - Integrate with RBAC (`DOCTOR`, `ADMIN`), Correlation IDs, and centralized error envelopes.

---

## 3. Scope Boundaries & Anti-Duplication Rules

1. **Zero ML Inference in PDF Pipeline:** The PDF generator strictly receives pre-computed prediction logits, probabilities, routing weights ($\alpha, \beta$), and Quad-CAM artifact file paths. It never imports `MedViTV2Adaptive` or executes forward passes.
2. **Zero Ingestion/Grad-CAM Duplication:** The PDF renderer consumes the existing Stage 3 image and Stage 4 Quad-CAM collage PNG saved on disk; it does not regenerate them.
3. **Strict Metadata Sanitization:** PHI, passwords, auth tokens, and raw filesystem paths are stripped before rendering.
4. **Two-Page Layout Guarantee:** Page 1 is strictly dedicated to Case Summary, Ingested Image, Prediction Probabilities, and Image Quality. Page 2 is strictly dedicated to Adaptive Routing Telemetry, Branch Attribution Interpretation, Quad-CAM Collage Artifact, and Scientific Disclaimer.

---

## 4. Audit Verdict

- **Persisted Infrastructure Available:** YES (SQLite `clinical_reports` + `data/reports/` storage root).
- **ReportLab Available:** YES (`reportlab` + `pypdf` 6.16.2).
- **Architectural Conflicts:** NONE.
- **Occurrence Status:** **PASSED — READY FOR STAGE 6 DESIGN SPECIFICATION.**
