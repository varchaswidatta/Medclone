# PHASE 5 — STAGE 5: OCCURRENCE & DEPENDENCY AUDIT
## MedViTV2 Adaptive Feature Routing Clinical System
### Comprehensive Repository-Wide API, Services, Models, and Endpoint Occurrence Analysis

**Audit Date:** 2026-09-13  
**Auditor:** Antigravity AI Systems Engineer  
**Stage:** Phase 5 — Stage 5 (FastAPI Application & Workflow Endpoints)  
**Status:** COMPLETE & VERIFIED  

---

## 1. Executive Summary & Objective

The objective of Stage 5 is to implement a robust, production-grade, local-first FastAPI application gateway that exposes the verified capabilities of Stages 1–4:
- **Stage 1:** Relational persistence (10 SQLAlchemy models, repositories, SQLite session management, StorageManager).
- **Stage 2:** Frozen ML Inference Service (`InferenceService`, checkpoint registry, SHA-256 verification, deterministic evaluation, input-adaptive routing telemetry, quality norm telemetry).
- **Stage 3:** Medical Image Ingestion Pipeline (`IngestionPipeline`, DICOM windowing/rescaling, NIfTI 3D slice extraction, raster loading, ImageNet canonical preprocessing, security validation).
- **Stage 4:** Multi-Branch Grad-CAM & Quad-CAM Explainability Pipeline (`GradCAMService`, `QuadCAMGenerator`, `ExplainabilityPipeline`, artifact generation, DB persistence).

Before implementing new code, a full repository audit was conducted across all files, classes, routes, security mechanisms, database sessions, and endpoints to identify legacy artifacts, duplicate logic, security vulnerabilities, and integration boundaries.

---

## 2. Occurrence Inventory Across the Repository

### 2.1 API & Endpoint Occurrences
| Search Term / Symbol | File Location(s) | Role / Context | Action for Stage 5 |
| :--- | :--- | :--- | :--- |
| `FastAPI`, `app = FastAPI(...)` | `backend/api/main.py` | Monolithic legacy prototype app with hardcoded demo cases | **REPLACE** with clean modular FastAPI app with modern `lifespan` handler |
| `@app.on_event("startup")` | `backend/api/main.py:54` | Deprecated startup hook calling legacy `init_db()` | **REMOVE** & replace with modern async `lifespan` context manager |
| `CORSMiddleware`, `allow_origins=["*"]` | `backend/api/main.py:47` | Permissive CORS configuration with `allow_credentials=True` | **REPLACE** with strict explicit origins (`http://localhost:3000`, `http://127.0.0.1:3000`, etc.) |
| `APIRouter` | None currently in `backend/api/` | Previously monolithic | **INTRODUCE** modular routers in `backend/api/routers/` |
| `/api/health`, `/health` | `backend/api/main.py:165`, `tests/test_api.py:13` | Legacy health check | **STANDARDIZE** into `/health`, `/health/ready`, `/health/live`, `/api/v1/health` |
| `/api/analyze` | `backend/api/main.py:228`, `tests/test_api.py:39` | Legacy analysis endpoint | **PRESERVE** via compatibility layer + provide explicit Stage 5 workflow (`/cases`, `/uploads`, `/predict`, `/explain`) |
| `/api/samples`, `/api/benchmark-stats` | `backend/api/main.py:177, 195` | Legacy demo endpoints | **MODULARIZE** under `models.py` / `cases.py` router |
| `/api/reports/version`, `/api/feedback` | `backend/api/main.py:339, 443` | Legacy report/feedback endpoints | **REFACTOR** to use Stage 1 repository entities and proper authorization |
| `/api/cases/{upload_id}/audit-trail` | `backend/api/main.py:469` | Legacy audit query | **MODULARIZE** under `audit.py` router with admin access control |

### 2.2 Security, Auth & RBAC Occurrences
| Feature / Concept | Current State in Repository | Identified Risk / Gap | Stage 5 Target Implementation |
| :--- | :--- | :--- | :--- |
| `User` Model | Exists in `backend/database/models.py:39` with `role`, `hashed_password` | No authentication endpoints or JWT verification existed | Create `AuthService` with PBKDF2-HMAC-SHA256 password hashing, signed HMAC-SHA256 tokens, `/api/v1/auth/login`, `/register`, `/me` |
| Role-Based Access Control | Defined in `User` (`DOCTOR`, `ADMIN`, `RESEARCHER`) | No dependency guards on routes | Implement `require_role(...)` and `get_current_user` dependencies in `backend/api/dependencies.py` |
| Request Correlation ID | Not implemented | Traceability gap | Implement `CorrelationIdMiddleware` injecting `X-Request-ID` in headers and logging |
| Error Sanitization | Stack traces and raw internal paths could leak | Information disclosure risk | Centralized error handler returning `{ status: "error", error: { code, message, request_id } }` |

