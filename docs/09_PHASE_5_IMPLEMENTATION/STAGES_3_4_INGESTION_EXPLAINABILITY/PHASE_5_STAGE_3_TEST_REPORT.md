# PHASE 5 — STAGE 3: TEST REPORT
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Test Suite:** [`tests/test_stage3_ingestion.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/tests/test_stage3_ingestion.py)  
**Status:** **15 / 15 TESTS PASSED (100% SUCCESS)**  

---

## 1. Test Suite Summary

The Stage 3 test suite thoroughly verifies file security validation, raster decoding, DICOM windowing/polarity handling, NIfTI volumetric slice extraction, canonical ImageNet normalization, and database record persistence.

```
================================== STAGE 3 RESULTS ==================================
File: tests/test_stage3_ingestion.py
Total Items: 15
Passed: 15 (100%)
Failed: 0
Execution Time: ~4.5 seconds
======================================================================================
```

---

## 2. Test Execution Breakdown

| # | Test Name | Target Functionality | Status |
| :- | :--- | :--- | :--- |
| 1 | `test_raster_loader_png_rgb` | Validates standard PNG RGB loading, dimensions, and channel ordering. | **PASSED** |
| 2 | `test_raster_loader_png_grayscale` | Verifies 1-channel grayscale expansion to 3-channel identical RGB. | **PASSED** |
| 3 | `test_raster_loader_rgba_transparency_handling` | Confirms alpha-channel compositing to solid white background. | **PASSED** |
| 4 | `test_raster_loader_jpeg_and_tiff` | Validates JPEG and TIFF high-resolution decoding. | **PASSED** |
| 5 | `test_dicom_loader_monochrome2_with_windowing` | Validates DICOM `MONOCHROME2` with `WindowCenter`/`WindowWidth` rescaling. | **PASSED** |
| 6 | `test_dicom_loader_monochrome1_inversion` | Confirms `MONOCHROME1` polarity inversion so anatomical bone is white. | **PASSED** |
| 7 | `test_dicom_loader_rejects_missing_pixels` | Confirms `InvalidDicomException` is raised if `PixelData` is absent. | **PASSED** |
| 8 | `test_nifti_loader_middle_slice` | Verifies central axial slice index calculation $S_{\text{mid}} = \lfloor N_z / 2 \rfloor$. | **PASSED** |
| 9 | `test_nifti_loader_max_variance_slice` | Verifies slice selection with maximal spatial intensity variance. | **PASSED** |
| 10 | `test_canonical_preprocessor_output_contract` | Verifies $224 \times 224$ tensor shape, float32, and ImageNet standardization. | **PASSED** |
| 11 | `test_security_oversized_file_rejection` | Confirms `OversizedFileException` when file exceeds size threshold. | **PASSED** |
| 12 | `test_security_empty_file_rejection` | Confirms `CorruptedImageException` on 0-byte upload streams. | **PASSED** |
| 13 | `test_security_unsupported_format_rejection` | Confirms `UnsupportedFileFormatException` on unrecognized file signatures. | **PASSED** |
| 14 | `test_ingestion_pipeline_end_to_end` | Validates complete ingestion lifecycle with `StorageManager` persistence. | **PASSED** |
| 15 | `test_ingestion_pipeline_db_persistence` | Verifies SQLAlchemy `Upload` entity creation linked to `Case`. | **PASSED** |

---

## 3. Preprocessing Numerical Precision Verification

- **Spatial Resolution:** Exactly $224 \times 224$ pixels across all formats.
- **Normalization Invariant:**
  - Standardized mean: $\mu \approx 0.0 \pm 0.5$ (ImageNet distribution).
  - Standardized std: $\sigma \approx 1.0 \pm 0.5$.
- **Tensor Contract:** $100\%$ compliance with `backend.ml.preprocessing_contract.validate_input_tensor`.
