# PHASE 5 — STAGE 7 FRONTEND DESIGN AUDIT
## UI/UX SOURCE-OF-TRUTH, PAGE BLUEPRINTS, AND CLINICAL INTERACTION SPECIFICATION

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Stage:** Phase 5 — Stage 7: React/Vite Frontend  
**Audit Purpose:** Evaluate Phase 4 UI/UX Specifications against Stage 5/6 Backend Capabilities and define the authoritative UI architecture.  
**Audit Status:** AUDIT COMPLETE — APPROVED FOR IMPLEMENTATION  

---

### 1. Phase 4 Source-of-Truth Blueprint Alignment

The authoritative frontend blueprint originates from `PHASE_4_UI_UX_SPECIFICATION.md`, `PHASE_4_SYSTEM_DESIGN_SPECIFICATION.md`, and `PHASE_4_REPORT_SPECIFICATION.md`.

#### Visual Theme & Aesthetic System:
- **Palette:** Clinical Slate & Obsidian (`#0F172A`, `#1E293B`, `#334155`), High-contrast text (`#F8FAFC`, `#94A3B8`), Clinical Cyan accent (`#06B6D4`, `#0891B2`), Emerald diagnostic normal/success state (`#10B981`), Amber caution/degraded state (`#F59E0B`), Rose critical/pathology state (`#F43F5E`).
- **Typography:** Inter / Outfit from Google Fonts with tabular lining figures (`font-variant-numeric: tabular-nums`) for high-precision telemetry, confidence percentages, and entropy values.
- **Visual Distinction:** Glassmorphic surfaces with subtle borders (`border border-slate-700/50`), clean card hierarchy, and fluid micro-transitions (150ms–200ms ease-out).
- **Persistent Safety Disclaimer:** Every screen and clinical report view renders a persistent non-diagnostic disclaimer:
  > *"AI-Assisted Decision Support System — For Clinical Triage & Research Evaluation Only. Not a Standalone Diagnostic Device."*

---

### 2. Required Page Hierarchy & Route Catalog

The application is structured as a client-side Single Page Application (SPA) with 6 core views:

```
Route Path            Authorized Roles     Purpose & Key Workflows
---------------------------------------------------------------------------------------------------------
/login                Public / All         Clinician authentication, JWT token acquisition, session recovery.
/dashboard            DOCTOR, ADMIN        Overview KPI metrics, recent triage cases, system readiness.
/studio               DOCTOR, ADMIN        Unified diagnostic studio: scan upload, inference, telemetry, Quad-CAM, PDF report generation.
/cases                DOCTOR, ADMIN        Searchable, filterable historical case registry & audit index.
/cases/:caseId        DOCTOR, ADMIN        Deep inspection of individual case: history, linked predictions, Quad-CAM, and report versions.
/admin                ADMIN                System audit logs, model registry metadata, computational complexity statistics.
```

---

### 3. Comprehensive Screen Design Specifications

#### 3.1 Login Page (`/login`)
- **Purpose:** Secure entry point for clinicians and system administrators.
- **Form Fields:** Username / Email input, Password input, Role indicator badge.
- **Behaviors:**
  - Validates credentials against `POST /api/v1/auth/login`.
  - On success, stores JWT token securely in application memory (with optional session storage fallback), hydrates current user profile via `GET /api/v1/auth/me`, and redirects to `/dashboard` or intended route.
  - On failure (401), displays accessible error banner ("Invalid username or password").

#### 3.2 Clinical Dashboard (`/dashboard`)
- **Purpose:** Macroscopic status view of diagnostic workflow and recent cases.
- **Components:**
  - **Quick Action Header:** "New Scan Ingestion" button triggering direct navigation to `/studio`.
  - **KPI Metrics Cards:** Total Cases Analyzed, Pneumonia Detections, Mean Adaptive Routing Entropy, Server Readiness Status.
  - **Recent Cases Table:** 5 most recent triage cases with quick links to case details and report downloads.
  - **Model Benchmark Banner:** Displays active flagship model (`MedViTV2-Adaptive-PneumoniaMNIST`) with parameter count (7.17M) and checkpoint verification status.

#### 3.3 Diagnostic Studio (`/studio`)
- **Purpose:** Primary interactive workstation for image upload, inference, routing analysis, explainability, clinician review, and report generation.
- **Layout Architecture (4-Tier Interactive Workflow):**
  1. **Tier 1 — Ingestion & AI Diagnostic Result:**
     - *Left Pane:* Drag-and-drop file upload zone supporting DICOM (.dcm), NIfTI (.nii, .nii.gz), PNG, JPEG, TIFF (up to 50MB). Patient ID input, benchmark selector dropdown.
     - *Right Pane:* Primary Finding Card displaying Predicted Class (`Normal` / `Pneumonia`), Confidence Score (`XX.XX%`), Class Probability Distribution Bar, and Model Version.
  2. **Tier 2 — Input-Adaptive Local–Global Feature Routing Telemetry:**
     - Interactive stage-by-stage routing gauges (Stage 1 Stem, Stage 2 Morphology, Stage 3 Deep Features, Stage 4 Semantic Fusion).
     - Visualizes $\alpha$ (Local DiNA weight) vs $\beta$ (Global KAN weight) with exact numerical percentages.
     - Displays Routing Entropy ($H(\alpha, \beta)$ in nats) and dominant branch indicators.
  3. **Tier 3 — Multi-Branch Quad-CAM Explainability Viewer:**
     - 4-Pane synchronized high-resolution image viewer:
       - Pane 1: Original Input Scan
       - Pane 2: Local Branch CAM (DiNA - High-frequency fine edges & rib margins)
       - Pane 3: Global Branch CAM (KAN/E-MHSA - Low-frequency contextual outlines)
       - Pane 4: Adaptive Fused CAM (Final multi-scale weighted activation map)
     - Colormap selector (`turbo`, `jet`, `magma`, `viridis`) and opacity slider (0% to 100%).
  4. **Tier 4 — Clinician Action & Report Generation Block:**
     - Clinician Review Notes input and agreement toggle.
     - "Submit Clinician Feedback" button (`POST /api/v1/predictions/{id}/feedback`).
     - "Generate 2-Page Clinical PDF" button (`POST /api/v1/reports/generate`).
     - "Download PDF Report" action with instant in-browser preview.

