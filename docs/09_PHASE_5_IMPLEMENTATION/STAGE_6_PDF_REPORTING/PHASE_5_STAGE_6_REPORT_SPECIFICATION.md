# PHASE 5 — STAGE 6: TWO-PAGE CLINICAL REPORT SPECIFICATION
**PROJECT:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**STAGE:** Phase 5 — Stage 6 (Automated PDF Report Generation Pipeline)  
**STATUS:** APPROVED DESIGN SPECIFICATION  
**DATE:** 2026-09-13  

---

## 1. Document Architecture & Geometry

The report is engineered as a deterministic, publication-grade **Two-Page Technical & Clinical Decision-Support Document** constructed using ReportLab Platypus (`BaseDocTemplate` / `SimpleDocTemplate`).

### 1.1 Page Geometry & Sizing
- **Page Format:** Standard North American `Letter` ($8.5 \times 11.0\text{ inches} = 612 \times 792\text{ points}$).
- **Margins:** $36.0\text{ pt}$ ($0.5\text{ inch}$) on all sides (Left, Right, Top, Bottom).
- **Printable Area:** Width $= 540.0\text{ pt}$, Height $= 720.0\text{ pt}$.
- **Target Page Count:** Exactly **2 Pages** (Enforced via Platypus layout budgeting and post-render validation).

### 1.2 Color Palette & Typography
- **Primary Navy:** `#0f172a` (Headers, main document titles)
- **Brand Cyan / Secondary:** `#0284c7` (Subheadings, section banners, table highlights)
- **Background Light:** `#f8fafc` (Table cell backgrounds, callout panels)
- **Border Slate:** `#cbd5e1` (Table borders, divider lines)
- **Text Body Dark:** `#334155` (Regular content, data cells)
- **Status Normal / Green:** `#10b981` (Normal prediction badge)
- **Status Pneumonia / Red-Orange:** `#ef4444` (Pneumonia prediction badge)
- **Standard Typeface:** Helvetica, Helvetica-Bold, Helvetica-Oblique (System-independent, cross-platform PDF standard).

---

## 2. Page 1 Layout Specification: Case Summary & Model Prediction

Page 1 provides a comprehensive synthesis of the patient case, preprocessed input image, ML prediction probabilities, model technical metadata, and image quality metrics.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ SECTION 1: HEADER & BANNER                                                 │
│ MedViTV2 Clinical Decision-Support Report      [Version: 1.0] [Status: DRAFT]│
│ Generation Date: 2026-09-13 16:50 UTC          Report ID: <UUIDv4>          │
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 2: CASE & ACQUISITION METADATA TABLE                                │
│ Case ID: <UUID>     │ Ingestion Format: DICOM/PNG │ Modality: Thoracic X-Ray│
│ Benchmark: Pneumonia│ Resolution: 224x224x3 uint8 │ Normalization: ImageNet │
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 3: IMAGE & PREDICTION SIDE-BY-SIDE                                  │
│ ┌───────────────────────────┐  ┌──────────────────────────────────────────┐ │
│ │                           │  │ Predicted Class: PNEUMONIA (or NORMAL)   │ │
│ │   Processed Medical       │  │ Model Probability: 90.90%               │ │
│ │   Image Scan              │  │ Normal: 9.10% | Pneumonia: 90.90%        │ │
│ │   (Bounded 180x180 pt)    │  │                                          │ │
│ │                           │  │ Task Type: Binary Classification         │ │
│ └───────────────────────────┘  └──────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 4: MODEL TECHNICAL INFORMATION BLOCK                                │
│ Architecture: MedViTV2Adaptive (Model D)     │ Parameters: 7,173,864        │
│ Checkpoint SHA: 3666b419... (Verified)       │ Inference Mode: torch.eval() │
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 5: IMAGE QUALITY METRICS                                            │
│ Laplacian Variance: 2.31 (Sharpness)         │ FFT HFER: 0.9036 (High-Freq) │
│ Quality Classification: OPTIMAL / BLUR-FREE  │ Dynamic Range: [0.0, 1.0]    │
├─────────────────────────────────────────────────────────────────────────────┤
│ FOOTER: Page 1 of 2 | Confidential Medical Technical Report | UUID: <ID>    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Page 2 Layout Specification: Routing & Explainability

