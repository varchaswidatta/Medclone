# PHASE 5 — STAGE 5: API CONTRACT AUDIT
## MedViTV2 Adaptive Feature Routing Clinical System
### Full Endpoint Matrix, Request/Response Envelopes, Database, and Storage Effects

**Date:** 2026-09-13  
**Auditor:** Antigravity AI Systems Engineer  
**Stage:** Phase 5 — Stage 5 (FastAPI Application & Workflow Endpoints)  
**Status:** 100% COMPLIANT WITH PHASE 4 API SPECIFICATION  

---

## 1. Global Contract Standards

1. **Protocol:** HTTP/1.1 REST over JSON and Multipart Form-Data.
2. **Base URI:** `http://localhost:8000/api/v1` (with `/health` and `/api/v1/health` probes).
3. **Success Response Structure:**
   ```json
   {
     "status": "success",
     "data": { ... },
     "error": null,
     "timestamp": "2026-09-13T12:00:00Z"
   }
   ```
4. **Standard Error Envelope:**
   ```json
   {
     "status": "error",
     "data": null,
     "error": {
       "code": "INVALID_IMAGE_FORMAT",
       "message": "Uploaded file is corrupted or unsupported.",
       "request_id": "8f7e2a1b-3c4d-4e5f-a6b7-c8d9e0f1a2b3"
     },
     "timestamp": "2026-09-13T12:00:00Z"
   }
   ```

---

## 2. Comprehensive Endpoint Audit Matrix

### 2.1 Health & Diagnostics

#### `GET /health` & `GET /api/v1/health`
- **Auth:** None (Public).
- **Request Schema:** None.
- **Response Schema:** `HealthResponse` (`status`, `model`, `version`, `timestamp`).
- **HTTP Statuses:** 200 OK.
- **Database Effects:** None.
- **Storage Effects:** None.
- **ML Effects:** None.

#### `GET /health/ready`
- **Auth:** None (Public).
- **Request Schema:** None.
- **Response Schema:** `ReadinessResponse` (`status`, `database_connected`, `storage_operational`, `flagship_checkpoint_verified`, `default_benchmark`, `timestamp`).
- **HTTP Statuses:** 200 OK, 503 Service Unavailable.
- **Database Effects:** `SELECT 1` ping.
- **Storage Effects:** Checks directory existence.
- **ML Effects:** Checks `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` existence.

---

### 2.2 Authentication & Clinician Profile

#### `POST /api/v1/auth/register`
- **Auth:** Public.
- **Request Schema:** `UserRegisterRequest` (`username`, `email`, `password`, `full_name`, `role`, `license_number`).
- **Response Schema:** `UserResponse`.
- **HTTP Statuses:** 201 Created, 400 Validation Failure, 409 Username/Email Conflict.
- **Database Effects:** Inserts `User` row; inserts `AuditLog` (`USER_REGISTERED`).
- **Storage Effects:** None.
- **ML Effects:** None.

#### `POST /api/v1/auth/login`
- **Auth:** Public.
- **Request Schema:** `UserLoginRequest` (`username`, `password`).
- **Response Schema:** `TokenResponse` (`access_token`, `token_type`, `expires_in_seconds`, `user_id`, `username`, `role`).
- **HTTP Statuses:** 200 OK, 401 Unauthorized.
- **Database Effects:** Inserts `AuditLog` (`LOGIN_SUCCESS` or `LOGIN_FAILED`).
- **Storage Effects:** None.
- **ML Effects:** None.

#### `GET /api/v1/auth/me`
- **Auth:** Bearer JWT required.
- **Request Schema:** None.
- **Response Schema:** `UserResponse`.
- **HTTP Statuses:** 200 OK, 401 Unauthorized.
- **Database Effects:** Queries `User` table by token subject UUID.

---

### 2.3 Clinical Case Study Management

#### `POST /api/v1/cases`
- **Auth:** Optional / Authenticated (`DOCTOR`, `ADMIN`).
- **Request Schema:** `CaseCreateRequest` (`patient_synthetic_id`, `modality`, `body_part`, `patient_age`, `patient_sex`, `clinical_notes`).
- **Response Schema:** `CaseResponse`.
- **HTTP Statuses:** 201 Created, 422 Unprocessable Entity.
- **Database Effects:** Inserts `Case` row; inserts `AuditLog` (`CASE_CREATED`).

#### `GET /api/v1/cases`
- **Auth:** Optional / Authenticated.
- **Request Schema:** Query params (`status`, `limit`, `offset`).
- **Response Schema:** `CaseListResponse`.
- **HTTP Statuses:** 200 OK.
- **Database Effects:** Queries `Case` records with limit and offset.

#### `GET /api/v1/cases/{case_id}`
- **Auth:** Optional / Authenticated.
- **Request Schema:** Path `case_id`.
- **Response Schema:** `CaseResponse`.
- **HTTP Statuses:** 200 OK, 404 Not Found.
- **Database Effects:** Queries `Case` with joined `Upload`, `Prediction`, and `ClinicalReport` relations.

#### `PATCH /api/v1/cases/{case_id}/status`
- **Auth:** Optional / Authenticated.
- **Request Schema:** `CaseUpdateRequest` (`status`, `clinical_notes`).
- **Response Schema:** `CaseResponse`.
- **HTTP Statuses:** 200 OK, 404 Not Found.
- **Database Effects:** Updates `Case.status` and `Case.clinical_notes`; inserts `AuditLog` (`CASE_UPDATED`).

---

### 2.4 Medical Image Ingestion & Uploads