### 2.3 Database & Storage Layer Occurrences
| Entity / Service | Location | Status in Stages 1–4 | Stage 5 Integration Strategy |
| :--- | :--- | :--- | :--- |
| SQLAlchemy Session | `backend/database/connection.py`, `backend/database/session.py` | Initialized and verified in Stage 1 | Inject via `Depends(get_db)` FastAPI dependency with proper commit/rollback lifecycle |
| 10 Domain Models | `backend/database/models.py` | Complete & verified (Users, Cases, Uploads, Predictions, Telemetry, Quality, Explanations, Reports, Feedback, Audit) | Directly orchestrate via `backend/database/repository.py` |
| `StorageManager` | `backend/storage/storage_manager.py` | Safe path resolution, SHA verification, quota/size enforcement | Used by `UploadService` and `ExplanationService` for secure physical storage |

### 2.4 ML Inference & Ingestion Layer Occurrences
| Service | Location | Contract Status | Stage 5 Integration Strategy |
| :--- | :--- | :--- | :--- |
| `InferenceService` | `backend/ml/inference_service.py` | Frozen, deterministic, cached, SHA-256 verified | Invoked by `PredictionService` without any model mutation |
| `IngestionPipeline` | `backend/ingestion/pipeline.py` | Validated formats (DICOM, NIfTI, PNG, JPG, TIFF), canonical preprocessing | Invoked by `UploadService` upon file upload |
| `GradCAMService` | `backend/explainability/gradcam_service.py` | Isolated gradient computation, Multi-Branch heatmaps | Invoked by `ExplanationService` |
| `QuadCAMGenerator` | `backend/explainability/quad_cam_generator.py` | Turbo colormap rendering, 2x2 composite figure | Invoked by `ExplanationService` |

---

## 3. Conflicting and Legacy Code Identified

1. **Monolithic `backend/api/main.py`:**
   - **Conflict:** Directly initialized an untrained `MedViTV2Adaptive(num_human_classes=10, num_vet_classes=5)` at module import time instead of using `InferenceService` and `CHECKPOINT_REGISTRY`.
   - **Resolution:** Replaced by modular architecture with `InferenceService` dependency and lifespan management.
2. **CORS Configuration:**
   - **Conflict:** `allow_origins=["*"]` with `allow_credentials=True` is an insecure CORS configuration rejected by modern browser standards.
   - **Resolution:** Explicit local origins configured (`http://localhost:3000`, `http://127.0.0.1:3000`, `http://localhost:5173`, `http://127.0.0.1:5173`).
3. **Deprecated FastAPI Lifecycles:**
   - **Conflict:** `@app.on_event("startup")` and `@app.on_event("shutdown")` are deprecated in FastAPI.
   - **Resolution:** Replaced with `@asynccontextmanager async def lifespan(app: FastAPI): ...`.
4. **Hardcoded Demo Mocking:**
   - **Conflict:** Synthetic data generation and hardcoded species routing in legacy routes.
   - **Resolution:** Every prediction strictly executes real frozen model inference against verified checkpoints.

---

## 4. Frozen & Untouched Boundaries

The following core modules remain **100% frozen and untouched**:
- `ml_core/` (Architecture, DiNA, E-MHSA, KAN, Adaptive Router, Loss functions, Grad-CAM).
- `checkpoints/` (All 6 verified checkpoint binaries and SHA-256 digests).
- `experiments/` (All historical benchmark logs and telemetry).
- Stage 1–4 foundational code (`backend/database/models.py`, `backend/ml/checkpoint_registry.py`, `backend/ingestion/security.py`, `backend/explainability/gradcam_service.py`).

---

## 5. Summary & Readiness Assessment

The occurrence audit confirms that all prerequisites for Stage 5 are satisfied:
- Stage 1–4 modules provide high-level orchestrators (`IngestionPipeline`, `InferenceService`, `ExplainabilityPipeline`, `StorageManager`, Repositories).
- The legacy `backend/api/main.py` can be refactored into a clean, modular router structure with zero regressions to existing tests.
- Proceeding with the formal Implementation Plan.
