# PHASE 5 — STAGE 7 FRONTEND IMPLEMENTATION PLAN
## REACT/VITE CLINICAL DIAGNOSTIC WORKSTATION ARCHITECTURE & ROLLOUT BLUEPRINT

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Stage:** Phase 5 — Stage 7: React/Vite Frontend  
**Audit Purpose:** Authoritative technical specification, component hierarchy, build process, and categorized feature roadmap.  
**Audit Status:** AUDIT COMPLETE — IMPLEMENTATION READY PENDING REVIEW  

---

### 1. Implementation Scope Boundaries & Guardrails

```
+---------------------------------------------------------------------------------------------------------+
|                                    STAGE 7 SCOPE CATEGORIZATION                                         |
+-------------------+-------------------------------------------------------------------------------------+
| CATEGORY          | FEATURES & REQUIREMENTS                                                             |
+-------------------+-------------------------------------------------------------------------------------+
| MUST IMPLEMENT    | 1. Modern React 18 + Vite 5 Single Page Application structure with clean modular CSS|
|                   | 2. Client-side routing (/login, /dashboard, /studio, /cases, /cases/:id, /admin)   |
|                   | 3. Centralized API client with JWT header injection and 401 interceptor             |
|                   | 4. Role-based access control (DOCTOR vs ADMIN) with route guards                   |
|                   | 5. Diagnostic Studio with drag-and-drop ingestion (DICOM, NIfTI, PNG, JPEG, TIFF)  |
|                   | 6. Real-time inference result display (Normal/Pneumonia, confidence score)          |
|                   | 7. 4-Stage Adaptive Routing telemetry gauges (alpha vs beta %, entropy nats)       |
|                   | 8. Degradation quality metrics card (L2 norm, Laplacian variance, HFER)            |
|                   | 9. Multi-Branch Quad-CAM 4-pane synchronized viewer with opacity & colormap controls|
|                   | 10. Clinician feedback submission modal (accuracy rating, agreement toggle, notes)  |
|                   | 11. 2-Page Clinical PDF report generation and binary streaming viewer               |
|                   | 12. Case registry and historical inspection table with search and status badges     |
|                   | 13. Admin console with system audit log browser and model registry catalog         |
|                   | 14. Persistent medical non-diagnostic safety disclaimer                             |
+-------------------+-------------------------------------------------------------------------------------+
| SHOULD IMPLEMENT  | 1. High-contrast clinical slate & obsidian design theme with cyan/emerald accents   |
|                   | 2. Tabular numerical typography for high-precision telemetry                        |
|                   | 3. Keyboard navigation accessibility (WCAG 2.1 AA compliance)                       |
|                   | 4. Nonce-animated skeleton loaders and responsive error alert callouts              |
+-------------------+-------------------------------------------------------------------------------------+
| OPTIONAL          | 1. Client-side image zoom/pan controls for high-resolution radiograph inspection    |
|                   | 2. Light/dark theme toggle                                                          |
+-------------------+-------------------------------------------------------------------------------------+
| FORBIDDEN         | 1. Modifying backend APIs, database models, or schemas                              |
|                   | 2. Modifying ML core algorithms (MedViTV2, KAN, DiNA, Adaptive Router)              |
|                   | 3. Modifying frozen model checkpoints or SHA-256 hashes                             |
|                   | 4. Implementing ML inference, normalization, or Grad-CAM in the browser             |
|                   | 5. Generating or synthesizing PDF reports in React                                  |
|                   | 6. Trusting frontend for security, role enforcement, or data validation             |
|                   | 7. Using dangerouslySetInnerHTML                                                    |
|                   | 8. Transmitting clinical metadata to ML inference endpoints                         |
+-------------------+-------------------------------------------------------------------------------------+
```

---

### 2. Frontend Directory Structure Blueprint