#### `POST /api/v1/cases/{case_id}/upload` & `POST /api/v1/uploads`
- **Auth:** Optional / Authenticated.
- **Request Schema:** Multipart Form (`file`, `benchmark_name`, `species`, `patient_id`).
- **Response Schema:** `UploadResponse` (safe identifiers only, physical paths stripped).
- **HTTP Statuses:** 201 Created, 400 Corrupted/Empty File, 404 Case Not Found, 413 File Too Large (>50MB), 415 Unsupported Media Type.
- **Database Effects:** Inserts `Upload` row with SHA-256 digest; inserts `AuditLog` (`IMAGE_UPLOADED`).
- **Storage Effects:** Saves file securely to `storage/uploads/<uuid>.<ext>` using `StorageManager`.
- **ML Effects:** Executes Stage 3 image security, format decoding, 2D slice selection, and ImageNet standardization.

#### `GET /api/v1/uploads/{upload_id}`
- **Auth:** Optional / Authenticated.
- **Request Schema:** Path `upload_id`.
- **Response Schema:** `UploadResponse`.
- **HTTP Statuses:** 200 OK, 404 Not Found.
- **Database Effects:** Queries `Upload` table.

---

### 2.5 ML Inference & Routing Telemetry

#### `POST /api/v1/uploads/{upload_id}/predict`
- **Auth:** Optional / Authenticated.
- **Request Schema:** `PredictionRequest` (`benchmark_name`).
- **Response Schema:** `PredictionResponse` (task-aware class distribution, confidence, routing, and quality metrics).
- **HTTP Statuses:** 201 Created, 400 Unknown Benchmark, 404 Upload Not Found, 500 Inference Failure, 503 Checkpoint Integrity Error.
- **Database Effects:**
  - Inserts `Prediction` row.
  - Inserts `RoutingTelemetry` row ($\alpha, \beta$, dominant branch, per-stage telemetry).
  - Inserts `QualityMetric` row ($||d||_2$ norm, Laplacian variance, HFER).
  - Inserts `AuditLog` (`PREDICTION_EXECUTED`).
- **Storage Effects:** Reads physical image bytes from `storage/uploads/`.
- **ML Effects:** Executes Stage 2 `InferenceService` forward pass on frozen checkpoint without mutating weights.

#### `GET /api/v1/predictions/{prediction_id}`
- **Auth:** Optional / Authenticated.
- **Request Schema:** Path `prediction_id`.
- **Response Schema:** `PredictionResponse`.
- **HTTP Statuses:** 200 OK, 404 Not Found.
- **Database Effects:** Queries `Prediction` with joined telemetry and feedback relations.

#### `GET /api/v1/predictions/{prediction_id}/telemetry`
- **Auth:** Optional / Authenticated.
- **Request Schema:** Path `prediction_id`.
- **Response Schema:** `{ prediction_id, routing_telemetry, quality_telemetry }`.
- **HTTP Statuses:** 200 OK, 404 Not Found.

---

### 2.6 Multi-Branch Grad-CAM & Quad-CAM Explainability

#### `POST /api/v1/predictions/{prediction_id}/explain`
- **Auth:** Optional / Authenticated.
- **Request Schema:** `ExplanationRequest` (`target_class`, `colormap`, `overlay_alpha`).
- **Response Schema:** `ExplanationResponse` (`artifacts`, `visuals_base64`, `target_class_index`, `colormap`).
- **HTTP Statuses:** 201 Created, 400 Invalid Target Class, 404 Prediction Not Found, 500 Explainability Error.
- **Database Effects:** Inserts `Explanation` row; inserts `AuditLog` (`EXPLANATION_GENERATED`).
- **Storage Effects:** Saves CAM overlays (`_local.png`, `_global.png`, `_fused.png`) and 2x2 composite (`_quadcam_2x2.png`) in `storage/explanations/`.
- **ML Effects:** Executes Stage 4 `GradCAMService` with isolated autograd and restores parameter zero-grad state.

#### `GET /api/v1/explanations/{explanation_id}/artifacts/{artifact_type}`
- **Auth:** Optional / Authenticated.
- **Request Schema:** Path `explanation_id`, Path `artifact_type` (`fused`, `local`, `global`, `composite`, `input`).
- **Response Schema:** Binary stream `image/png`.
- **HTTP Statuses:** 200 OK, 404 Not Found.
- **Storage Effects:** Securely reads and streams PNG file; strictly blocks path traversal.

---

### 2.7 Clinician Feedback & Audit Trail

#### `POST /api/v1/predictions/{prediction_id}/feedback`
- **Auth:** Optional / Authenticated.
- **Request Schema:** `DoctorFeedbackRequest` (`agrees_with_ai`, `diagnostic_accuracy_rating`, `localization_rating`, `routing_utility_rating`, `clinical_comments`, `corrected_diagnosis`).
- **Response Schema:** `DoctorFeedbackResponse`.
- **HTTP Statuses:** 201 Created, 404 Prediction Not Found.
- **Database Effects:** Inserts `DoctorFeedback` row; inserts `AuditLog` (`FEEDBACK_SUBMITTED`).
- **ML Effects:** Zero online learning; feedback remains application data only.

#### `GET /api/v1/audit/logs`
- **Auth:** Authenticated (`ADMIN` / authorized reviewer).
- **Request Schema:** Query params (`action`, `resource`, `limit`, `offset`).
- **Response Schema:** `AuditLogListResponse`.
- **HTTP Statuses:** 200 OK.
- **Database Effects:** Queries `AuditLog` table ordered by timestamp descending.
