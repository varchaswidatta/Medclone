# Phase 4 — Clinical PDF Report Specification
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Document Type:** PDF Generation Engine & Clinical Document Technical Specification  
**Status:** Frozen Design (Phase 4 System Design Blueprint)

---

## 1. Executive Summary & Objective

The MedViTV2 Clinical Decision Support System generates standardized, multi-page, auditable PDF reports that consolidate AI diagnostic predictions, feature routing dynamics, image quality assessments, multi-branch Grad-CAM visual explainability, and clinician attestation into a single portable document.

This specification details:
1. **Document Structure & Layout Architecture** using the ReportLab Flowable engine.
2. **Clinical & Research Content Sections** (12 discrete reporting modules).
3. **Report Lifecycle & Versioning Semantics** ($v1.0\ \text{AI Draft} \to v1.1\ \text{Clinician Annotated} \to v2.0\ \text{Approved/Locked}$).
4. **Visual Branding, Typography, & Color System**.
5. **Medical Governance, Safety Disclaimers, & Legal Notices**.

---

## 2. Technical Stack & Rendering Engine

* **Engine:** Python `reportlab` (v4.x) using `Platypus` (Page Layout and Typography Using Scripts).
* **Page Format:** Standard ISO A4 ($210\text{ mm} \times 297\text{ mm}$, $595.27 \times 841.89\text{ pt}$).
* **Margins:** Uniform $36\text{ pt}$ ($0.5\text{ inch} / 12.7\text{ mm}$) to maximize printable area for dense diagnostic figures.
* **Target Length:** Strictly constrained to a **2-Page Standard Diagnostic Summary** (Page 1: Findings & Telemetry; Page 2: Explainability, Governance & Attestation).
* **Storage Location:** `storage/reports/{case_id}/report_v{version}_{timestamp}.pdf`.

```mermaid
flowchart TD
    subgraph DataIngestion [Report Data Assembly]
        DB[(Database Records)] -->|Case + Analysis + Feedback| RBuilder[Report Payload Builder]
        Disk[(Local Storage)] -->|Input Image + Grad-CAM Maps| RBuilder
    end

    subgraph PlatypusEngine [ReportLab Flowable Pipeline]
        RBuilder --> Flowables[Story Builder: Flowables List]
        Flowables --> P1[Page 1: Header, Case Meta, Primary Finding, Telemetry]
        Flowables --> P2[Page 2: Quad-CAM Explainability, Doctor Notes, Disclaimers]
        P1 & P2 --> DocTemplate[SimpleDocTemplate / BaseDocTemplate]
        DocTemplate --> CanvasPainter[NumberedCanvas: Running Headers, Footers, Watermark]
    end

    subgraph OutputDelivery [Artifact Management]
        CanvasPainter --> PDFOut[Target PDF File]
        PDFOut --> HashCalc[SHA-256 Checksum Calculation]
        HashCalc --> DBLog[Save report_path & sha256 to clinical_reports]
    end
```

---

## 3. Two-Page Report Layout & Blueprint

### 3.1 Page 1: Clinical Case Meta, Diagnostic Finding & Routing Telemetry

```
+-------------------------------------------------------------------------------+
| [LOGO] MedViTV2 Clinical Decision Support             CONFIDENTIAL REPORT     |
| Case ID: MED-20260913-A8F2 | Generated: 2026-09-13 14:30 UTC | Version: v1.0   |
| Status: [AI DRAFT / PRELIMINARY]                                              |
+-------------------------------------------------------------------------------+
| 1. PATIENT & STUDY METADATA                                                   |
| Patient ID: PT-994201        Modality: Chest X-Ray (AP)    Target Task: Pneumonia |
| Age/Sex: 54 / M              Source Format: DICOM          Study Date: 2026-09-13 |
+-------------------------------------------------------------------------------+
| 2. PRIMARY DIAGNOSTIC PREDICTION                                              |
| +------------------------------------+--------------------------------------+ |
| | Predicted Class: PNEUMONIA         | Confidence: 94.8%                    | |
| | Risk Level: HIGH (Priority Review) | Secondary: Normal (5.2%)             | |
| +------------------------------------+--------------------------------------+ |
+-------------------------------------------------------------------------------+
| 3. MULTI-CLASS PROBABILITY DISTRIBUTION                                       |
| [Bar Chart: Class 0: Normal (5.2%), Class 1: Pneumonia (94.8%)]               |
+-------------------------------------------------------------------------------+
| 4. IMAGE QUALITY & DEGRADATION AUDIT                                          |
| Quality Vector Norm: ||d||_2 = 1.142  | Estimated Sharpness (Laplacian): 142.8|
| High-Frequency Energy Ratio: 0.384   | Artifact Risk Flag: LOW (Optimal)    |
+-------------------------------------------------------------------------------+
| 5. INPUT-ADAPTIVE FEATURE ROUTING TELEMETRY                                   |
| Local Contribution (alpha): 0.684 (68.4%) | Global Contribution (beta): 0.316 |
| Routing Behavior: Focal Local Predominance (DiNA Path Prioritized)            |
| [Stacked Horizontal Gauge: [======= Local 68.4% =======|==== Global 31.6% ===]]|
+-------------------------------------------------------------------------------+
| Page 1 of 2 | MedViTV2 Research System | NOT A FINAL DIAGNOSIS                |
+-------------------------------------------------------------------------------+
```

