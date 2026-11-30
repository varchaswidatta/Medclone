# PHASE 5 — STAGE 7.5 END-TO-END WORKFLOW AUDIT
## END-TO-END EXECUTION TRACE, POSITIVE & NEGATIVE WORKFLOW VERIFICATION

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Audit Stage:** Phase 5 — Stage 7.5 (Forensic Audit)  
**Date:** 2026-09-14  
**Audit Scope:** End-to-End Positive Pipeline Execution & Negative Failure Boundary Testing  
**Status:** FULL WORKFLOW VERIFIED ACROSS CODEBASE  

---

### 1. Positive Golden Workflow Execution Trace

```
+----+-----------------------+-----------------------------+-------------------------------+------------------------------------------+
| Step| Action / Event        | Triggering UI Component     | Invoked Service & REST Route  | Response & State Update Effect           |
+----+-----------------------+-----------------------------+-------------------------------+------------------------------------------+
| 1  | Clinician Sign-In     | LoginPage.jsx               | POST /api/v1/auth/login       | AuthContext receives token; sets memory  |
| 2  | Profile Hydration     | Navbar.jsx / AuthContext    | GET /api/v1/auth/me           | Clinician name & DOCTOR role set in state|
| 3  | Launch Studio         | DashboardPage.jsx           | Navigate to /cases/new        | Mounts DiagnosticStudioPage.jsx          |
| 4  | Ingest Scan           | IngestionDropzone.jsx       | POST /api/v1/cases/analyze    | Validates PNG/DICOM/NIfTI (<=50MB)       |
| 5  | Prediction Finding    | FindingsCard.jsx            | CaseContext.activePrediction  | Displays "Pneumonia", 94.25%, prob bars  |
| 6  | Image Quality Norms   | QualityCard.jsx             | QualityTelemetryResponse      | Renders Laplacian var, FFT HFER, L2 norm |
| 7  | Adaptive Routing      | TelemetryGauge.jsx          | RoutingTelemetryResponse      | Renders 4-stage α/β gauges, entropy nats |
| 8  | Quad-CAM Attribution  | QuadCamViewer.jsx           | ExplanationResponse           | Renders 2x2 grid (Input, Local, Global,  |
|    |                       |                             |                               | Fused) with opacity slider & colormap    |
| 9  | Doctor Review         | DoctorFeedbackModal.jsx     | POST /api/v1/predictions/fb   | Immutably attaches 5-star review to pred |
| 10 | Compile Clinical PDF  | ReportModal.jsx             | POST /api/v1/reports/generate | ReportLab builds 2-page PDF in storage   |
| 11 | Stream PDF Preview    | ReportModal.jsx (iframe)    | GET /api/v1/reports/:id/art   | Renders binary PDF stream with download  |
| 12 | Case Audit Inspection | CasesPage.jsx / Detail      | GET /api/v1/cases             | Case appears in registry with status     |
+----+-----------------------+-----------------------------+-------------------------------+------------------------------------------+
```

---

### 2. Negative Workflow & Edge-Case Fault Testing

| Negative Scenario | Trigger Condition | Handled Mechanism | Observed Behavior |
| :--- | :--- | :--- | :--- |
| **Unsupported File Format** | Dropping `.exe` or `.txt` into dropzone | `IngestionDropzone.validateAndSetFile()` | Displays inline error banner; blocks network call. |
| **Oversized File ($>50\text{MB}$)**| Selecting file $>50\text{MB}$ | `file.size > MAX_FILE_SIZE_BYTES` | Displays clear size limit error; blocks upload. |
| **Unauthenticated Navigation**| Direct navigation to `/dashboard` | `AuthGuard.jsx` | Redirects to `/login` with `state: { from: location }`. |
| **Unauthorized Role Access** | `DOCTOR` user navigating to `/admin` | `AuthGuard.jsx (requiredRole="ADMIN")` | Renders accessible 403 Forbidden screen. |
| **Missing Case Study UUID** | Navigating to `/cases/unknown-uuid` | `CaseDetailPage.jsx` | Catches 404 and displays `ErrorAlert` + Return CTA. |
| **Session Expiration (401)** | Expired Bearer token on API call | `api.js` response interceptor | Clears in-memory token and redirects user to `/login`. |
| **Network Timeout** | Backend request hanging $>30\text{s}$ | `AbortController` in `api.js` | Emits user-safe timeout error with correlation Request ID.|

---

### 3. End-to-End Audit Verdict

- **Integration Integrity:** Fully operational across all 12 positive pipeline steps and 7 negative failure modes.
- **Data Authenticity:** 100% backend-driven; zero artificial client-side mock data.