Page 2 details the internal mechanics of the Input-Adaptive Local-Global Routing mechanism and displays the Stage 4 Multi-Branch Quad-CAM visualization artifact.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ SECTION 1: PAGE 2 HEADER                                                    │
│ Adaptive Feature Routing & Multi-Branch Explainability                      │
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 2: INPUT-ADAPTIVE ROUTING TELEMETRY TABLE                           │
│ Stage 1 (Stem -> Stage 1): α_local = 50.12% | β_global = 49.88% [α+β=1.00]  │
│ Stage 2 (Stage 1 -> Stage 2): α_local = 50.06% | β_global = 49.94% [α+β=1.00]│
│ Stage 3 (Stage 2 -> Stage 3): α_local = 50.38% | β_global = 49.62% [α+β=1.00]│
│ Stage 4 (Stage 3 -> Stage 4): α_local = 50.24% | β_global = 49.76% [α+β=1.00]│
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 3: BRANCH ATTRIBUTION & QUAD-CAM COLLAGE ARTIFACT                   │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │                                                                         │ │
│ │   Stage 4 Quad-CAM Collage Artifact (Bounded 280x280 pt)                │ │
│ │   [Input Image]              [Local DiNA CAM]                           │ │
│ │   [Global KAN CAM]           [Adaptive Fused CAM]                       │ │
│ │                                                                         │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 4: EXPLANATION METHODOLOGY & INTERPRETATION                         │
│ - Local Branch (DiNA): Captures fine spatial details & localized lesions.   │
│ - Global Branch (KAN): Models long-range contextual semantic dependencies.  │
│ - Adaptive Fused CAM: Synthesized attribution guided by routing gates.      │
├─────────────────────────────────────────────────────────────────────────────┤
│ SECTION 5: MANDATORY RESEARCH DISCLAIMER CALLOUT BOX                        │
│ Research-System Disclaimer:                                                 │
│ The displayed result is a model-generated prediction and explainability     │
│ visualization from the configured machine-learning system. It is not a      │
│ clinically validated diagnosis and must not be used as a substitute for     │
│ professional medical judgment.                                              │
├─────────────────────────────────────────────────────────────────────────────┤
│ FOOTER: Page 2 of 2 | Confidential Medical Technical Report | UUID: <ID>    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Scientific Language & Metadata Isolation Rules

1. **Approved Phrasing:**
   - `"Model Prediction: Pneumonia"`
   - `"Model Probability: 90.90%"`
   - `"Input-Adaptive Routing Allocation: α = 50.12%, β = 49.88%"`
   - `"Multi-Branch Class Activation Map (Attribution Visualization)"`
2. **Prohibited Medical Overclaims:**
   - No `"Confirmed Clinical Diagnosis"`
   - No `"Definitive Etiology"`
   - No `"Diagnostic Certainty: 100%"`
   - No `"Diagnostic Heatmap proving disease presence"`
3. **PHI & Privacy Sanitization:**
   - Real patient names, SSNs, phone numbers, or unapproved DICOM tags are completely omitted.
   - All paths rendered in the PDF refer to abstract artifact identifiers (e.g. `artifact-uuid-001.png`), never physical local system paths (e.g., `C:\Users\...`).

---

## 5. Specification Status

- **Status:** APPROVED.
- **Next Step:** Implement `backend/reporting/schemas.py`, `backend/reporting/pdf_renderer.py`, `backend/reporting/pdf_validator.py`, and `backend/reporting/report_service.py`.
