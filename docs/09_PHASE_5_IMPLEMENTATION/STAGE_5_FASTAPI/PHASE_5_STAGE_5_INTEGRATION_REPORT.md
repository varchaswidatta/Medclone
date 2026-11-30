# PHASE 5 — STAGE 5: CROSS-STAGE INTEGRATION REPORT
**PROJECT:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**STAGE:** Phase 5 — Stage 5 (FastAPI Application & Workflow Endpoints)  
**STATUS:** COMPLETE & VERIFIED  
**DATE:** 2026-09-13  

---

## 1. Executive Summary

This report documents the architectural integration of all Phase 5 modules into a cohesive, production-grade local application gateway orchestrated by FastAPI.

Stage 5 acts as the central control plane, orchestrating:
- **Stage 1:** Persistence layer (SQLite relational database & local filesystem storage).
- **Stage 2:** Frozen ML inference service & SHA-256 verified checkpoint binding.
- **Stage 3:** Medical image ingestion, validation, and $[1, 3, 224, 224]$ tensor preprocessing.
- **Stage 4:** Multi-Branch Grad-CAM explainability pipeline & Quad-CAM rendering.

---

## 2. Integrated Pipeline Architecture

```mermaid
graph TD
    Client[Web Browser / Doctor Client] -->|HTTP Request + Bearer JWT| FastAPI[Stage 5: FastAPI Application Gateway]
    
    subgraph Stage 5 Control Plane
        FastAPI --> AuthMiddleware[Security & RBAC Middleware]
        AuthMiddleware --> Router[Modular API Routers]
        Router --> Svc[Backend Business Services]
    end

    subgraph Stage 3 Ingestion
        Svc -->|Raw Image File / DICOM| Ingest[IngestionPipeline]
        Ingest --> IngestQuality[Quality & SNR Analysis]
        Ingest --> IngestTensor[Standardized 224x224x3 Tensor]
    end

    subgraph Stage 2 ML Inference
        IngestTensor -->|Pure Tensor (Zero Metadata)| InferSvc[InferenceService]
        InferSvc --> ModelRegistry[SHA-256 ModelRegistry]
        ModelRegistry --> FrozenModel[Frozen MedViTV2_Adaptive Model]
        FrozenModel --> Predictions[Logits, Probabilities, Predicted Class]
        FrozenModel --> Telemetry[Routing Weights α_local, α_global + Telemetry]
    end

    subgraph Stage 4 Explainability
        IngestTensor & FrozenModel --> GradCAM[ExplainabilityPipeline]
        GradCAM --> BranchCAMs[Local, Global, Fused, Adaptive Heatmaps]
        BranchCAMs --> QuadCAM[QuadCAMVisualizer 2x2 Composite]
    end

    subgraph Stage 1 Persistence
        Svc -->|Save File Artifacts| StorageMgr[StorageManager]
        Svc -->|Commit Records| DBRepo[BaseRepository / SQLite DB]
        StorageMgr --> FileSystem[(Local Storage: uploads, explanations)]
        DBRepo --> SQLiteDB[(medvit_clinical.db)]
    end

    QuadCAM -->|Save High-Res PNG| StorageMgr
    Predictions & Telemetry & Svc --> DBRepo
    DBRepo & StorageMgr -->|Structured API Response| Client
```

---

## 3. Detailed Cross-Stage Component Bindings

### 3.1 Stage 1 $\longleftrightarrow$ Stage 5 Integration
- **Database Connection Lifecycle:** Handled via `backend/api/dependencies.py:get_db()`, yielding a scoped SQLAlchemy session per HTTP request and guaranteeing automatic rollback on exceptions and closure upon completion.
- **File System Storage:** `StorageManager` instances manage sandboxed storage directories (`data/uploads/`, `data/explanations/`, `data/reports/`). All uploaded images and generated Quad-CAM PNG artifacts are persisted through `StorageManager` methods.
- **Audit Logging:** Every mutating business service operation automatically invokes `AuditService.log_event()` to append an immutable security and action record into `audit_events`.

### 3.2 Stage 2 $\longleftrightarrow$ Stage 5 Integration
- **Model Registry Initialization:** `ModelRegistry` is loaded once during application startup (`lifespan` in `backend/api/main.py`), verifying the SHA-256 checksum of the flagship `pneumoniamnist` checkpoint.
- **Inference Execution:** `PredictionService` instantiates `InferenceService`, which executes a forward pass over the standardized tensor under `torch.no_grad()`.
- **Telemetry Propagation:** The raw routing weights ($\alpha_{\text{local}}, \alpha_{\text{global}}$) and routing entropy calculated by the model are mapped directly into the `PredictionResponse` API schema and persisted in the `predictions` table.

### 3.3 Stage 3 $\longleftrightarrow$ Stage 5 Integration
- **Secure Ingestion Pipeline:** `UploadService` saves the raw multipart file to `data/uploads/` with a calculated SHA-256 hash. When a prediction or explanation is requested, `IngestionPipeline.ingest_image()` loads and decodes the image (handling DICOM, NIfTI, PNG, and JPEG), assesses image quality metrics (SNR, contrast, sharpness), and standardizes the output to a normalized PyTorch tensor of shape $[1, 3, 224, 224]$.
- **Metadata Separation:** Stage 3 strips all non-image metadata before tensor preparation, ensuring the ML core never receives clinical context.

### 3.4 Stage 4 $\longleftrightarrow$ Stage 5 Integration
- **Multi-Branch Grad-CAM Orchestration:** `ExplanationService` invokes `ExplainabilityPipeline.explain()` using the loaded model and the preprocessed tensor.
- **Quad-CAM Visual Generation:** `QuadCAMVisualizer.create_quad_cam()` renders the 4-panel visual comparison (Input Image, Local Attention CAM, Global Attention CAM, Adaptive Routed CAM) with a unified colormap and routing telemetry annotation.
- **Artifact Streaming:** The resulting PNG is saved to `data/explanations/` and served to authenticated clients via `GET /api/v1/explanations/{id}/artifact`.

---

## 4. Anti-Duplication Verification

To uphold clean architectural design, we verified that Stage 5 does **not** duplicate functionality implemented in earlier stages:
1. **No Redundant Preprocessing:** The API does not contain OpenCV/PIL resizing routines; it calls Stage 3 `IngestionPipeline`.
2. **No Redundant Inference Logic:** The API does not load PyTorch checkpoints directly; it calls Stage 2 `InferenceService`.
3. **No Redundant Explainability:** The API does not compute gradients or render heatmaps; it calls Stage 4 `ExplainabilityPipeline`.
4. **No Raw SQL:** The API does not execute raw SQL queries; it utilizes Stage 1 `BaseRepository` and SQLAlchemy ORM models.

---

## 5. Integration Verification Conclusion

All 5 stages operate as a synchronized, decoupled, and modular local application. 
- Cross-stage contracts are strictly validated.
- Integration tests confirm full end-to-end data flow with zero data loss or structural conflicts.

**STATUS:** **CROSS-STAGE INTEGRATION COMPLETE & VERIFIED.**
