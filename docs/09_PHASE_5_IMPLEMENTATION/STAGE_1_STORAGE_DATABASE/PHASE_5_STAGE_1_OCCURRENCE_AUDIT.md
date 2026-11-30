# Phase 5 Stage 1 — Repository Occurrence & Dependency Audit
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Document Type:** Pre-Implementation Forensic Occurrence & Dependency Audit  
**Phase:** Phase 5 — Stage 1 (Storage & Database Foundation)  
**Status:** **AUDIT COMPLETE**

---

> ### **CRITICAL POLICY DECLARATION**
> **PHASE 5 STAGE 1 FOCUSES EXCLUSIVELY ON PERSISTENCE AND STORAGE FOUNDATIONS.**  
> The research core (`ml_core/`), model checkpoints (`checkpoints/`), ablation suites, and historical benchmarks are strictly frozen and protected from modification.

---

## 1. Audit Scope & Objective

Before writing code for the Stage 1 persistence layer, a complete repository-wide audit was conducted to identify every existing reference, model definition, file path, database connection, and storage usage across the codebase.

The goal is to:
1. Prevent the accidental creation of duplicate competing database layers.
2. Establish a clear refactoring and enhancement mapping for existing prototype persistence components.
3. Protect the frozen ML research layer and historical regression test suites from interference.

---

## 2. Occurrence Inventory & Dependency Mapping

| Location / File | Line Range | Current Purpose | Used By | Classification | Action Plan / Rationale |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `backend/database/session.py` | L1–38 | SQLite/Postgres connection manager, `DATABASE_URL`, `SessionLocal`, `init_db()`, `get_db()`. | `backend/api/main.py`, `tests/test_doctor_workflow.py` | **REFACTOR** | Modernize with environment-based config, SQLite WAL pragma, and clean test database session factory. |
| `backend/database/models.py` | L1–116 | Prototype ORM models (`User`, `Upload`, `Prediction`, `ClinicalReport`, `DoctorFeedback`) using integer IDs. | `backend/database/crud.py`, `backend/api/main.py` | **REFACTOR & EXPAND** | Upgrade to the approved Phase 4 10-table relational schema with UUIDv4 primary keys, timezone-aware datetimes, and explicit foreign key cascades. |
| `backend/database/crud.py` | L1–226 | Prototype database helper functions (`create_upload_record`, `create_prediction_record`, `submit_doctor_feedback`, etc.). | `backend/api/main.py`, `tests/test_doctor_workflow.py` | **REFACTOR** | Maintain legacy function signatures as adapters while building modern typed repository methods. |
| `backend/api/main.py` | L53–57 | FastAPI `@app.on_event("startup")` calling `init_db()`. | FastAPI application runtime | **KEEP & REUSE** | Keep operational; will transition to `lifespan` in Stage 5. |
| `tests/test_doctor_workflow.py` | L1–107 | End-to-end integration test for case ingestion, report versioning ($v1.0 \to v1.1 \to v2.0$), and feedback. | Test Suite (43 tests) | **KEEP & PROTECT** | Must continue passing 100% without modification. |
| `tests/test_api.py` | L1–86 | API health, sample cases, benchmark stats, analysis, PDF report. | Test Suite (43 tests) | **KEEP & PROTECT** | Must continue passing 100% without modification. |
| `medvit_clinical.db` | Workspace Root | SQLite database file created during prototype testing. | Backend development server | **RE-INITIALIZE** | Re-initialize schema to reflect the formal 10-table Phase 4 relational architecture. |
| `backend/ingestion/file_parsers.py` | L1–220 | DICOM, NIfTI, and raster image parsing prototypes. | `backend/api/main.py` | **REUSE (STAGE 3)** | Read-only in Stage 1. Full integration in Stage 3. |
| `backend/reporting/report_generator.py` | L1–340 | ReportLab PDF compilation prototype. | `backend/api/main.py` | **REUSE (STAGE 6)** | Read-only in Stage 1. Full integration in Stage 6. |
| `backend/services/email_service.py` | L1–140 | Email dispatch simulation service. | `backend/api/main.py` | **REUSE** | Read-only in Stage 1. |
| `ml_core/` (All files) | N/A | Frozen research core (backbone, router, quality encoder, Grad-CAM). | Research & Inference | **FROZEN / PROTECTED** | **STRICTLY IMMUTABLE.** |
| `checkpoints/` (All `.pt`) | N/A | Trained weights for 6 benchmarks. | ML Model Loading | **FROZEN / PROTECTED** | **STRICTLY IMMUTABLE.** |

---

## 3. Detailed Entity Gap Analysis: Prototype vs. Approved Phase 4 Schema

