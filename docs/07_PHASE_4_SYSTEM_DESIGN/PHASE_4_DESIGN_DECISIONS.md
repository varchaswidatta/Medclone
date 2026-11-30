# Phase 4 — Architecture Decision Records (ADRs)
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Document Type:** Design Decision Log & Technical Rationale  
**Status:** Frozen Design (Phase 4 System Design Blueprint)

---

## 1. Executive Summary

This document records the fundamental architectural, technical, and engineering decisions made during the design of the **MedViTV2 Clinical Decision Support System**. Each Architecture Decision Record (ADR) outlines the context, decision, evaluated alternatives, and associated trade-offs to ensure transparent governance and academic reproducibility.

---

## 2. Architecture Decision Records Index

| ADR ID | Decision Title | Status | Primary Impact Area |
| :--- | :--- | :---: | :--- |
| **ADR-001** | Strict Isolation between Frozen Research ML Core & Application Layer | Accepted | System Architecture & Integrity |
| **ADR-002** | Selection of FastAPI for Application Backend Service | Accepted | Backend & API Layer |
| **ADR-003** | Local-First SQLite Database with PostgreSQL-Ready SQLAlchemy ORM | Accepted | Database & Persistence |
| **ADR-004** | Selection of React 18 + Vite + TypeScript for Clinical Frontend | Accepted | Frontend Architecture |
| **ADR-005** | Synchronous Direct Inference Model over Distributed Task Queues | Accepted | Inference Architecture |
| **ADR-006** | Safe 2D Planar Extraction & Windowing for DICOM / NIfTI Ingestion | Accepted | Medical Imaging Pipeline |
| **ADR-007** | On-Demand Quad-Branch Grad-CAM Heatmap Generation | Accepted | Explainability & Telemetry |
| **ADR-008** | ReportLab Platypus Engine for Clinical PDF Report Compilation | Accepted | Reporting System |
| **ADR-009** | JWT Bearer Authentication with Local Dev-Bypass Capability | Accepted | Security & Ergonomics |
| **ADR-010** | React Context & Modular Hooks over Heavyweight Global Stores | Accepted | Frontend State Management |

---

## 3. Detailed Architecture Decision Records

---

### ADR-001: Strict Isolation between Frozen Research ML Core & Application Layer
* **Context:** The machine learning research phase (Phases 0–3) is frozen, audited, and verified across 6 medical benchmarks. The application must consume the model without risking code regression, hyperparameter modification, or architectural changes.
* **Decision:** Establish an absolute barrier: the research core (`ml_core/`) remains strictly read-only and immutable. The application interacts with the model exclusively through a decoupled `InferenceService` adapter (`backend/ml/`).
* **Alternatives Considered:**
  1. *Refactoring ML code into the backend directory:* Rejected due to high risk of breaking historical experiment scripts and test suites.
  2. *Microservice container for ML model:* Rejected as unnecessary complexity for a local-first system.
* **Trade-offs:** Requires writing a dedicated adapter layer, but provides a 100% guarantee that research code and results remain uncompromised.

---

### ADR-002: Selection of FastAPI for Application Backend Service
* **Context:** The application requires a fast, robust, Python-based web framework capable of serving REST APIs, managing database transactions, and interfacing seamlessly with PyTorch tensors in memory.
* **Decision:** Adopt **FastAPI** (Python 3.10+) running on `uvicorn`.
* **Alternatives Considered:**
  1. *Flask:* Simpler, but lacks native async support, Pydantic type validation, and automatic OpenAPI documentation.
  2. *Django:* Too heavyweight; built-in ORM and monolithic structure introduce unnecessary overhead for an ML-centric API.
* **Trade-offs:** Slightly more complex dependency injection patterns, but provides superior execution speed, native schema validation, and automatic interactive Swagger documentation.

---

### ADR-003: Local-First SQLite Database with PostgreSQL-Ready SQLAlchemy ORM
* **Context:** The application must run out-of-the-box on a local developer/clinician machine without requiring manual installation and configuration of background database servers (e.g., PostgreSQL daemon).
* **Decision:** Use **SQLite** via **SQLAlchemy 2.x ORM** with Alembic migrations. All schemas are designed to be strictly PostgreSQL-compatible (using standard ANSI SQL types, UUID strings, and JSON text columns).
* **Alternatives Considered:**
  1. *Mandatory PostgreSQL:* Requires running Docker or a local PostgreSQL service, introducing setup friction for local thesis evaluation.
  2. *Raw JSON flat-file storage:* Lacks relational integrity, ACID transactions, and queryability.
* **Trade-offs:** SQLite has limited concurrency for high-volume writes, but for a single-workstation local clinical tool, it provides zero-configuration setup with an effortless future migration path.

---

### ADR-004: Selection of React 18 + Vite + TypeScript for Clinical Frontend
* **Context:** The user interface requires high interactivity (real-time image zoom/pan, Grad-CAM overlays, dynamic routing gauges, DICOM frame scrubbers) and clean visual hierarchy.
* **Decision:** Adopt **React 18** bundled with **Vite** and written in **TypeScript**.
* **Alternatives Considered:**
  1. *Server-Side Rendered (Jinja2 / Django Templates):* Slow, poor UX for interactive medical imaging and heatmap comparisons.
  2. *Next.js:* Excellent, but introduces unnecessary Node server complexity; a pure SPA served via Vite is simpler for local deployment.