### 3.2 Page 2: Multi-Branch Explainability, Clinician Attestation & Governance

```
+-------------------------------------------------------------------------------+
| [LOGO] MedViTV2 Clinical Decision Support             Case ID: MED-20260913-A8F2|
+-------------------------------------------------------------------------------+
| 6. MULTI-BRANCH GRAD-CAM ATTENTION VISUALIZATION                              |
| +-------------------------------+-------------------------------------------+ |
| | (A) Input Image               | (B) Local Branch (DiNA + LFFN)            | |
| |     [224x224 Normalized X-Ray]|     [Focal Consolidations CAM Map]        | |
| +-------------------------------+-------------------------------------------+ |
| | (C) Global Branch (E-MHSA+KAN)| (D) Adaptive Fused Output                 | |
| |     [Bilateral Context CAM]   |     [Weighted alpha*Local + beta*Global]  | |
| +-------------------------------+-------------------------------------------+ |
| Heatmap Interpretation: Turbo colormap (Red = High Salience, Blue = Baseline)  |
+-------------------------------------------------------------------------------+
| 7. MODEL PROVENANCE & GOVERNANCE AUDIT                                        |
| Architecture: MedViTV2-Adaptive-Routing-Tiny | Checkpoint: best_checkpoint.pt |
| Benchmark Domain: PneumoniaMNIST (224x224x3)  | Checksum: a8f9c4...e102       |
+-------------------------------------------------------------------------------+
| 8. CLINICIAN REVIEW & ATTESTATION                                             |
| Reviewing Clinician: Dr. J. Doe, MD (Radiology) | Review Date: 2026-09-13     |
| Agreement Status: [X] Concur with AI Finding   [ ] Modify   [ ] Reject       |
| Clinical Notes: Right lower-lobe alveolar opacity consistent with bacterial   |
| consolidation. AI local attention correctly highlights right basal lobe.     |
| Signature: ___________________________  Date: ________________________       |
+-------------------------------------------------------------------------------+
| 9. REGULATORY & LEGAL DISCLAIMER                                              |
| NOTICE: This report was generated by an experimental machine learning system  |
| for investigative and clinical decision-support purposes only. It does not    |
| constitute a definitive medical diagnosis. Clinical correlation required.    |
+-------------------------------------------------------------------------------+
| Page 2 of 2 | MedViTV2 Research System | CONFIDENTIAL CLINICAL AUDIT          |
+-------------------------------------------------------------------------------+
```

---

## 4. Detailed Flowable Component Specifications

### 4.1 Header & Footer Canvas Decoration (`NumberedCanvas`)
A custom two-pass canvas (`NumberedCanvas`) tracks total page count and applies standard headers and footers dynamically:
* **Running Top Header:** Project identification, Case UUID, Report Version, Timestamp, and Security Badge (`CONFIDENTIAL`).
* **Running Bottom Footer:** Dynamic page number (`Page X of Y`), Research Disclaimer, System Build Hash.
* **Diagonal Watermark:** If `status == 'DRAFT'` or `version == 'v1.0'`, render a semi-transparent ($10\%$ opacity), $45^\circ$ rotated watermark: `"RESEARCH USE ONLY - NOT FINAL"`.

### 4.2 Section-by-Section Design Specs

| Section # | Module Name | Layout / Flowable | Data Source |
| :--- | :--- | :--- | :--- |
| **Sec 1** | Patient & Study Metadata | 4-column key-value `Table` with light-gray alternating row fill. | `cases`, `uploads` |
| **Sec 2** | Primary Diagnostic Finding | Prominent Callout Box (`Table` with colored border: Red for positive/pathology, Green for normal). Displays class name, probability $\%$, and confidence badge. | `predictions` |
| **Sec 3** | Multi-Class Probabilities | Clean horizontal bar representation or probability grid. | `predictions.class_probabilities` |
| **Sec 4** | Image Quality Audit | 3-column metric cards (`||d||_2`, Laplacian Sharpness, HF Energy Ratio, Noise level). | `quality_metrics` |
| **Sec 5** | Adaptive Feature Routing | Routing values ($\alpha, \beta$), architectural interpretation text, and a custom drawn horizontal color-split bar. | `routing_telemetry` |
| **Sec 6** | Multi-Branch Explainability | $2 \times 2$ grid table containing embedded PNGs ($180 \times 180\text{ pt}$ each) of (A) Input, (B) Local CAM, (C) Global CAM, (D) Adaptive CAM with caption labels. | `explanations` |
| **Sec 7** | Model Provenance | Tabular audit record containing Model Name, Version, Checkpoint Hash, PyTorch version, and Execution Duration. | `predictions.model_version` |
| **Sec 8** | Clinician Attestation | Form fields for Reviewer Name, License #, Agreement status checkbox grid, free-text Clinical Notes, and Signature Line. | `doctor_feedback` |
| **Sec 9** | Disclaimers & Sign-off | Formatted callout box with standardized institutional and safety warnings. | Static Config |

