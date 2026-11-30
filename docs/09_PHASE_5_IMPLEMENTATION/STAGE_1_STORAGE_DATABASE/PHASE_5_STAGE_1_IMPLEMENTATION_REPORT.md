# Phase 5 Stage 1 — Implementation Report
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Document Type:** Technical Implementation & Subsystem Architecture Report  
**Phase:** Phase 5 — Stage 1 (Storage & Database Foundation)  
**Status:** **STAGE 1 COMPLETE & VERIFIED**

---

> ### **CRITICAL DECLARATION**
> **PHASE 5 — STAGE 1 WAS COMPLETED AS THE STORAGE AND DATABASE FOUNDATION. NO ML TRAINING, ML ARCHITECTURE MODIFICATION, MEDICAL IMAGE INGESTION, API IMPLEMENTATION, FRONTEND IMPLEMENTATION, OR DEPLOYMENT WAS PERFORMED.**

---

## 1. Executive Summary & Deliverables Overview

In accordance with the approved Phase 4 System Design and Phase 4.5 Pre-Implementation Gate, Stage 1 has established the foundational persistence and storage subsystems for the MedViTV2 Clinical Decision Support System.

### Key Implementations Delivered:
1. **Centralized Database Configuration (`backend/database/config.py`):** Environment-driven connection management with SQLite WAL pragma defaults and PostgreSQL migration compatibility.
2. **Phase 4 Relational Schema (`backend/database/models.py`):** Implementation of all 10 approved entities (`users`, `cases`, `uploads`, `predictions`, `routing_telemetry`, `quality_metrics`, `explanations`, `clinical_reports`, `doctor_feedback`, `audit_logs`) with UUIDv4 primary keys, timezone-aware UTC timestamps, and cascading foreign keys.
3. **Engine & Session Management (`backend/database/session.py`):** Scoped thread-safe session factories, SQLite foreign keys enforcement pragma, and test session generator.
4. **Typed Repository Layer (`backend/database/repository.py`):** 10 modular repository classes providing clean CRUD operations for clinical cases, predictions, telemetry, and audit trails.
5. **Centralized Local Storage Architecture (`backend/storage/`):** Implementation of `StorageManager` providing directory initialization (`uploads`, `processed`, `explanations`, `reports`, `temporary`, `logs`), canonical path traversal defenses, secure UUID filename generation, and cryptographic SHA-256 calculation.
6. **Comprehensive Stage 1 Verification Suite (`tests/test_stage1_storage_db.py`):** 9 automated unit tests verifying schema integrity, UUID generation, cascades, storage operations, and security defenses.

---

## 2. Database Architecture & Schema Specification

### 2.1 Entity Index & Relationships

```mermaid
erDiagram
    users ||--o{ cases : creates
    users ||--o{ clinical_reports : signs
    users ||--o{ doctor_feedback : authors
    users ||--o{ audit_logs : triggers

    cases ||--o{ uploads : contains
    cases ||--o{ predictions : contains
    cases ||--o{ clinical_reports : aggregates

    uploads ||--o{ predictions : evaluated_by

    predictions ||--|| routing_telemetry : logs
    predictions ||--|| quality_metrics : assesses
    predictions ||--|| explanations : visualizes
    predictions ||--o{ clinical_reports : summarized_in
    predictions ||--o{ doctor_feedback : reviewed_in
```

### 2.2 Implemented 10 Relational Tables

| Table Name | Primary Key | Key Foreign Keys | Purpose |
| :--- | :--- | :--- | :--- |
| **`users`** | `id (VARCHAR(36))` | None | Clinician, Administrator, and Researcher profiles with role definitions (`DOCTOR`, `ADMIN`, `RESEARCHER`). |
| **`cases`** | `id (VARCHAR(36))` | `created_by -> users.id` | Clinical study case grouping uploads, predictions, reports, and reviews. |
| **`uploads`** | `id (VARCHAR(36))` | `case_id -> cases.id` | Physical medical image records with format, size, SHA-256 hash, and DICOM metadata. |
| **`predictions`** | `id (VARCHAR(36))` | `case_id -> cases.id`<br>`upload_id -> uploads.id` | Core ML inference output (class index, label, confidence, model provenance). |
| **`routing_telemetry`** | `id (VARCHAR(36))` | `prediction_id -> predictions.id` (1:1) | Input-adaptive feature routing weights ($\alpha$ Local, $\beta$ Global, bias, per-stage history). |
| **`quality_metrics`** | `id (VARCHAR(36))` | `prediction_id -> predictions.id` (1:1) | Physical quality descriptors ($\|d\|_2$, Laplacian sharpness, FFT energy ratio). |
| **`explanations`** | `id (VARCHAR(36))` | `prediction_id -> predictions.id` (1:1) | Multi-Branch Grad-CAM PNG file references ($2 \times 2$ Quad-CAM). |
| **`clinical_reports`** | `id (VARCHAR(36))` | `case_id -> cases.id`<br>`prediction_id -> predictions.id`<br>`user_id -> users.id` | Versioned PDF diagnostic reports ($v1.0 \to v1.1 \to v2.0$) with file paths and SHA-256 hashes. |
| **`doctor_feedback`** | `id (VARCHAR(36))` | `prediction_id -> predictions.id`<br>`user_id -> users.id` | Structured clinician feedback (agreement, 1–5 star ratings, diagnostic overrides, notes). |
| **`audit_logs`** | `id (VARCHAR(36))` | `user_id -> users.id` | Immutable security audit trail recording system events, timestamps, and IP addresses. |