```
frontend/
├── index.html                       # HTML5 entry with Inter/Outfit font links
├── package.json                     # Vite, React 18, React Router DOM, Lucide React
├── vite.config.js                   # Vite config with API proxy (/api -> http://localhost:8000)
└── src/
    ├── main.jsx                     # Application bootstrap & DOM mount
    ├── App.jsx                      # Router provider & global error boundary
    ├── context/
    │   ├── AuthContext.jsx          # User session, JWT token, login, logout, role helpers
    │   └── CaseContext.jsx          # Active study state, active prediction, telemetry cache
    ├── services/
    │   ├── api.js                   # Centralized Axios/fetch client with interceptors
    │   ├── authService.js           # Auth & clinician profile API calls
    │   ├── caseService.js           # Case CRUD & study listing API calls
    │   ├── studioService.js         # Upload, inference, telemetry, and Grad-CAM calls
    │   ├── reportService.js         # Report generation & binary PDF download calls
    │   └── adminService.js          # Audit logs & model registry discovery calls
    ├── pages/
    │   ├── LoginPage.jsx            # Clinician authentication form
    │   ├── DashboardPage.jsx        # Triage KPI overview & recent cases
    │   ├── DiagnosticStudioPage.jsx # Interactive 4-tier clinical diagnostic studio
    │   ├── CasesPage.jsx            # Searchable historical case registry
    │   ├── CaseDetailPage.jsx       # Individual case deep inspection & report history
    │   ├── AdminPage.jsx            # System audit logs & model registry catalog
    │   └── NotFoundPage.jsx         # 404 handler
    ├── components/
    │   ├── layout/
    │   │   ├── AppShell.jsx         # Top navbar, collapsible sidebar, persistent disclaimer
    │   │   ├── Navbar.jsx           # User profile badge, active benchmark, logout
    │   │   ├── Sidebar.jsx          # Navigation links with active route indicators
    │   │   └── Footer.jsx           # Version and medical safety disclaimer
    │   ├── auth/
    │   │   └── AuthGuard.jsx        # Route protection & role enforcement
    │   ├── studio/
    │   │   ├── IngestionDropzone.jsx# Drag & drop upload with image preview
    │   │   ├── FindingsCard.jsx     # AI prediction & class confidence bar
    │   │   ├── TelemetryGauge.jsx   # 4-Stage alpha/beta routing bars & entropy
    │   │   ├── QualityCard.jsx      # Image quality norms (L2, Laplacian, HFER)
    │   │   ├── QuadCamViewer.jsx    # Synchronized 4-pane CAM explainability viewer
    │   │   ├── ActionPanel.jsx      # Feedback submission & PDF report generation actions
    │   │   └── ReportModal.jsx      # Embedded 2-page PDF preview modal
    │   ├── cases/
    │   │   ├── CaseTable.jsx        # Paginated case list with filter controls
    │   │   └── CaseStatusBadge.jsx  # Status badge (ACTIVE, REVIEWED, ARCHIVED)
    │   ├── admin/
    │   │   ├── AuditTable.jsx       # System audit trail log browser
    │   │   └── ModelCatalog.jsx     # Registered benchmarks & checkpoint verification
    │   └── common/
    │       ├── Button.jsx           # Standardized button variants
    │       ├── Badge.jsx            # Semantic badges
    │       ├── Modal.jsx            # Accessible dialog modal
    │       ├── LoadingSpinner.jsx   # Loading state animation
    │       ├── EmptyState.jsx       # Empty list / no data illustration
    │       └── ErrorAlert.jsx       # Error banner with retry trigger
    └── styles/
        └── index.css                # Clinical Slate design system, CSS variables, utility classes
```

---

### 3. Step-by-Step Implementation Execution Steps

#### Phase A: Core Infrastructure & Design System
1. **Configure Package Dependencies:** Ensure `react-router-dom` and `lucide-react` are active in `package.json`.
2. **Setup Design Tokens (`index.css`):** Implement clinical slate color palette, typography tokens (Inter/Outfit), card styles, and animations.
3. **Build API Gateway Client (`services/api.js`):** Implement request/response interceptors, automatic JWT header attachment, and global 401 error handler.

#### Phase B: Authentication & State Management
4. **Auth Context & Route Guarding (`context/AuthContext.jsx`, `components/auth/AuthGuard.jsx`):** Manage user session in memory with `sessionStorage` fallback. Enforce role restrictions for `/admin`.
5. **Login Page (`pages/LoginPage.jsx`):** Build high-contrast login screen with validation and error feedback.

#### Phase C: Application Layout & Dashboard
6. **App Shell (`components/layout/AppShell.jsx`):** Build responsive layout with Topbar, Sidebar, Breadcrumbs, and Persistent Non-Diagnostic Disclaimer.
7. **Dashboard Page (`pages/DashboardPage.jsx`):** Build KPI summary cards, quick scan ingestion action, and recent case study table.

#### Phase D: Diagnostic Studio & Multi-Branch Explainability
8. **Ingestion & Finding Components:** Implement `IngestionDropzone.jsx` and `FindingsCard.jsx`.
9. **Routing & Quality Telemetry:** Implement `TelemetryGauge.jsx` (visualizing 4 routing stages, $\alpha$ vs $\beta$, entropy) and `QualityCard.jsx`.
10. **Quad-CAM Explainability Viewer:** Implement `QuadCamViewer.jsx` (4-pane synchronized viewer with opacity and colormap selection).
11. **Clinician Action Block:** Implement `ActionPanel.jsx`, `DoctorFeedbackModal.jsx`, and `ReportModal.jsx` for seamless 2-page PDF report generation and viewing.

#### Phase E: Case Registry & Admin Console
12. **Case Registry (`pages/CasesPage.jsx`, `pages/CaseDetailPage.jsx`):** Build paginated, filterable case index with status management and longitudinal report history.
13. **Admin Console (`pages/AdminPage.jsx`):** Build audit trail viewer and model catalog inspection.

#### Phase F: Verification & Automated Testing
14. **Frontend Unit & Component Tests:** Execute Vitest test suite for all major components and route guards.
15. **Backend Regression Verification:** Confirm 108/108 backend tests remain passing without regression.

---

### 4. Implementation Plan Verdict

- **Architecture:** Complete, modular, and adhering to strict clinical software design standards.
- **Feasibility:** Fully backed by existing Stage 5 & Stage 6 endpoints.
- **Ready for Implementation:** Authorized upon prompt review.
