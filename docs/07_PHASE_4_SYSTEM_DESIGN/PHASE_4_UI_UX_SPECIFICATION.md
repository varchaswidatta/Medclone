# Phase 4 UI/UX Design Specification
## Frontend Single-Page Application (React + Vite) Design Blueprint

---

## 1. Design System & Aesthetic Principles

- **Visual Theme:** Clean, high-contrast, professional clinical dark/light hybrid design with slate backgrounds (`#0F172A`), clinical cyan accents (`#06B6D4`), and emerald diagnostic success states (`#10B981`).
- **Typography:** Inter / Outfit from Google Fonts with clean sans-serif numerical tabular formatting for telemetry.
- **Information Hierarchy:**
  1. **Primary Diagnosis & Confidence:** Instant macroscopic visual recognition.
  2. **Adaptive Routing Telemetry & Quality:** Transparent presentation of algorithmic gating.
  3. **Multi-Branch Explainability:** High-resolution interactive visual heatmaps.
  4. **Clinician Action Block:** Doctor review, feedback submission, and report sign-off.
- **Medical Safety Disclaimer:** Prominent persistent disclaimer:
  > *"AI-Assisted Decision Support System — For Clinical Triage & Research Evaluation Only."*

---

## 2. Core Application Pages & Route Structure

```
/
├── /dashboard           # Clinical Triage Overview & Performance Metrics
├── /studio              # Interactive Diagnostic Studio (Upload, Inference, Telemetry)
├── /cases               # Historical Case Registry & Searchable Audit Table
├── /cases/:caseId       # Detailed Historical Case Inspection
├── /reports/:caseId     # Clinical PDF Report Preview & Version History Drawer
└── /admin               # System Health, Model Checkpoints & Storage Audit
```

---

## 3. Detailed Screen Layout Specifications

### 3.1 Screen 1: Diagnostic Studio (`/studio`)
The central workspace where clinicians upload scans and inspect real-time AI decision-support outputs.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  [Logo] MedViTV2 Adaptive Clinical Studio      [Benchmark: Canine Radiography ▼] │
├─────────────────────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────┐ ┌─────────────────────────────────────┐ │
│ │       IMAGE INGESTION PANE      │ │         AI DIAGNOSTIC RESULT        │ │
│ │                                 │ │                                     │ │
│ │   [ Drag & Drop Medical Scan ]  │ │  Primary Finding: CANINE CARDIOMEGALY│ │
│ │   Formats: DICOM, NIfTI, PNG    │ │  Confidence: 84.25% [============ ] │ │
│ │                                 │ │  Severity: SEVERE | Triage: URGENT   │ │
│ │   Patient ID: [ CANINE-RAD-204 ]│ │                                     │ │
│ │   [ RUN ADAPTIVE INFERENCE ]    │ │  [ Model: MedViTV2-Adaptive-v2.1 ]   │ │
│ └─────────────────────────────────┘ └─────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │                 ADAPTIVE LOCAL–GLOBAL FEATURE ROUTING                   │ │
│ │  Stage 1 (Stem / High-Res):     [===== Local: 50.2% | Global: 49.8% =====]│ │
│ │  Stage 2 (Morphology):          [===== Local: 50.1% | Global: 49.9% =====]│ │
│ │  Stage 3 (Deep Features):       [===== Local: 50.5% | Global: 49.5% =====]│ │
│ │  Stage 4 (Semantic Fusion):     [===== Local: 50.3% | Global: 49.7% =====]│ │
│ │  Routing Entropy: 0.6931 nats   | Status: Balanced Multi-Scale Gating    │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │                 MULTI-BRANCH GRAD-CAM EXPLAINABILITY                    │ │
│ │  ┌───────────────┬───────────────┬───────────────┬───────────────────┐  │ │
│ │  │ ORIGINAL SCAN │ LOCAL (DiNA)  │ GLOBAL (KAN)  │ ADAPTIVE (FUSED)  │  │ │
│ │  │ [ Radiograph ]│ [ Rib Margins]│ [ Cavity Outl]│ [ Cardiac Salience]  │ │
│ │  └───────────────┴───────────────┴───────────────┴───────────────────┘  │ │
│ │  Heatmap Opacity: [========= 60% =========]                             │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────┐ ┌─────────────────────────────────────┐ │
│ │        DOCTOR REVIEW NOTES      │ │            ACTION BLOCK             │ │
│ │  [ Enter clinical notes...    ] │ │  [ SUBMIT DOCTOR FEEDBACK ]         │ │
│ │  Corrected Diagnosis: [None  ▼] │ │  [ GENERATE CLINICAL PDF REPORT ]   │ │
│ └─────────────────────────────────┘ └─────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 3.2 Screen 2: Case Registry & History (`/cases`)
Filterable data table listing historical analyses with search by Patient ID, Modality, Diagnosis, and Approval Status.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  CASE REGISTRY & AUDIT HISTORY                       [ Filter: All Cases ▼] │
├───────────┬──────────────┬─────────────┬────────────┬───────────┬───────────┤
│ Case ID   │ Patient ID   │ Modality    │ Diagnosis  │ Conf.     │ Status    │
├───────────┼──────────────┼─────────────┼────────────┼───────────┼───────────┤
│ #104      │ CANINE-204   │ Thoracic RX │ Cardiomeg. │ 84.2%     │ Approved  │
│ #103      │ PEDS-982     │ Chest X-Ray │ Pneumonia  │ 92.1%     │ Reviewed  │
│ #102      │ DERM-419     │ Dermoscopy  │ Melanoma   │ 78.4%     │ AI Draft  │
│ #101      │ PATH-118     │ Histology   │ Colorectal │ 89.0%     │ Approved  │
└───────────┴──────────────┴─────────────┴────────────┴───────────┴───────────┘
```

---

## 4. Reusable Frontend Component Hierarchy

```
frontend/src/
├── components/
│   ├── layout/
│   │   ├── Navbar.jsx               # Navigation bar with benchmark selector
│   │   ├── Sidebar.jsx              # Collapsible navigation drawer
│   │   └── Footer.jsx               # Disclaimer and system version
│   ├── studio/
│   │   ├── IngestionDropzone.jsx    # Drag-and-drop file upload with preview
│   │   ├── FindingsCard.jsx         # Diagnostic prediction and confidence bar
│   │   ├── TelemetryGauge.jsx       # Interactive stage-level α/β routing gauges
│   │   ├── QualityCard.jsx          # Sharpness and FFT spectral energy metrics
│   │   └── GradCamViewer.jsx        # 4-pane synchronized explainability viewer
│   ├── review/
│   │   ├── DoctorFeedbackModal.jsx  # Rating stars, agreement toggle, comments
│   │   └── DoctorSignoffStudio.jsx  # Clinical note editor and digital sign-off
│   ├── reports/
│   │   ├── ReportModal.jsx          # Embedded PDF preview viewer
│   │   └── VersionHistoryDrawer.jsx # Version timeline (v1.0 -> v1.1 -> v2.0)
│   └── common/
│       ├── Button.jsx               # Standardized primary/secondary buttons
│       ├── Badge.jsx                # Severity and status badges
│       └── LoadingSpinner.jsx       # Nonce loading animation
```

---

## 5. Frontend State Management Architecture

- **Local State (`useState`):** Active image file, zoom level, Grad-CAM opacity, form inputs.
- **Case State (`React Context / Reducer`):** Current active case object, prediction payload, telemetry vector, feedback entries.
- **Network State (`Axios / SWR`):** Loading spinners, inference progress bar, cached historical lists, error toast notifications.
