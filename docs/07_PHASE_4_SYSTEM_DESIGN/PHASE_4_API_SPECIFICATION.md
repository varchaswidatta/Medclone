# Phase 4 REST API Specification & Endpoint Contracts
## FastAPI Application Interface Specification

---

## 1. API Design Principles & Global Standards

- **Protocol:** HTTP/1.1 REST over JSON and Multipart Form-Data.
- **Base URI:** `http://localhost:8000/api/v1`
- **Standard Response Envelope:**
  ```json
  {
    "status": "success",
    "data": { ... },
    "error": null,
    "timestamp": "2026-09-13T12:00:00Z"
  }
  ```
- **Standard Error Format:**
  ```json
  {
    "status": "error",
    "data": null,
    "error": {
      "code": "INVALID_IMAGE_FORMAT",
      "message": "Uploaded file is corrupted or unsupported. Supported formats: PNG, JPEG, TIFF, DICOM, NIfTI.",
      "details": {}
    },
    "timestamp": "2026-09-13T12:00:00Z"
  }
  ```

---

## 2. API Endpoint Matrix

| Method | Endpoint Path | Primary Responsibility | Request Payload | Response Status |
| :--- | :--- | :--- | :--- | :---: |
| `GET` | `/api/v1/health` | System health check & GPU status | None | 200 OK |
| `POST` | `/api/v1/cases/analyze` | Unified upload, preprocessing & inference | Multipart (`file`, `benchmark_name`, `patient_id`) | 200 OK |
| `GET` | `/api/v1/cases` | Paginated case history list | Query params (`limit`, `offset`, `search`) | 200 OK |
| `GET` | `/api/v1/cases/{case_id}` | Full case details & historical results | URL Path `case_id` | 200 OK |
| `GET` | `/api/v1/cases/{case_id}/explanations` | Multi-Branch Grad-CAM heatmaps | URL Path `case_id` | 200 OK |
| `POST` | `/api/v1/cases/{case_id}/feedback` | Record clinician feedback & rating | JSON (`agrees_with_ai`, `rating`, `comments`) | 201 Created |
| `POST` | `/api/v1/cases/{case_id}/report` | Generate/update versioned PDF report | JSON (`doctor_name`, `notes`, `approved`) | 201 Created |
| `GET` | `/api/v1/cases/{case_id}/report/download`| Stream PDF report binary file | URL Path `case_id` | 200 OK (PDF Stream) |
| `GET` | `/api/v1/benchmarks` | List available frozen model checkpoints | None | 200 OK |
| `GET` | `/api/v1/audit/logs` | Query audit trail for administrative review | Query params (`limit`, `action_type`) | 200 OK |

---

## 3. Detailed Endpoint Contracts

### 3.1 Unified Case Ingestion & Inference: `POST /api/v1/cases/analyze`
Executes file validation, format decoding, 2D slice extraction, Quality Encoder evaluation, frozen MedViTV2 adaptive inference, and Grad-CAM generation in one transaction.

#### Request Parameters (Multipart Form-Data):
- `file` (Binary File, Required): The medical image file ($\le 50\text{ MB}$).
- `benchmark_name` (String, Required): One of `pneumoniamnist`, `dermamnist`, `chestmnist`, `retinamnist`, `pathmnist`, `canine_thoracic_xray`.
- `patient_id` (String, Optional, Default: `"ANON-CASE"`): Anonymized patient/case identifier.
- `anatomical_site` (String, Optional, Default: `"Thorax"`).

#### Success Response (200 OK):
```json
{
  "status": "success",
  "data": {
    "case_id": 104,
    "patient_id": "CANINE-RAD-204",
    "benchmark": "canine_thoracic_xray",
    "model_version": "MedViTV2-Adaptive-v2.1",
    "prediction": {
      "predicted_class_index": 1,
      "predicted_class_name": "Canine Cardiomegaly",
      "confidence_score": 0.8425,
      "severity_grade": "Severe",
      "probabilities": {
        "Normal Canine Radiograph": 0.0821,
        "Canine Cardiomegaly": 0.8425,
        "Canine Microcardia": 0.0754
      }
    },
    "quality_telemetry": {
      "laplacian_variance": 0.070355,
      "fft_hfer": 0.010712,
      "quality_vector_norm": 3.9986,
      "clarity_status": "High Clarity"
    },
    "routing_telemetry": {
      "dominant_pathway": "Balanced Adaptive",
      "stage_1": {"alpha": 0.5017, "beta": 0.4983, "routing_entropy": 0.6931},
      "stage_2": {"alpha": 0.4990, "beta": 0.5010, "routing_entropy": 0.6931},
      "stage_3": {"alpha": 0.5003, "beta": 0.4997, "routing_entropy": 0.6931},
      "stage_4": {"alpha": 0.5012, "beta": 0.4988, "routing_entropy": 0.6931}
    },
    "explainability": {
      "cam_local_base64": "data:image/png;base64,iVBORw0KGgoAAA...",
      "cam_global_base64": "data:image/png;base64,iVBORw0KGgoAAA...",
      "cam_fused_base64": "data:image/png;base64,iVBORw0KGgoAAA..."
    },
    "created_at": "2026-09-13T12:00:00Z"
  }
}
```

---

### 3.2 Doctor Feedback Submission: `POST /api/v1/cases/{case_id}/feedback`

#### Request Body (JSON):
```json
{
  "doctor_name": "Dr. Sarah Jenkins, DVM",
  "agrees_with_ai": true,
  "diagnostic_rating": 5,
  "localization_rating": 5,
  "routing_utility_rating": 4,
  "clinical_comments": "Grad-CAM localized the enlarged left ventricular silhouette accurately.",
  "corrected_diagnosis": null
}
```

#### Success Response (201 Created):
```json
{
  "status": "success",
  "data": {
    "feedback_id": 42,
    "case_id": 104,
    "status": "RECORDED",
    "created_at": "2026-09-13T12:05:00Z"
  }
}
```

---

### 3.3 Clinical PDF Report Generation: `POST /api/v1/cases/{case_id}/report`

#### Request Body (JSON):
```json
{
  "doctor_name": "Dr. Sarah Jenkins, DVM",
  "doctor_license": "VET-98421",
  "doctor_notes": "Radiographic findings confirm moderate-to-severe cardiomegaly. Recommend echocardiogram.",
  "approved": true
}
```

#### Success Response (201 Created):
```json
{
  "status": "success",
  "data": {
    "report_id": 18,
    "case_id": 104,
    "version": "2.0",
    "status": "approved",
    "download_url": "/api/v1/cases/104/report/download",
    "signed_at": "2026-09-13T12:10:00Z"
  }
}
```

---

### 3.4 Report Binary Download: `GET /api/v1/cases/{case_id}/report/download`
Streams the compiled ReportLab PDF binary with `Content-Type: application/pdf` and header `Content-Disposition: inline; filename="Report_CANINE-RAD-204_v2.0.pdf"`.