#### 3.4 Case Registry & Audit Index (`/cases`)
- **Purpose:** Searchable and filterable case history table.
- **Filters:** Search by Patient Synthetic ID, Status (`ACTIVE`, `REVIEWED`, `ARCHIVED`), Date Range, Modality.
- **Columns:** Case ID (UUID), Patient ID, Modality, Body Part, AI Finding, Confidence, Status Badge, Created At, Actions (Inspect Case, Download Latest Report).

#### 3.5 Case Detail View (`/cases/:caseId`)
- **Purpose:** Complete longitudinal record for a specific clinical case.
- **Contents:**
  - Case metadata card (Patient ID, Age, Sex, Modality, Body Part, Clinical Notes, Status).
  - Associated Uploads and original image preview.
  - Linked Predictions, Routing Telemetry, and Quad-CAM visuals.
  - Clinician Feedback history.
  - Clinical Report Version History Drawer (v1.0, v1.1, etc.) with binary PDF download links.

#### 3.6 Administrative Console (`/admin`)
- **Authorized Role:** `ADMIN` only (Route guarded; 403 Forbidden for `DOCTOR`).
- **Features:**
  - **System Audit Log Viewer:** Paginated table querying `GET /api/v1/audit/logs` with filters by action type (`CASE_CREATED`, `PREDICTION_EXECUTED`, `REPORT_GENERATED`, etc.) and resource.
  - **Model Registry Catalog:** Metadata for all 6 verified benchmark models, parameter counts, and cryptographic SHA-256 verification status.
  - **Storage & Infrastructure Health:** Directory existence and disk storage checks.

---

### 4. UI Component Architecture & Reusability Map

```
frontend/src/
├── components/
│   ├── layout/
│   │   ├── AppShell.jsx             # Top bar, sidebar, and persistent safety disclaimer wrapper
│   │   ├── Navbar.jsx               # Clinician profile, role badge, quick benchmark indicator, logout
│   │   ├── Sidebar.jsx              # Navigation links (Dashboard, Studio, Cases, Admin)
│   │   └── Footer.jsx               # Safety disclaimer & system version
│   ├── studio/
│   │   ├── IngestionDropzone.jsx    # File drag-and-drop, validation, format badge, preview
│   │   ├── FindingsCard.jsx         # Predicted class, confidence progress bar, probability breakdown
│   │   ├── TelemetryGauge.jsx       # 4-stage Local alpha vs Global beta routing bars + entropy
│   │   ├── QualityCard.jsx          # Degradation metrics: L2 norm, Laplacian variance, HFER
│   │   ├── QuadCamViewer.jsx        # Synchronized 4-pane CAM viewer (Input, Local, Global, Fused)
│   │   └── ActionPanel.jsx          # Doctor review notes, feedback trigger, PDF report generator
│   ├── cases/
│   │   ├── CaseTable.jsx            # Filterable, sortable, paginated case study table
│   │   ├── CaseStatusBadge.jsx      # Color-coded badges (ACTIVE, REVIEWED, ARCHIVED)
│   │   └── ReportVersionList.jsx    # Chronological list of generated PDF report versions
│   ├── admin/
│   │   ├── AuditTable.jsx           # Paginated system audit log table
│   │   └── ModelRegistryCard.jsx    # Model architecture, parameter count, SHA-256 status
│   └── common/
│       ├── Button.jsx               # Primary, secondary, danger, outline button variants
│       ├── Badge.jsx                # Semantic role and status tags
│       ├── Modal.jsx                # Accessible dialog modal
│       ├── LoadingSpinner.jsx       # Pulse/spin loading animation
│       ├── EmptyState.jsx           # Clean fallback placeholder when no data exists
│       └── ErrorAlert.jsx           # Accessible error callout with request ID and retry button
```

---

### 5. Medical Safety & Clinical Framing Rules in UI

1. **Class Representation:** Display findings strictly as `Normal` or `Pneumonia` with explicit probability percentages (e.g. `Normal: 5.8% | Pneumonia: 94.2%`).
2. **Prohibited Terms:** Never use "Definitive Diagnosis", "Confirmed Diagnosis", "Diagnostic Certainty", or "Cure". All labels must state "Model Prediction", "AI Assessment", or "Triage Finding".
3. **Routing Visualization:** Visualizes alpha and beta as complementary proportions ($50.2\% \text{ Local} + 49.8\% \text{ Global} = 100\%$). Frontend never recalculates or synthesizes new routing weights.
4. **Grad-CAM Visualization:** Quad-CAM display consumes pre-rendered base64 or streamed PNG artifacts generated by the backend GradCAMService. The browser does not perform gradient calculations or convolution operations.
5. **PDF Reports:** Displayed via native browser PDF embed (`<iframe src="...">` or `<object data="...">`) pointing directly to `/api/v1/reports/{id}/artifact`. No client-side PDF construction.

---

### 6. Design Audit Verdict

- **Phase 4 Alignment:** 100% compliant with approved specifications.
- **Backend Capability:** Every UI element maps directly to an active, verified FastAPI endpoint.
- **Feasibility:** Clean SPA architecture using standard React 18 and Vite 5.
