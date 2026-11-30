# PHASE 5 — STAGE 6 API INTEGRATION REPORT
## REST API ENDPOINTS & LIFESPAN ROUTING SPECIFICATION

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Stage:** Phase 5 — Stage 6: PDF Report Generation Pipeline  
**Status:** COMPLETED, AUDITED, AND VERIFIED  
**Gateway:** FastAPI Application Gateway (`backend/api/routers/reports.py`)  

---

### 1. API Route Catalog & Operation Signatures

The reporting pipeline introduces four dedicated endpoints mounted under `/api/v1/reports`, integrated seamlessly into the existing FastAPI application lifecycle.

```
+---------------------------------------------------------------------------------------------------------+
|                                    STAGE 6 REST API ENDPOINT CATALOG                                    |
+--------+------------------------------------+--------------------------+---------------+----------------+
| Method | Endpoint Route                     | Primary Function         | Roles Allowed | Response Type  |
+--------+------------------------------------+--------------------------+---------------+----------------+
| POST   | /api/v1/reports/generate           | Generate 2-Page PDF      | DOCTOR, ADMIN | JSON (Meta)    |
| GET    | /api/v1/reports/{report_id}        | Retrieve Report Metadata | DOCTOR, ADMIN | JSON (Meta)    |
| GET    | /api/v1/reports/{report_id}/artifact| Binary PDF Stream        | DOCTOR, ADMIN | application/pdf|
| GET    | /api/v1/reports/case/{case_id}     | List Reports for Case    | DOCTOR, ADMIN | JSON (List)    |
+--------+------------------------------------+--------------------------+---------------+----------------+
```

---

### 2. Detailed Endpoint Specifications

#### 1. POST `/api/v1/reports/generate`
- **Summary:** Generates, validates, and persists a two-page clinical PDF report.
- **Request Headers:** `Authorization: Bearer <jwt_token>`, `X-Request-ID: <correlation_uuid>` (optional).
- **Request Body (`ReportCreateRequest`):**
  ```json
  {
    "prediction_id": "4a1b0213-3982-4115-8c76-d183d29a0081",
    "case_id": "9b1284a1-8d2a-45bb-b3f9-67290bc98311",
    "doctor_notes": "Right middle lobe consolidation noted, consistent with bacterial pneumonia.",
    "status": "approved",
    "version": "1.0"
  }
  ```
- **Response Status:** `201 Created`
- **Response Body (`ReportResponse`):**
  ```json
  {
    "id": "e81741e2-b912-4aa8-9273-df2784719023",
    "case_id": "9b1284a1-8d2a-45bb-b3f9-67290bc98311",
    "prediction_id": "4a1b0213-3982-4115-8c76-d183d29a0081",
    "explanation_id": "1c7a8b92-41a2-46bb-8891-d8900bb77210",
    "doctor_id": "f891a2bc-3312-42bb-9012-ba781190bc22",
    "doctor_notes": "Right middle lobe consolidation noted, consistent with bacterial pneumonia.",
    "status": "approved",
    "version": "1.0",
    "storage_reference": "reports/e81741e2-b912-4aa8-9273-df2784719023.pdf",
    "file_size_bytes": 142589,
    "sha256_checksum": "7c489ab812f8e123...",
    "download_url": "/api/v1/reports/e81741e2-b912-4aa8-9273-df2784719023/artifact",
    "created_at": "2026-09-13T11:32:45.192Z",
    "updated_at": "2026-09-13T11:32:45.192Z"
  }
  ```

#### 2. GET `/api/v1/reports/{report_id}`
- **Summary:** Retrieves metadata and status for a previously generated report.
- **Path Parameter:** `report_id` (UUIDv4).
- **Response Status:** `200 OK`
- **Error Codes:** `404 Not Found` (invalid report ID), `401 Unauthorized`.

#### 3. GET `/api/v1/reports/{report_id}/artifact`
- **Summary:** Streams the physical binary PDF file with appropriate HTTP headers.
- **Path Parameter:** `report_id` (UUIDv4).
- **Response Status:** `200 OK`
- **Response Headers:**
  - `Content-Type: application/pdf`
  - `Content-Disposition: inline; filename="medvit_report_<report_id>.pdf"`
  - `Content-Length: <byte_count>`
- **Security Protections:** Resolves path exclusively via `StorageManager.get_absolute_path()`; checks that file exists inside `data/reports/` and blocks path traversal attempts.

#### 4. GET `/api/v1/reports/case/{case_id}`
- **Summary:** Lists all clinical report versions associated with a parent case.
- **Path Parameter:** `case_id` (UUIDv4).
- **Response Status:** `200 OK`
- **Response Body:** Array of `ReportResponse` objects ordered by creation timestamp.

---

### 3. Application Lifespan & Directory Initialization

During FastAPI lifespan startup (`backend/api/main.py`), the storage manager creates and validates the dedicated reports subfolder:
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite tables & ensure reports storage directory exists
    init_db()
    os.makedirs(storage_manager.reports_dir, exist_ok=True)
    yield
```

---

### 4. Audit Trail Integration

Report operations automatically emit immutable administrative audit log entries:
1. `REPORT_GENERATED`: Triggered on successful PDF compilation and database commit with event details `{"report_id": ..., "case_id": ..., "prediction_id": ..., "status": ...}`.
2. `REPORT_ARTIFACT_STREAMED`: Triggered when an authenticated clinician streams the binary PDF artifact.

---

### 5. API Integration Verdict

```
+------------------------------------------------------------------+
|                     STAGE 6 API INTEGRATION                      |
+------------------------------------------------------------------+
|  Router Registration:          PASS (Mounted at /api/v1/reports) |
|  Binary PDF Streaming:         PASS (application/pdf headers)    |
|  Lifespan Directory Provision: PASS (data/reports initialized)   |
|  Audit Trail Integration:      PASS (REPORT_GENERATED logged)    |
|  Status:                       PRODUCTION-READY & VERIFIED       |
+------------------------------------------------------------------+
```
