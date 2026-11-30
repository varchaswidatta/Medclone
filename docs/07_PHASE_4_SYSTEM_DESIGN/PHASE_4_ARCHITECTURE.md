# Phase 4 System Architecture Blueprint
## High-Level System Architecture, Component Topologies & Data Flow

---

## 1. Overall System Architecture Diagram

```mermaid
graph TD
    User([Clinician / Reviewer]) -->|Browser GUI| Frontend[Frontend Web Application\nReact + Vite]
    
    subgraph Client Layer
        Frontend -->|State Management| StateManager[React State / Context]
        StateManager -->|HTTP / JSON Requests| ApiClient[Axios API Client]
    end
    
    ApiClient -->|REST API / Multipart| BackendServer[Backend Server\nFastAPI Monolith]
    
    subgraph Backend Application Layer
        BackendServer --> RouterLayer[FastAPI Route Handlers\n/api/cases, /api/analyze, etc.]
        RouterLayer --> IngestionService[Medical File Ingestion Engine\nDICOM, NIfTI, TIFF, PNG, JPG]
        RouterLayer --> InferenceService[Inference & Telemetry Service]
        RouterLayer --> ReportService[Clinical PDF Report Engine\nReportLab]
        RouterLayer --> DatabaseService[SQLAlchemy CRUD Service]
    end
    
    subgraph Storage & Persistence Layer
        DatabaseService --> Database[(SQLite / PostgreSQL\nmedvit_clinical.db)]
        IngestionService --> FileStorage[(Local File Storage\nstorage/uploads/, storage/processed/)]
        ReportService --> ReportStorage[(Report Storage\nstorage/reports/)]
        InferenceService --> CamStorage[(Explainability Storage\nstorage/explanations/)]
    end
    
    subgraph Frozen ML Core Layer [Strictly Frozen Research Core]
        InferenceService --> ModelWrapper[MedViTV2 Adaptive Inference Engine]
        ModelWrapper --> QualityEncoder[Degradation Quality Encoder\nLaplacian + FFT HFER]
        ModelWrapper --> Backbone[Hierarchical MedViTV2 Backbone\nDiNA Local + KAN Global]
        ModelWrapper --> Router[4-Stage Adaptive Router\nSoftmax Gating α + β = 1.0]
        ModelWrapper --> GradCAM[Multi-Branch Grad-CAM Engine]
        ModelWrapper --> CheckpointStore[(Frozen Checkpoints\n*.pth Binaries)]
    end
```

---

## 2. Research Layer vs. Application Layer Boundaries

To prevent research corruption, the system enforces a strict architectural boundary:

```mermaid
graph LR
    subgraph Application & Deployment Layer [Layer B]
        A[Ingestion Engine] --> B[FastAPI Controller]
        B --> C[PostgreSQL / SQLite DB]
        B --> D[ReportLab PDF Generator]
        B --> E[React / Vite GUI]
    end
    
    subgraph Frozen Research ML Layer [Layer A]
        F[Frozen Checkpoints *.pth]
        G[MedViTV2 Adaptive Backbone]
        H[Quality Encoder d in R16]
        I[Adaptive Feature Router MLP]
        J[Multi-Branch Grad-CAM]
    end
    
    B ====>|Sends [1, 3, 224, 224] Tensor| G
    G ====>|Returns Logits, α, β, d| B
    J ====>|Returns CAM Heatmaps| B
    
    style Application Layer fill:#e8f4f8,stroke:#0077b6,stroke-width:2px
    style Frozen Research ML Layer fill:#e8f8f5,stroke:#00a86b,stroke-width:2px
```

### Architectural Guarantees:
1. **Unidirectional Invocation:** The application calls the ML core only via forward inference methods.
2. **Zero Metadata Ingress:** The application never passes patient names, demographics, human/veterinary tags, or species labels into the neural network.
3. **Immutability of Weights:** Checkpoint `.pth` files are loaded in read-only evaluation mode (`torch.no_grad()`, `model.eval()`).

---

