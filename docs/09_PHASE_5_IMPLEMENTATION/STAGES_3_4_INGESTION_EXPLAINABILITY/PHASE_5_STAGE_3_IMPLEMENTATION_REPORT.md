# PHASE 5 — STAGE 3: IMPLEMENTATION REPORT
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Implementation Package:** `backend/ingestion/`  
**Current Stage:** Phase 5 — Stage 3 (Medical Image Ingestion & Preprocessing Pipeline)  
**Status:** IMPLEMENTATION COMPLETE & VERIFIED  

---

## 1. Executive Summary

Stage 3 establishes the application-side medical image ingestion foundation, decoupling file format complexity, security validation, and clinical metadata parsing from the downstream frozen ML model. 

The implementation supports standard 2D rasters (PNG, JPEG, TIFF), 2D DICOM with Hounsfield windowing, and 3D NIfTI volumetric slice extraction, transforming any valid medical input into the canonical `(1, 3, 224, 224)` `torch.float32` tensor with ImageNet normalization required by Stage 2.

---

## 2. Ingestion Architecture

```
Raw File Upload (Bytes / Path)
       │
       ▼
[FileSecurityValidator] ──► Magic Byte Signature Check (DICOM, NIfTI, PNG, JPEG, TIFF)
       │                 ──► Size Validation (<= 50 MB)
       │                 ──► Path Traversal Sanitization
       ▼
[Format Dispatcher]
       ├─► [RasterImageLoader]: Alpha Stripping, Grayscale Standardize [H, W, 3] uint8
       ├─► [DicomImageLoader]: Rescale Slope/Intercept, Windowing, Polarity Invert
       └─► [NiftiImageLoader]: 3D Axial Slicing (Middle / Max Variance), Normalization
       │
       ▼
[CanonicalImagePreprocessor]
       ├─► Bilinear Interpolation to 224 x 224
       ├─► Raw Tensor [1, 3, 224, 224] in [0.0, 1.0] (QualityEncoder & Vis)
       ├─► ImageNet Normalization (mu=[0.485, 0.456, 0.406], sigma=[0.229, 0.224, 0.225])
       └─► Contract Validation via validate_input_tensor()
       │
       ▼
[IngestionPipeline Coordinator]
       ├─► (Optional) StorageManager: Save original file to storage/uploads/{uuid}.{ext}
       ├─► (Optional) Database: Create Upload record linked to Case
       └─► Return IngestionResult containing InferenceInput
```

---

## 3. Implemented Components

1. **[`backend/ingestion/exceptions.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/exceptions.py):** Domain exception hierarchy (`UnsupportedFileFormatException`, `CorruptedImageException`, `InvalidDicomException`, `InvalidNiftiException`, `OversizedFileException`, `SecurityViolationException`, `PreprocessingContractException`).
2. **[`backend/ingestion/security.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/security.py):** `FileSecurityValidator` enforcing magic byte verification, 50MB upload limits, empty buffer rejection, SHA-256 calculation, and UUID filename generation.
3. **[`backend/ingestion/raster_loader.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/raster_loader.py):** `RasterImageLoader` safely decoding PNG, JPEG, and TIFF formats, converting 1-channel grayscale or RGBA transparency to standard `[H, W, 3]` uint8 RGB.
4. **[`backend/ingestion/dicom_loader.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/dicom_loader.py):** `DicomImageLoader` parsing DICOM pixel data via `pydicom`, applying Rescale Slope/Intercept, Window Center/Width clipping, `MONOCHROME1` polarity inversion, and isolating technical metadata without PHI.
5. **[`backend/ingestion/nifti_loader.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/nifti_loader.py):** `NiftiImageLoader` extracting axial 2D representations from 3D/4D `.nii` / `.nii.gz` volumes using `"middle"` or `"max_variance"` anatomical detail heuristics.
6. **[`backend/ingestion/preprocessor.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/preprocessor.py):** `CanonicalImagePreprocessor` generating $224 \times 224$ tensors with ImageNet stats, returning structured `PreprocessedImage` with validated `InferenceInput`.
7. **[`backend/ingestion/pipeline.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/pipeline.py):** `IngestionPipeline` orchestrating security, loading, standardization, Stage 1 storage saving, and database record creation.
8. **[`backend/ingestion/file_parsers.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/file_parsers.py):** Refactored adapter maintaining 100% backward compatibility for legacy callers.

---

## 4. Integration with Stage 1 Storage & Database

- **Storage Integration:** When `persist_to_storage=True`, incoming files are saved under `storage/uploads/` via `StorageManager.save_file()`. Secure UUID filenames prevent directory escape or collision.
- **Database Integration:** When `persist_to_db=True`, an `Upload` record is persisted with `sha256_hash`, `mime_type`, `file_size_bytes`, `is_dicom`, and `dicom_metadata_json`.

---

## 5. Testing & Verification

Stage 3 functionality is covered by 15 dedicated automated tests in [`tests/test_stage3_ingestion.py`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/tests/test_stage3_ingestion.py):
- Raster loading across PNG RGB, grayscale, RGBA transparency, JPEG, and TIFF: **PASSED**.
- DICOM parsing with `MONOCHROME2` windowing, `MONOCHROME1` inversion, and missing pixel error detection: **PASSED**.
- NIfTI 3D volume slicing with middle and max-variance selection: **PASSED**.
- Security guards for oversized streams, empty files, and malicious extensions: **PASSED**.
- End-to-end ingestion pipeline with Stage 1 storage and database persistence: **PASSED**.