---

## 5. ReportLab Style Sheet & Theme Guidelines

```python
# Standard Report Palette Specification
PRIMARY_COLOR    = colors.HexColor("#1E3A8A")  # Deep Clinical Blue
SECONDARY_COLOR  = colors.HexColor("#0284C7")  # Tech Cyan
TEXT_MAIN        = colors.HexColor("#0F172A")  # Slate 900
TEXT_MUTED       = colors.HexColor("#64748B")  # Slate 500
BORDER_COLOR     = colors.HexColor("#CBD5E1")  # Slate 300
BG_CALLOUT       = colors.HexColor("#F8FAFC")  # Slate 50
ACCENT_ALERT     = colors.HexColor("#DC2626")  # Alert Red
ACCENT_SUCCESS   = colors.HexColor("#16A34A")  # Safe Green

# Font Hierarchies (Standard Core PostScript Fonts for Zero-Dependency Portability)
FONT_TITLE       = ("Helvetica-Bold", 14)
FONT_H1          = ("Helvetica-Bold", 11)
FONT_H2          = ("Helvetica-Bold", 9)
FONT_BODY        = ("Helvetica", 8)
FONT_BODY_BOLD   = ("Helvetica-Bold", 8)
FONT_SMALL       = ("Helvetica", 6.5)
FONT_MONO        = ("Courier", 7.5)
```

---

## 6. Report Versioning & State Transition Semantics

Reports adhere to strict append-only revision semantics. Regenerating or updating a report never overwrites an existing PDF file on disk.

```mermaid
stateDiagram-v2
    [*] --> Draft: Analysis Completed (Inference Finished)
    
    state Draft {
        [*] --> v1_0_Generated: System compiles v1.0 (AI Draft)
        v1_0_Generated --> FileSaved: Saved as report_v1.0.pdf
        FileSaved --> Watermarked: Contains "RESEARCH USE ONLY" Watermark
    }
    
    Draft --> Reviewed: Clinician Submits Feedback / Notes
    
    state Reviewed {
        [*] --> v1_1_Compiled: System compiles v1.1 (Annotated)
        v1_1_Compiled --> FeedbackAttached: Notes & Agreement Embedded
    }
    
    Reviewed --> Approved: Clinician Digitally Signs & Locks
    
    state Approved {
        [*] --> v2_0_Compiled: System compiles v2.0 (Final Approved)
        v2_0_Compiled --> WatermarkRemoved: Watermark Updated to "CLINICAL ATTESTED"
        WatermarkRemoved --> Locked: Immutably Archived (SHA-256 Registered)
    }
```

### 6.1 Database Schema Association
Every generated PDF is indexed in `clinical_reports`:
```sql
CREATE TABLE clinical_reports (
    id VARCHAR(36) PRIMARY KEY,
    case_id VARCHAR(36) NOT NULL REFERENCES cases(id),
    analysis_id VARCHAR(36) NOT NULL REFERENCES predictions(id),
    feedback_id VARCHAR(36) REFERENCES doctor_feedback(id),
    report_version VARCHAR(16) NOT NULL, -- '1.0', '1.1', '2.0'
    report_status VARCHAR(32) NOT NULL,  -- 'DRAFT', 'REVIEWED', 'APPROVED'
    file_path VARCHAR(512) NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    sha256_checksum VARCHAR(64) NOT NULL,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 7. Medical Safety & Disclaimer Notice

Every generated report must include the following unalterable disclaimer block in Section 9:

> **RESEARCH & DECISION SUPPORT DISCLAIMER:**  
> This diagnostic report was generated automatically by an experimental deep learning system utilizing *Input-Adaptive Local–Global Feature Routing for MedViTV2*. This software is intended solely for academic research, technical validation, and secondary clinical decision support. The predictions, routing coefficients ($\alpha, \beta$), and Grad-CAM salience maps do not constitute independent medical diagnoses. The treating clinician maintains complete medical and legal responsibility for patient diagnosis, care pathways, and clinical interventions.