## 3. End-to-End User & Analysis Workflow Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Clinician as Clinician / Doctor
    participant UI as React Frontend
    participant API as FastAPI Backend
    participant Ingest as Ingestion Engine
    participant ML as Frozen ML Core
    participant DB as SQLite / Postgres DB
    participant Report as PDF Report Engine

    Clinician->>UI: Uploads Medical Image (DICOM / PNG)
    UI->>API: POST /api/cases/analyze (Multipart)
    API->>Ingest: Parse file, extract 2D slice, normalize to [1, 3, 224, 224]
    Ingest-->>API: Preprocessed Tensor & Image Metadata
    
    API->>ML: Run Forward Pass (Quality Encoder + Adaptive MedViTV2)
    ML-->>API: Predictions, Softmax Confidence, α/β Telemetry, Quality Metrics
    
    API->>ML: Run Multi-Branch Grad-CAM (Target Class)
    ML-->>API: Local CAM, Global CAM, Adaptive CAM Arrays
    
    API->>DB: Save Case, Image, Prediction & Telemetry Records
    DB-->>API: Case ID & Prediction ID
    
    API-->>UI: Return Diagnostic JSON + Base64 CAM Maps
    UI->>Clinician: Renders Prediction, α/β Gauges & 4-Pane Grad-CAM
    
    opt Doctor Review & Feedback
        Clinician->>UI: Enters Diagnostic Agreement & Clinical Notes
        UI->>API: POST /api/cases/{id}/feedback
        API->>DB: Save Doctor Feedback & Notes
    end

    Clinician->>UI: Requests Clinical PDF Report
    UI->>API: POST /api/cases/{id}/report
    API->>Report: Compile PDF with Metadata, Diagnosis, Telemetry & Grad-CAM
    Report-->>API: Generated PDF Filepath
    API->>DB: Record Clinical Report v1.0
    API-->>UI: Return PDF Download URL / Stream
    UI->>Clinician: Displays Downloadable PDF Report
```

---

## 4. Backend Modular Monolithic Architecture

```mermaid
graph TD
    subgraph FastAPI Application Architecture
        Main[backend/api/main.py\nFastAPI Application Instance & Middleware]
        
        subgraph Route Controllers [/api]
            CaseRoutes[cases.py\nCase Registration & History]
            AnalysisRoutes[analysis.py\nInference & Triage Dispatch]
            ReportRoutes[reports.py\nPDF Export & Sign-Off]
            FeedbackRoutes[feedback.py\nDoctor Reviews & Ratings]
            AdminRoutes[admin.py\nHealth & Storage Audit]
        end
        
        subgraph Business Logic & Services
            IngestService[ingestion/file_parsers.py\nDICOM/NIfTI/TIFF/PNG Reader]
            InferService[services/inference_service.py\nModel Dispatcher & Telemetry Logger]
            GradCamService[services/gradcam_service.py\nExplainability Renderer]
            RepGenService[reporting/report_generator.py\nReportLab PDF Builder]
            KbService[knowledge_base/kb_service.py\nClinical Knowledge Dictionary]
        end
        
        subgraph Data Access Layer
            CrudModule[database/crud.py\nDatabase Queries & Mutations]
            DbModels[database/models.py\nSQLAlchemy Entity Definitions]
            DbSession[database/session.py\nSession Factory & Engine]
        end
    end
    
    Main --> CaseRoutes & AnalysisRoutes & ReportRoutes & FeedbackRoutes & AdminRoutes
    CaseRoutes & AnalysisRoutes --> IngestService & InferService & GradCamService
    ReportRoutes --> RepGenService
    AnalysisRoutes --> KbService
    CaseRoutes & AnalysisRoutes & ReportRoutes & FeedbackRoutes --> CrudModule
    CrudModule --> DbModels --> DbSession
```

---

## 5. Local Deployment Topology

```mermaid
graph TD
    subgraph User Local Workstation
        subgraph Web Browser [Port 5173]
            Browser[Vite React Single-Page Application]
        end
        
        subgraph Python Backend Process [Port 8000]
            Uvicorn[Uvicorn ASGI Server]
            FastAPI[FastAPI Backend Application]
            PyTorch[PyTorch Inference Subsystem\nCPU / CUDA]
        end
        
        subgraph Local Persistent Storage
            SQLite[(SQLite Database\nmedvit_clinical.db)]
            Disk[(Local File System\nstorage/uploads/\nstorage/reports/)]
            Checkpoints[(Model Checkpoints\ncheckpoints/*.pth)]
        end
    end
    
    Browser <-->|HTTP / JSON on http://localhost:8000| Uvicorn
    Uvicorn --> FastAPI
    FastAPI --> PyTorch
    PyTorch <--> Checkpoints
    FastAPI <--> SQLite
    FastAPI <--> Disk
```