---

## 3. Storage Architecture & Directory Hierarchy

The local storage subsystem (`backend/storage/`) enforces strict canonical path containment within `STORAGE_ROOT`:

```
storage/
├── uploads/       # Raw uploaded 2D images, DICOM series, NIfTI files
├── processed/     # Cached 224x224 normalized tensors and intermediate previews
├── explanations/ # Saved Quad-CAM heatmap PNG overlays
├── reports/       # Compiled 2-page ReportLab clinical PDF reports
├── temporary/     # Ephemeral extraction files (auto-cleaned)
└── logs/          # Local application and security logs
```

### 3.1 Security & Integrity Guarantees
1. **Path Traversal Defense:** `resolve_safe_path` checks canonical paths via `os.path.realpath` against target subdirectories and traps `..`, leading slashes, and drive escapes with `SecurityViolationException`.
2. **UUID Randomization:** Files are saved under generated UUIDv4 filenames (`{uuid4}.{ext}`) to eliminate user-supplied filename exploits.
3. **Cryptographic Integrity:** Every saved file automatically receives an immutable SHA-256 checksum recorded in the database.

---

## 4. Initialization Procedure

1. **Database Creation:** `init_db()` is invoked during application startup. It reads `DATABASE_URL` (defaulting to SQLite `medvit_clinical.db`), enforces SQLite foreign key and WAL pragmas, and creates missing tables safely without dropping data.
2. **Storage Creation:** `StorageManager.init_directories()` automatically creates missing subdirectories on startup with safe permissions.

---

## 5. Verification & Test Summary

* **Stage 1 Tests:** 9/9 passed (`tests/test_stage1_storage_db.py`).
* **Historical ML Regression:** 43/43 passed with zero drift.
* **Total Active Test Suite:** **52 passed, 0 failed in 55.87s**.

---

## 6. Files Created, Modified, and Protected

### 6.1 Files Created in Stage 1
* [`backend/database/config.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/database/config.py)
* [`backend/database/repository.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/database/repository.py)
* [`backend/storage/config.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/storage/config.py)
* [`backend/storage/storage_manager.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/storage/storage_manager.py)
* [`backend/storage/__init__.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/storage/__init__.py)
* [`tests/test_stage1_storage_db.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/tests/test_stage1_storage_db.py)
* [`PHASE_5_STAGE_1_OCCURRENCE_AUDIT.md`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/PHASE_5_STAGE_1_OCCURRENCE_AUDIT.md)
* [`PHASE_5_STAGE_1_IMPLEMENTATION_REPORT.md`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/PHASE_5_STAGE_1_IMPLEMENTATION_REPORT.md)

### 6.2 Files Modified in Stage 1
* [`backend/database/models.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/database/models.py) (Upgraded to 10-table Phase 4 schema)
* [`backend/database/session.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/database/session.py) (Added WAL pragmas, foreign keys, and test session factory)
* [`backend/database/crud.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/database/crud.py) (Adapted to new schema while maintaining legacy compatibility)
* [`backend/api/main.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/api/main.py) (Updated Pydantic schema types to accept UUID strings)

### 6.3 Files Intentionally Protected from Modification (Frozen)
* `ml_core/` (All files)
* `checkpoints/` (All `.pt` checkpoint files)
* `experiments/` (All experimental scripts and configs)
* Historical test suites (`test_ml_core.py`, `test_phase1_pipeline.py`, `test_phase2_experiments.py`, `test_phase2b_experiments.py`, `test_veterinary_experiments.py`, `test_ingestion.py`, `test_api.py`, `test_doctor_workflow.py`).

---

## 7. Stage 2 Prerequisites & Readiness

Stage 1 storage and database foundations are complete, fully tested, and ready.  
**Prerequisites for Stage 2 (ML Inference Service):**
1. Checkpoint files in `checkpoints/` are verified.
2. `PredictionRepository`, `TelemetryRepository`, and `QualityRepository` are available for persisting Stage 2 model outputs.
3. Zero blockers exist.
