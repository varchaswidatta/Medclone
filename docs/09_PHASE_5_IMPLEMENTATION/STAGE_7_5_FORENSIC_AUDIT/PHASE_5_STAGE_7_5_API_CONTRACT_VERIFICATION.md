# PHASE 5 — STAGE 7.5 API CONTRACT VERIFICATION
## REST GATEWAY BINDINGS, SCHEMA MAPPINGS, AND ERROR ENVELOPE VERIFICATION

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Audit Stage:** Phase 5 — Stage 7.5 (Forensic Audit)  
**Date:** 2026-09-14  
**Status:** 100% ENDPOINT COMPLIANCE VERIFIED  

---

### 1. Endpoint Verification Matrix

```
+------------------------------------------------------------------------------------------------------------------+
|                                        API CONTRACT VERIFICATION MATRIX                                          |
+--------+------------------------------------+--------------------------+--------------------+--------------------+
| Method | Endpoint Route                     | Frontend Service Call    | Request Payload    | Response Payload   |
+--------+------------------------------------+--------------------------+--------------------+--------------------+
| GET    | /health                            | adminService.getHealth   | None               | HealthResponse     |
| GET    | /health/ready                      | adminService.getReadiness| None               | ReadinessResponse  |
| POST   | /api/v1/auth/login                 | authService.login        | JSON (user, pass)  | TokenResponse      |
| GET    | /api/v1/auth/me                    | authService.getProfile   | None (Bearer JWT)  | UserResponse       |
| POST   | /api/v1/auth/register              | authService.register     | JSON (user info)   | UserResponse       |
| POST   | /api/v1/cases                      | caseService.createCase   | JSON (patient, mod)| CaseResponse       |
| GET    | /api/v1/cases                      | caseService.listCases    | Query Params       | CaseListResponse   |
| GET    | /api/v1/cases/{id}                 | caseService.getCase      | Path: id           | CaseResponse       |
| PATCH  | /api/v1/cases/{id}/status          | caseService.updateStatus | JSON (status)      | CaseResponse       |
| POST   | /api/v1/cases/analyze              | caseService.analyzeUnified| Multipart Form     | UnifiedResponse    |
| POST   | /api/v1/uploads                    | studioService.uploadImage| Multipart Form     | UploadResponse     |
| GET    | /api/v1/models                     | studioService.listModels | None               | ModelBenchmarkInfo |
| GET    | /api/benchmark-stats               | studioService.getStats   | None               | Dict (GFLOPs, etc) |
| POST   | /api/v1/uploads/{id}/predict       | studioService.predict    | JSON (benchmark)   | PredictionResponse |
| GET    | /api/v1/predictions/{id}           | studioService.getPred    | Path: id           | PredictionResponse |
| GET    | /api/v1/predictions/{id}/telemetry | studioService.getTelem   | Path: id           | TelemetryResponse  |
| POST   | /api/v1/predictions/{id}/explain   | studioService.generateExp| JSON (target_class)| ExplanationResponse|
| GET    | /api/v1/explanations/{id}          | studioService.getExp     | Path: id           | ExplanationResponse|
| GET    | /api/v1/explanations/{id}/artifacts| studioService.getArtUrl  | Path: id, type     | Binary (image/png) |
| POST   | /api/v1/predictions/{id}/feedback  | feedbackService.submit   | JSON (ratings)     | FeedbackResponse   |
| GET    | /api/v1/cases/{id}/feedback        | feedbackService.listCase | Path: id           | FeedbackResponse[] |
| POST   | /api/v1/reports/generate           | reportService.generate   | JSON (pred_id, etc)| ReportResponse     |
| GET    | /api/v1/reports/{id}               | reportService.getReport  | Path: id           | ReportResponse     |
| GET    | /api/v1/reports/{id}/artifact      | reportService.getArtUrl  | Path: id           | Binary (app/pdf)   |
| GET    | /api/v1/reports/case/{case_id}     | reportService.listReports| Path: case_id      | ReportResponse[]   |
| GET    | /api/v1/audit/logs                 | adminService.getAuditLogs| Query Params       | AuditLogListResp   |
+--------+------------------------------------+--------------------------+--------------------+--------------------+
```

---

### 2. Error Envelope & Exception Handling

The centralized API client in `frontend/src/services/api.js` verifies:
- `400 BAD REQUEST` $\rightarrow$ Surfaces formatted validation errors.
- `401 UNAUTHORIZED` $\rightarrow$ Automatically purges in-memory token and redirects to `/login`.
- `403 FORBIDDEN` $\rightarrow$ Triggers `AuthGuard` 403 Access Denied view.
- `404 NOT FOUND` $\rightarrow$ Renders `EmptyState` or `ErrorAlert` with retry action.
- `413 / 415` $\rightarrow$ Intercepted client-side in `IngestionDropzone.jsx` prior to dispatch.
- `500 / 503` $\rightarrow$ Normalized into user-safe message with `requestId` for audit log correlation. Zero raw Python stack traces exposed.

---

### 3. API Contract Audit Verdict

- **Contract Gaps:** Zero contract gaps.
- **Contract Drift:** None. Frontend data types match backend Pydantic V2 schemas 1:1.
