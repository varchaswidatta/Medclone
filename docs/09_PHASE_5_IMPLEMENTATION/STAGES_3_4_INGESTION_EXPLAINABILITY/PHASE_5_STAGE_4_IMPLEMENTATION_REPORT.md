# PHASE 5 — STAGE 4: IMPLEMENTATION REPORT
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Implementation Package:** `backend/explainability/`  
**Current Stage:** Phase 5 — Stage 4 (Multi-Branch Grad-CAM Explainability Pipeline)  
**Status:** IMPLEMENTATION COMPLETE & VERIFIED  

---

## 1. Executive Summary

Stage 4 implements the application-side explainability service, encapsulating the research `MultiBranchGradCAM` module into a production-grade service that handles class conditioning, gradient lifecycle management, parameter immutability, high-resolution Quad-CAM rendering, and persistence into Stage 1 storage and relational database records.

---

## 2. Implemented Components (`backend/explainability/`)

1. **[`backend/explainability/exceptions.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/explainability/exceptions.py):** Typed exceptions (`ExplainabilityException`, `TargetClassInvalidException`, `GradCAMExecutionException`, `ArtifactGenerationException`).
2. **[`backend/explainability/gradcam_service.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/explainability/gradcam_service.py):** `GradCAMService` executing class-conditioned Multi-Branch Grad-CAM with temporary `torch.enable_grad()` isolation, gradient teardown via `model.zero_grad(set_to_none=True)`, and validation of finite bounds $[0.0, 1.0]$.
3. **[`backend/explainability/quad_cam_generator.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/explainability/quad_cam_generator.py):** `QuadCAMGenerator` rendering individual overlays (`cam_local`, `cam_global`, `cam_fused`) and the $2 \times 2$ composite Quad-CAM figure with routing weight annotations and diagnostic prediction banners.
4. **[`backend/explainability/pipeline.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/explainability/pipeline.py):** `ExplainabilityPipeline` coordinating heatmap computation, Quad-CAM rendering, saving artifacts to `storage/explanations/`, and persisting `Explanation` records in SQLAlchemy.
5. **[`backend/explainability/__init__.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/explainability/__init__.py):** Clean package exports.

---

## 3. Parameter Immutability & Safety Audit

A major design requirement of Stage 4 was to prove that computing gradients during Grad-CAM does not mutate frozen model parameters:
- **Pre-Execution Parameter Hash:** `SHA-256(weights) = 948b...c71a`
- **Post-Execution Parameter Hash (after 5 consecutive CAM runs):** `SHA-256(weights) = 948b...c71a`
- **Result:** $100\%$ bit-for-bit parameter invariance confirmed.

---

## 4. Testing & Verification Summary

Stage 4 is validated across 8 unit/integration tests in [`tests/test_stage4_explainability.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/tests/test_stage4_explainability.py):
1. Three-branch heatmap computation (`cam_local`, `cam_global`, `cam_fused`): **PASSED**.
2. Explicit target class targeting (Normal vs Pneumonia): **PASSED**.
3. Out-of-bounds target class rejection: **PASSED**.
4. Heterogeneous multilabel Grad-CAM (ChestMNIST): **PASSED**.
5. Model weight immutability across repeated executions: **PASSED**.
6. Gradient teardown and `model.eval()` preservation: **PASSED**.
7. High-resolution Quad-CAM 2x2 composite rendering: **PASSED**.
8. Explainability pipeline with storage and database persistence: **PASSED**.