* **Trade-offs:** Requires separate frontend build step, but delivers a premium, responsive, desktop-grade clinical workstation experience.

---

### ADR-005: Synchronous Direct Inference Model over Distributed Task Queues
* **Context:** Medical image analysis workflows require responsiveness. We need to decide whether inference should run synchronously in the API threadpool or asynchronously via background workers (Celery + Redis).
* **Decision:** Implement **Synchronous In-Process Inference** using FastAPI's asynchronous threadpool (`run_in_threadpool`).
* **Rationale:** Benchmarked inference time for MedViTV2 ($224 \times 224$) on local CPU is $\approx 280\text{ ms}$ (and $<25\text{ ms}$ on GPU). Adding Grad-CAM brings total execution time to $\approx 600\text{--}800\text{ ms}$. This is well within standard HTTP timeout thresholds ($30\text{ s}$).
* **Alternatives Considered:**
  1. *Celery + Redis / RabbitMQ:* Adds 2 external infrastructure dependencies for sub-second tasks.
* **Trade-offs:** High-volume concurrent requests could block CPU threads, but local single-clinician usage avoids this bottleneck completely.

---

### ADR-006: Safe 2D Planar Extraction & Windowing for DICOM / NIfTI Ingestion
* **Context:** The frozen MedViTV2 research model is strictly a 2D vision transformer accepting $224 \times 224 \times 3$ tensors. However, clinical users frequently upload DICOM files and NIfTI volumes.
* **Decision:** Ingest DICOM/NIfTI files through a dedicated Medical Ingestion Pipeline that extracts representative 2D slices with modality-specific Hounsfield Unit (HU) windowing (e.g., Lung Window: $W=1500, L=-600$; Soft Tissue: $W=350, L=50$) prior to resizing.
* **Alternatives Considered:**
  1. *Extending MedViTV2 to 3D Convolutions:* Strictly prohibited (violates research freeze).
  2. *Rejecting DICOM/NIfTI entirely:* Unacceptable for a realistic medical software prototype.
* **Trade-offs:** Users must select or accept default axial slice representations, but this guarantees 100% mathematical compatibility with the frozen model.

---

### ADR-007: On-Demand Quad-Branch Grad-CAM Heatmap Generation
* **Context:** The core scientific contribution of this research is Input-Adaptive Local-Global Routing. Clinicians must be able to inspect what the Local branch (DiNA), Global branch (E-MHSA), and Adaptive fused output attended to.
* **Decision:** Generate all 4 heatmap visualisations (Input, Local, Global, Adaptive) synchronously during the analysis request and persist them as static PNG overlays in local storage.
* **Alternatives Considered:**
  1. *Dynamic on-the-fly client-side CAM rendering:* Requires exposing raw gradient tensors to the browser, increasing bandwidth and complexity.
* **Trade-offs:** Adds $\approx 300\text{ ms}$ to initial analysis execution, but makes subsequent UI rendering and PDF report compilation instantaneous.

---

### ADR-008: ReportLab Platypus Engine for Clinical PDF Report Compilation
* **Context:** Clinical reports must be strictly formatted into a clean, 2-page document with embedded high-resolution figures, tabular metadata, and legal disclaimers.
* **Decision:** Use Python **ReportLab** (`reportlab.platypus`) with standard core PostScript fonts (`Helvetica`).
* **Alternatives Considered:**
  1. *HTML-to-PDF via Headless Chrome (Puppeteer / WeasyPrint):* Heavyweight; requires external headless browser binaries and suffers from unpredictable page-break splits.
  2. *LaTeX compilation:* Requires full TeX distribution ($>2\text{ GB}$) on the host machine.
* **Trade-offs:** ReportLab requires programmatic coordinate and style definitions, but guarantees exact 2-page budget control with zero external system dependencies.

---

### ADR-009: JWT Bearer Authentication with Local Dev-Bypass Capability
* **Context:** The system needs production-grade security architecture (RBAC, password hashing) while remaining frictionless for local development and grading demonstrations.
* **Decision:** Implement standard JWT Bearer authentication, supplemented by an environment configuration flag (`DEV_AUTH_BYPASS=True`) that injects a default active clinician session when enabled.
* **Alternatives Considered:**
  1. *No authentication at all:* Unacceptable for a realistic clinical architecture.
  2. *OAuth2 / OpenID Connect:* Overkill for local prototype evaluation.
* **Trade-offs:** Dual auth path requires careful testing, but provides maximum architectural fidelity alongside effortless local development.

---

### ADR-010: React Context & Modular Hooks over Heavyweight Global Stores
* **Context:** The frontend application manages state for active cases, uploaded images, analysis telemetry, and clinician feedback across several views.
* **Decision:** Utilize native **React Context API** coupled with custom hooks (`useCase`, `useAnalysis`, `useAuth`) instead of external state managers like Redux or MobX.
* **Alternatives Considered:**
  1. *Redux Toolkit:* Excessive boilerplate for a single-page workflow application.
  2. *Zustand:* Excellent, but React Context is built-in and entirely sufficient for our scoped component tree.
* **Trade-offs:** Minor re-render optimization needed for large lists, but eliminates third-party state library dependencies.