| Entity | Prototype State (`backend/database/models.py`) | Approved Phase 4 Schema (`PHASE_4_DATABASE_DESIGN.md`) | Gap / Required Action |
| :--- | :--- | :--- | :--- |
| **`users`** | Integer ID, basic fields, plaintext role string. | UUIDv4 ID, `hashed_password`, `role` enum (`DOCTOR`, `ADMIN`, `RESEARCHER`), `is_active`, timestamps. | **UPGRADE:** Add UUID PK, password hashing column, active status, UTC timestamps. |
| **`cases`** | *Missing* (Cases were implicitly tied directly to `uploads`). | Dedicated `cases` entity with UUIDv4 PK, `patient_synthetic_id`, `modality`, `status`, `created_by`. | **NEW TABLE:** Implement `Case` model as root entity for clinical studies. |
| **`uploads`** | Integer ID, linked to patient ID, no hash. | UUIDv4 ID, foreign key `case_id`, `sha256_hash`, `mime_type`, `file_size_bytes`, `is_dicom`. | **UPGRADE:** Add UUID PK, link to `cases.id`, add SHA-256 checksum and MIME validation metadata. |
| **`predictions`** | Integer ID, embedded JSON columns for routing and degradation. | UUIDv4 ID, foreign keys `case_id`, `upload_id`, `model_name`, `model_version`, `checkpoint_hash`, `confidence`. | **UPGRADE:** Add UUID PK, explicit foreign keys, inference latency tracking. |
| **`routing_telemetry`** | *Missing* (Stored as JSON array in `predictions`). | Dedicated `routing_telemetry` entity with `prediction_id`, `stage_idx`, `alpha`, `beta`, `dominant_branch`. | **NEW TABLE:** Implement relational table for per-stage $\alpha/\beta$ routing telemetry. |
| **`quality_metrics`** | *Missing* (Stored as JSON dict in `predictions`). | Dedicated `quality_metrics` entity with `prediction_id`, `quality_norm` ($\|d\|_2$), `laplacian_variance`, `hfer`. | **NEW TABLE:** Implement relational table for image quality metrics. |
| **`explanations`** | *Missing* (File paths not indexed in DB). | Dedicated `explanations` entity indexing paths for `cam_input_path`, `cam_local_path`, `cam_global_path`, `cam_fused_path`. | **NEW TABLE:** Implement relational table linking Quad-CAM PNG files. |
| **`clinical_reports`** | Integer ID, version string, draft/approved status. | UUIDv4 ID, foreign keys `case_id`, `analysis_id`, `report_version`, `file_path`, `sha256_checksum`. | **UPGRADE:** Add UUID PK, link to `cases` and `predictions`, add SHA-256 file checksum. |
| **`doctor_feedback`** | Integer ID, rating numbers, text notes. | UUIDv4 ID, foreign keys `prediction_id`, `user_id`, `agreement_status`, star ratings, `corrected_class_idx`. | **UPGRADE:** Add UUID PK, link to `users` and `predictions`. |
| **`audit_logs`** | *Missing* (Audit was dynamically reconstructed). | Dedicated `audit_logs` entity with `user_id`, `action`, `resource_type`, `resource_id`, `details_json`, `timestamp`. | **NEW TABLE:** Implement immutable audit logging table. |

---

## 4. Local Storage Architecture Gap Analysis

* **Previous State:** Uploads and generated files were saved in ad-hoc relative directories or streamed directly in memory without unified path traversal containment or cryptographic hashing.
* **Phase 4 Target State:** Centralized `storage/` root with structured subdirectories:
  * `storage/uploads/` — Raw incoming medical images and DICOM files.
  * `storage/processed/` — Resized $224 \times 224$ preprocessed tensors / caches.
  * `storage/explanations/` — Multi-Branch Grad-CAM PNG overlays ($2 \times 2$ Quad-CAM).
  * `storage/reports/` — Compiled 2-page ReportLab clinical PDF reports.
  * `storage/temporary/` — Ephemeral extraction files with auto-cleanup.
  * `storage/logs/` — Local application audit and error logs.
* **Security & Utility Requirements:**
  * Strict canonical path traversal defense (`os.path.realpath` bounded by `STORAGE_BASE_PATH`).
  * Cryptographic SHA-256 hash generation for every persisted file.
  * UUID-based filename randomization (`{uuid4}.{ext}`) to eliminate user-provided filename vulnerabilities.

---

## 5. Implementation Action Plan for Stage 1

1. **`backend/database/config.py`** [NEW]: Centralized database configuration reading `DATABASE_URL` with SQLite WAL pragma defaults and pool settings.
2. **`backend/database/models.py`** [REFACTOR & EXPAND]: Define the complete 10-table Phase 4 relational schema using SQLAlchemy 2.0 declarative models with UUID string PKs and timezone-aware timestamps.
3. **`backend/database/session.py`** [REFACTOR]: Implement robust engine initialization, session factory, `get_db()` FastAPI dependency, and `init_db()` table creation.
4. **`backend/database/repository.py`** [NEW]: Implement clean repository classes (`CaseRepository`, `UploadRepository`, `PredictionRepository`, `ReportRepository`, `FeedbackRepository`, `AuditRepository`).
5. **`backend/database/crud.py`** [ADAPT]: Update legacy helper functions to map cleanly to the new schema, preserving 100% backward compatibility for existing test suites.
6. **`backend/storage/config.py`** [NEW]: Define storage directory paths and limits.
7. **`backend/storage/storage_manager.py`** [NEW]: Implement `StorageManager` class providing path resolution, directory initialization, safe save/get/delete, path traversal validation, and SHA-256 calculation.
8. **`tests/test_stage1_storage_db.py`** [NEW]: Comprehensive test suite verifying table creation, UUID integrity, foreign key cascades, storage manager operations, and security path traversal rejection.

---

## 6. Protection Guarantees

* **ML Core Protection:** Zero files under `ml_core/` or `checkpoints/` will be modified or imported destructively.
* **Test Suite Guarantee:** All 43 existing tests in `tests/` will continue to pass without error.
