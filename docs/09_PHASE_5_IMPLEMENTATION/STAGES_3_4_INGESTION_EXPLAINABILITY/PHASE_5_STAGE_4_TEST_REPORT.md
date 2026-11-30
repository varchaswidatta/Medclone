# PHASE 5 — STAGE 4: TEST REPORT
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Test Suite:** [`tests/test_stage4_explainability.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/tests/test_stage4_explainability.py)  
**Status:** **8 / 8 TESTS PASSED (100% SUCCESS)**  

---

## 1. Test Suite Summary

The Stage 4 test suite verifies Multi-Branch Grad-CAM mathematical formulation, class-conditioned targeting, multilabel support, Quad-CAM composite figure rendering, gradient teardown, parameter immutability, and database linkage.

```
================================== STAGE 4 RESULTS ==================================
File: tests/test_stage4_explainability.py
Total Items: 8
Passed: 8 (100%)
Failed: 0
Execution Time: ~4.2 seconds
======================================================================================
```

---

## 2. Test Execution Breakdown

| # | Test Name | Validation Purpose | Status |
| :- | :--- | :--- | :--- |
| 1 | `test_gradcam_service_three_branches_output` | Verifies `cam_local`, `cam_global`, `cam_fused` are $(224, 224)$ in $[0.0, 1.0]$. | **PASSED** |
| 2 | `test_gradcam_explicit_target_class` | Verifies targeting specific class indices (0: Normal, 1: Pneumonia). | **PASSED** |
| 3 | `test_gradcam_invalid_target_class_rejection` | Rejects out-of-bounds target class with `TargetClassInvalidException`. | **PASSED** |
| 4 | `test_gradcam_multilabel_chestmnist` | Verifies class activation map on multilabel benchmark (Cardiomegaly). | **PASSED** |
| 5 | `test_gradcam_model_weight_immutability` | Proves parameter hashes before and after 5 consecutive CAM runs are identical. | **PASSED** |
| 6 | `test_gradcam_gradient_teardown_and_eval_preservation` | Confirms all parameter gradients are cleared and `model.eval()` is preserved. | **PASSED** |
| 7 | `test_quad_cam_generator_composite_rendering` | Verifies individual branch overlays and high-resolution 2x2 composite rendering. | **PASSED** |
| 8 | `test_explainability_pipeline_storage_and_database` | Validates saving artifacts to `storage/explanations/` and creating `Explanation` DB entity. | **PASSED** |

---

## 3. Visual Quality & Spatial Alignment Audit

- **Heatmap Spatial Alignment:** Bilinear interpolation guarantees $100\%$ pixel alignment with the underlying $224 \times 224$ source radiograph.
- **Finite Value Verification:** Maximum NaN/Inf count $= 0$.
- **Colormap Overlay Quality:** High contrast alpha blending allows clear visualization of pathological lesion boundaries without obscuring anatomical bone/tissue structures.
