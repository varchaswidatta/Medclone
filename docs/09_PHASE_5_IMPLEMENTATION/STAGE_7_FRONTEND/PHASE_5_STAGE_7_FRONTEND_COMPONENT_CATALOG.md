# PHASE 5 — STAGE 7 FRONTEND COMPONENT CATALOG
## REUSABLE UI COMPONENT INVENTORY & PROPS CONTRACTS

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Stage:** Phase 5 — Stage 7: React/Vite Frontend  
**Date:** 2026-09-14  
**Status:** FULL COMPONENT CATALOG VERIFIED  

---

### 1. Reusable Component Inventory

```
frontend/src/components/
├── common/
│   ├── Button.jsx               # Standardized button (primary, secondary, emerald, danger, ghost)
│   ├── Badge.jsx                # Semantic role & status tags (cyan, emerald, rose, amber, neutral)
│   ├── Modal.jsx                # Accessible dialog modal with ESC key dismiss & backdrop blur
│   ├── LoadingSpinner.jsx       # Nonce-animated circular spinner with status label
│   ├── EmptyState.jsx           # Clean fallback illustration for empty lists
│   └── ErrorAlert.jsx           # Accessible error banner with correlation Request ID & retry action
├── auth/
│   └── AuthGuard.jsx            # Role-based route protection (DOCTOR vs ADMIN) with 403 fallback
├── layout/
│   ├── AppShell.jsx             # Top bar, sidebar, and persistent disclaimer layout wrapper
│   ├── Navbar.jsx               # Breadcrumbs, user profile, role badge, flagship model tag, sign-out
│   ├── Sidebar.jsx              # Navigation links (Dashboard, Studio, Cases, Profile, Admin)
│   └── Footer.jsx               # Persistent non-diagnostic medical safety disclaimer
├── studio/
│   ├── IngestionDropzone.jsx    # Drag & drop upload, format/size validation, instant image preview
│   ├── FindingsCard.jsx         # Predicted class, confidence %, calibrated probability bars
│   ├── TelemetryGauge.jsx       # 4-stage local alpha vs global beta routing bars, entropy nats
│   ├── RoutingFlowDiagram.jsx   # Interactive 5-step routing architecture diagram
│   ├── QualityCard.jsx          # Physical degradation metrics (Laplacian, FFT HFER, L2 norm)
│   ├── QuadCamViewer.jsx        # 2x2 synchronized CAM viewer with opacity, colormap, & modal zoom
│   ├── ScientificExplanation.jsx# Collapsible scientific interpretation & methodology guides
│   ├── DoctorFeedbackModal.jsx  # Rating stars (1-5), agreement toggle, clinical review notes
│   └── ReportModal.jsx          # Embedded 2-page PDF generator and binary stream viewer
├── cases/
│   ├── CaseTable.jsx            # Paginated case registry data table
│   └── CaseStatusBadge.jsx      # Case status badge (Active, Reviewed, Archived)
└── admin/
    ├── AuditTable.jsx           # Administrative system audit log table
    └── ModelCatalog.jsx         # Registered model benchmarks & computational complexity card
```

---

### 2. Key Component Interface Contracts

#### 2.1 `TelemetryGauge.jsx`
- **Props:** `telemetry: RoutingTelemetryResponse`
- **Behavior:** Renders Stage 1 to Stage 4 local $\alpha$ and global $\beta$ weights. Enforces $\alpha + \beta = 1.0$ visual invariant across all stages. Renders routing entropy in nats and dominant branch indicator.

#### 2.2 `QuadCamViewer.jsx`
- **Props:** `explanation: ExplanationResponse`, `rawImageBase64: string`, `onColormapChange: function`
- **Behavior:** Renders 4 synchronized panes (Input, Local DiNA, Global KAN, Adaptive Fused). Provides dynamic opacity control (10%–100%) and colormap selection (`turbo`, `jet`, `magma`, `viridis`). Includes enlarged inspection modal.

#### 2.3 `ReportModal.jsx`
- **Props:** `isOpen: boolean`, `onClose: function`, `predictionId: string`, `caseId: string`, `existingReports: array`, `onReportGenerated: function`
- **Behavior:** Dispatches report generation to `POST /api/v1/reports/generate` and renders the authoritative ReportLab binary PDF stream in an embedded iframe.
