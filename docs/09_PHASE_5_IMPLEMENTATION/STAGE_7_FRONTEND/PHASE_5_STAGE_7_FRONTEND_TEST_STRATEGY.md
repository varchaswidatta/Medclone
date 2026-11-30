# PHASE 5 — STAGE 7 FRONTEND TEST STRATEGY
## COMPONENT VERIFICATION, API MOCKING, RBAC ROUTE GUARDS, AND E2E TEST BLUEPRINT

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Stage:** Phase 5 — Stage 7: React/Vite Frontend  
**Audit Purpose:** Comprehensive test strategy and verification framework for client-side components, state management, and API integration.  
**Audit Status:** AUDIT COMPLETE — TEST BLUEPRINT VERIFIED  

---

### 1. Test Architecture & Framework Selection

The frontend test suite follows a multi-tier testing strategy designed for rapid local verification without compromising robustness:

```
+-------------------------------------------------------------------------+
|                       TIER 3: END-TO-END WORKFLOW                       |
|  Full Golden Workflow: Login -> Studio -> Ingest -> Predict ->          |
|  Telemetry -> Quad-CAM -> Feedback -> PDF Report Download              |
+-------------------------------------------------------------------------+
                                    │
                                    ▼
+-------------------------------------------------------------------------+
|                  TIER 2: INTEGRATION & ROUTE GUARDS                     |
|  - RBAC Route Guarding (DOCTOR vs ADMIN permissions)                    |
|  - Auth State Lifecycle (Login, 401 Session Purge, Logout)              |
|  - Unified Ingestion & Error Boundary Fallbacks                         |
+-------------------------------------------------------------------------+
                                    │
                                    ▼
+-------------------------------------------------------------------------+
|                    TIER 1: UNIT & COMPONENT TESTS                       |
|  - Isolated UI Component Rendering (Vitest + React Testing Library)     |
|  - Telemetry & Routing Gauges (alpha, beta, entropy formatting)         |
|  - Quad-CAM 4-Pane Viewer synchronization & opacity control             |
|  - Accessibility (ARIA labels, keyboard navigation, focus trap)         |
+-------------------------------------------------------------------------+
```

---

### 2. Comprehensive Test Suite Catalog

#### 2.1 Unit & Component Tests (`frontend/src/__tests__/components/`)

1. **`Navbar.test.jsx`:**
   - Verifies rendering of current clinician profile, role badge, and model benchmark indicator.
   - Verifies logout button triggers auth state purge.
2. **`IngestionDropzone.test.jsx`:**
   - Verifies drag-and-drop file acceptance for PNG, JPEG, TIFF, DICOM, and NIfTI.
   - Verifies file size limit enforcement (rejects files $>50\text{MB}$ with clear error message).
   - Verifies instant image preview generation for raster formats.
3. **`FindingsCard.test.jsx`:**
   - Verifies display of predicted class (`Normal` vs `Pneumonia`) and confidence score formatting.
   - Verifies probability distribution progress bars render with accurate proportional widths.
4. **`TelemetryGauge.test.jsx`:**
   - Verifies rendering of all 4 routing stages (Stage 1 to Stage 4).
   - Verifies Local $\alpha$ and Global $\beta$ percentage bars sum to 100%.
   - Verifies routing entropy ($H(\alpha, \beta)$) display and dominant branch indicator.
5. **`QualityCard.test.jsx`:**
   - Verifies display of $||d||_2$ norm difference, Laplacian variance, and HFER spectral energy ratio.
   - Verifies color-coded degradation status badge (`PRISTINE`, `ACCEPTABLE`, `DEGRADED`).
6. **`QuadCamViewer.test.jsx`:**
   - Verifies synchronized rendering of all 4 panes: Original Scan, Local DiNA CAM, Global KAN CAM, Adaptive Fused CAM.
   - Verifies opacity slider dynamically adjusts overlay transparency.
   - Verifies colormap dropdown updates active color palette.
7. **`DoctorFeedbackModal.test.jsx`:**
   - Verifies clinician rating stars (1 to 5), agreement toggle, and comments input.
   - Verifies form submission dispatches payload to `/api/v1/predictions/{id}/feedback`.
8. **`ReportModal.test.jsx`:**
   - Verifies ReportLab 2-page PDF embed container renders with download action button.

#### 2.2 Route Guarding & RBAC Tests (`frontend/src/__tests__/auth/`)

1. **`AuthGuard.test.jsx`:**
   - Verifies unauthenticated users attempting `/dashboard`, `/studio`, `/cases`, or `/admin` are redirected to `/login`.
   - Verifies authenticated `DOCTOR` users can access `/dashboard`, `/studio`, `/cases`, but receive 403 Access Denied on `/admin`.
   - Verifies authenticated `ADMIN` users have unrestricted access to all routes including `/admin`.
2. **`SessionLifecycle.test.jsx`:**
   - Verifies token expiration triggers automatic logout and redirect to `/login`.
   - Verifies active token is automatically injected into `Authorization: Bearer <token>` headers.

#### 2.3 End-to-End Golden Workflow Test (`frontend/src/__tests__/e2e/`)

1. **`GoldenWorkflow.test.jsx`:**
   - **Step 1:** Clinician logs in with valid credentials (`dr_smith` / `DoctorPass123!`).
   - **Step 2:** Lands on Dashboard, navigates to Diagnostic Studio.
   - **Step 3:** Selects medical image (`test_cxr.png`) and clicks "Run Adaptive Analysis".
   - **Step 4:** Verifies AI Prediction (`Pneumonia`, `94.2%`), Quality Metrics, and 4-Stage Routing Telemetry render.
   - **Step 5:** Verifies Quad-CAM 4-pane explainability loads.
   - **Step 6:** Clinician submits feedback ("Agreement confirmed").
   - **Step 7:** Clinician clicks "Generate 2-Page Clinical PDF", receives success confirmation, and views PDF artifact.

---

### 3. Accessibility & Usability Testing Standards

1. **Keyboard Navigation:** All interactive elements (buttons, inputs, dropdowns, modal dismiss triggers) must be accessible via Tab, Shift+Tab, Enter, and Spacebar.
2. **Screen Reader Compatibility:** All status badges, gauges, and error alerts must include descriptive `aria-label`, `role="status"`, or `role="alert"` attributes.
3. **Contrast Compliance:** All text-to-background contrast ratios must meet or exceed WCAG 2.1 AA standards (minimum 4.5:1 for normal text, 3:0:1 for large headings).

---

### 4. Non-Interference with Backend Test Baseline

- **Zero Backend Modification:** The frontend test suite operates completely independently inside `frontend/`.
- **Backend Test Baseline:** The verified 108/108 pytest suite (`tests/`) remains untouched and frozen.
- **Local Test Execution:**
  - Frontend unit tests: `npm test` (running Vitest)
  - Backend regression tests: `pytest tests/` (running 108 pytest assertions)

---

### 5. Test Strategy Verdict

- **Coverage:** Complete unit, integration, RBAC, and E2E coverage mapped.
- **Readiness:** Fully specified for immediate execution upon Stage 7 implementation authorization.
