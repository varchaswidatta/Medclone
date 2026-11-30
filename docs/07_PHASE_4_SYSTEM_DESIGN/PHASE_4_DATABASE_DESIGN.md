# Phase 4 Database Design & Storage Schema Specification
## Local-First Relational Schema & Storage Hierarchy

---

## 1. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ CLINICAL_REPORTS : signs
    USERS ||--o{ DOCTOR_FEEDBACK : authors
    USERS ||--o{ AUDIT_LOGS : triggers

    UPLOADS ||--o{ PREDICTIONS : contains
    
    PREDICTIONS ||--o{ CLINICAL_REPORTS : generates
    PREDICTIONS ||--o{ DOCTOR_FEEDBACK : receives
    PREDICTIONS ||--|| ROUTING_TELEMETRY : records
    PREDICTIONS ||--|| QUALITY_METRICS : records
    PREDICTIONS ||--|| EXPLANATIONS : links

    USERS {
        int id PK
        string username UK
        string email UK
        string full_name
        string role
        string license_number
        datetime created_at
    }

    UPLOADS {
        int id PK
        string patient_id
        string filename
        string original_format
        string anatomical_site
        string modality
        string raw_file_path
        string processed_file_path
        int width
        int height
        datetime created_at
    }

    PREDICTIONS {
        int id PK
        int upload_id FK
        string benchmark_name
        string model_version
        int predicted_class
        string diagnosis_name
        float confidence_score
        string severity_grade
        datetime created_at
    }

    ROUTING_TELEMETRY {
        int id PK
        int prediction_id FK
        float stage_1_alpha
        float stage_1_beta
        float stage_2_alpha
        float stage_2_beta
        float stage_3_alpha
        float stage_3_beta
        float stage_4_alpha
        float stage_4_beta
        float mean_entropy
        json full_telemetry_json
    }

    QUALITY_METRICS {
        int id PK
        int prediction_id FK
        float laplacian_variance
        float fft_hfer
        float quality_vector_norm
        string clarity_grade
    }

    EXPLANATIONS {
        int id PK
        int prediction_id FK
        string cam_local_path
        string cam_global_path
        string cam_fused_path
        datetime generated_at
    }

    CLINICAL_REPORTS {
        int id PK
        int prediction_id FK
        int user_id FK
        string version
        string status
        string doctor_name
        text doctor_notes
        string final_diagnosis
        string pdf_path
        datetime signed_at
        datetime created_at
        datetime updated_at
    }

    DOCTOR_FEEDBACK {
        int id PK
        int prediction_id FK
        int user_id FK
        string doctor_name
        boolean agrees_with_ai
        int diagnostic_rating
        int localization_rating
        int routing_utility_rating
        text clinical_comments
        string corrected_diagnosis
        datetime created_at
    }

    AUDIT_LOGS {
        int id PK
        int user_id FK
        string action_type
        string entity_name
        int entity_id
        string ip_address
        json details_json
        datetime created_at
    }
```

---

## 2. Table Specifications & Column DDL

### Table 1: `users`
Represents clinicians, researchers, and system administrators.
- `id` (INTEGER, Primary Key, Auto Increment, Indexed)
- `username` (VARCHAR(100), Unique, Not Null, Indexed)
- `email` (VARCHAR(255), Unique, Not Null, Indexed)
- `full_name` (VARCHAR(255), Not Null)
- `role` (VARCHAR(50), Not Null, Default: `'doctor'`) — Allowed values: `'doctor'`, `'researcher'`, `'admin'`.
- `license_number` (VARCHAR(100), Nullable)
- `created_at` (DATETIME, Default: UTC Now)

### Table 2: `uploads`
Represents ingested medical image files and cases.
- `id` (INTEGER, Primary Key, Auto Increment, Indexed)
- `patient_id` (VARCHAR(100), Indexed, Default: `'ANON-CASE'`) — Anonymized patient/case identifier.
- `filename` (VARCHAR(255), Not Null) — Sanitized stored filename.
- `original_format` (VARCHAR(50), Not Null) — E.g., `'DICOM'`, `'NIFTI'`, `'PNG'`, `'JPEG'`, `'TIFF'`.
- `anatomical_site` (VARCHAR(100), Default: `'Thorax'`) — E.g., `'Thorax'`, `'Dermatology'`, `'Retina'`, `'Colon'`.
- `modality` (VARCHAR(100), Default: `'Radiography'`)
- `raw_file_path` (VARCHAR(500), Not Null) — Path in `storage/uploads/`.
- `processed_file_path` (VARCHAR(500), Not Null) — Standardized 224x224 raster in `storage/processed/`.
- `width` (INTEGER, Nullable) — Original width.
- `height` (INTEGER, Nullable) — Original height.
- `created_at` (DATETIME, Default: UTC Now)

### Table 3: `predictions`
Stores diagnostic predictions from the frozen MedViTV2 models.
- `id` (INTEGER, Primary Key, Auto Increment, Indexed)
- `upload_id` (INTEGER, ForeignKey to `uploads.id`, Not Null, Indexed)
- `benchmark_name` (VARCHAR(100), Not Null) — Target checkpoint benchmark.
- `model_version` (VARCHAR(100), Default: `'MedViTV2-Adaptive-v2.1'`)
- `predicted_class` (INTEGER, Not Null)
- `diagnosis_name` (VARCHAR(255), Not Null)
- `confidence_score` (FLOAT, Not Null) — Probability in $[0.0, 1.0]$.
- `severity_grade` (VARCHAR(100), Default: `'Moderate'`)
- `probabilities_json` (JSON, Nullable) — Dictionary of all class probabilities.
- `created_at` (DATETIME, Default: UTC Now)

### Table 4: `routing_telemetry`
Captures hierarchical per-stage routing gating weights.
- `id` (INTEGER, Primary Key, Auto Increment)
- `prediction_id` (INTEGER, ForeignKey to `predictions.id`, Unique, Not Null, Indexed)
- `stage_1_alpha` (FLOAT, Not Null) — Local branch weight $\alpha^1$.
- `stage_1_beta` (FLOAT, Not Null) — Global branch weight $\beta^1$.
- `stage_2_alpha` (FLOAT, Not Null)
- `stage_2_beta` (FLOAT, Not Null)
- `stage_3_alpha` (FLOAT, Not Null)
- `stage_3_beta` (FLOAT, Not Null)
- `stage_4_alpha` (FLOAT, Not Null)
- `stage_4_beta` (FLOAT, Not Null)
- `mean_entropy` (FLOAT, Not Null) — Routing entropy (nats).
- `full_telemetry_json` (JSON, Nullable)

### Table 5: `quality_metrics`
Records physical image quality descriptors extracted by the Quality Encoder.
- `id` (INTEGER, Primary Key, Auto Increment)
- `prediction_id` (INTEGER, ForeignKey to `predictions.id`, Unique, Not Null, Indexed)
- `laplacian_variance` (FLOAT, Not Null) — Differentiable sharpness variance.
- `fft_hfer` (FLOAT, Not Null) — 2D FFT High-Frequency Energy Ratio.
- `quality_vector_norm` (FLOAT, Not Null) — L2 norm of $\mathbf{d} \in \mathbb{R}^{16}$.
- `clarity_grade` (VARCHAR(100), Default: `'High Clarity'`)

### Table 6: `explanations`
Links generated multi-branch Grad-CAM heatmap overlay image files.
- `id` (INTEGER, Primary Key, Auto Increment)
- `prediction_id` (INTEGER, ForeignKey to `predictions.id`, Unique, Not Null, Indexed)
- `cam_local_path` (VARCHAR(500), Not Null) — DiNA Local CAM path in `storage/explanations/`.
- `cam_global_path` (VARCHAR(500), Not Null) — KAN Global CAM path.
- `cam_fused_path` (VARCHAR(500), Not Null) — Adaptive Fused CAM path.
- `generated_at` (DATETIME, Default: UTC Now)

### Table 7: `clinical_reports`
Maintains versioned clinical summary PDF documents.
- `id` (INTEGER, Primary Key, Auto Increment, Indexed)
- `prediction_id` (INTEGER, ForeignKey to `predictions.id`, Not Null, Indexed)
- `user_id` (INTEGER, ForeignKey to `users.id`, Nullable)
- `version` (VARCHAR(20), Default: `'1.0'`) — E.g., `'1.0'` (AI Draft), `'1.1'` (Reviewed), `'2.0'` (Approved).
- `status` (VARCHAR(50), Default: `'draft'`) — E.g., `'draft'`, `'reviewed'`, `'approved'`.
- `doctor_name` (VARCHAR(255), Default: `'AI Autonomous Triage'`)
- `doctor_notes` (TEXT, Nullable)
- `final_diagnosis` (VARCHAR(255), Not Null)
- `pdf_path` (VARCHAR(500), Nullable) — PDF file path in `storage/reports/`.
- `signed_at` (DATETIME, Nullable)
- `created_at` (DATETIME, Default: UTC Now)
- `updated_at` (DATETIME, Default: UTC Now)

### Table 8: `doctor_feedback`
Collects clinician ratings, agreement audits, and diagnostic corrections.
- `id` (INTEGER, Primary Key, Auto Increment, Indexed)
- `prediction_id` (INTEGER, ForeignKey to `predictions.id`, Not Null, Indexed)
- `user_id` (INTEGER, ForeignKey to `users.id`, Nullable)
- `doctor_name` (VARCHAR(255), Default: `'Reviewing Clinician'`)
- `agrees_with_ai` (BOOLEAN, Default: True)
- `diagnostic_rating` (INTEGER, Default: 5) — 1 to 5 stars.
- `localization_rating` (INTEGER, Default: 5) — Grad-CAM quality 1 to 5 stars.
- `routing_utility_rating` (INTEGER, Default: 5) — Routing telemetry utility 1 to 5 stars.
- `clinical_comments` (TEXT, Nullable)
- `corrected_diagnosis` (VARCHAR(255), Nullable)
- `created_at` (DATETIME, Default: UTC Now)

### Table 9: `audit_logs`
Provides an immutable security trail of state-changing operations.
- `id` (INTEGER, Primary Key, Auto Increment, Indexed)
- `user_id` (INTEGER, ForeignKey to `users.id`, Nullable)
- `action_type` (VARCHAR(100), Not Null) — E.g., `'CASE_CREATED'`, `'INFERENCE_EXECUTED'`, `'REPORT_SIGNED'`.
- `entity_name` (VARCHAR(100), Not Null) — Target table name.
- `entity_id` (INTEGER, Nullable)
- `ip_address` (VARCHAR(45), Nullable)
- `details_json` (JSON, Nullable)
- `created_at` (DATETIME, Default: UTC Now)

---

## 3. Local File Storage Hierarchy & Naming Convention

```
storage/
├── uploads/
│   └── {case_id}_{timestamp}_{sanitized_name}.{ext}
├── processed/
│   └── {case_id}_preprocessed_224x224.png
├── explanations/
│   ├── {prediction_id}_cam_local.png
│   ├── {prediction_id}_cam_global.png
│   └── {prediction_id}_cam_fused.png
├── reports/
│   └── Report_{patient_id}_v{version}_{timestamp}.pdf
└── temporary/
    └── {uuid4}_scratch.{ext}
```

---

## 4. SQLite to PostgreSQL Migration Strategy

1. **ORM Standard Compliance:** All tables are modeled with SQLAlchemy declarative syntax using portable ANSI SQL types (`Integer`, `String`, `Float`, `Boolean`, `Text`, `DateTime`, `JSON`).
2. **Connection Portability:** Switching from local SQLite to PostgreSQL requires only updating the environment variable `DATABASE_URL`:
   - SQLite: `sqlite:///./medvit_clinical.db`
   - PostgreSQL: `postgresql://medvit_user:password@localhost:5432/medvit_clinical`
