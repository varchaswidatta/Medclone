# PHASE 5 — STAGE 3: MEDICAL IMAGE INGESTION SPECIFICATION
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Service Layer:** `backend/ingestion/`  
**Status:** SPECIFICATION APPROVED & IMPLEMENTED  

---

## 1. Objective & Scope

The Medical Image Ingestion and Preprocessing layer provides a secure, robust, and format-agnostic pipeline for accepting clinical image data across multiple modalities (radiography, CT, MRI, dermatoscopy, histopathology) and transforming diverse raw file representations into the canonical input contract required by the frozen `MedViTV2Adaptive` neural network.

---

## 2. Supported Formats & Modalities

| Format Category | File Extensions | Modality Scope | Loader Component | Underlying Library |
| :--- | :--- | :--- | :--- | :--- |
| **Standard 2D Rasters** | `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff` | Radiography, Dermatoscopy, Microscopy | `RasterImageLoader` | Pillow (`PIL.Image`) |
| **DICOM (2D)** | `.dcm`, `.dicom` | Digital Radiography (DX/CR), CT slices | `DicomImageLoader` | `pydicom` |
| **NIfTI (3D/Volumetric)** | `.nii`, `.nii.gz` | Volumetric CT / Structural MRI | `NiftiImageLoader` | `nibabel` |

---

## 3. File Security & Validation Pipeline

Before any image decoding or decompression occurs, every incoming byte stream passes through [`FileSecurityValidator`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ingestion/security.py):

1. **Magic Byte Signature Inspection:**
   - **DICOM:** Verifies 128-byte preamble followed by `DICM` magic header at bytes 128–131.
   - **NIfTI:** Uncompressed `.nii` checked for `n+1\x00` or `ni1\x00` at byte offset 344; compressed `.nii.gz` checked for gzip signature `\x1f\x8b`.
   - **PNG:** Checked for `\x89PNG\r\n\x1a\n`.
   - **JPEG:** Checked for SOI marker `\xff\xd8\xff`.
   - **TIFF:** Checked for `II*\x00` (little-endian) or `MM\x00*` (big-endian).
2. **File Size Enforcement:** Default hard limit of $50\text{ MB}$ per file upload to eliminate denial-of-service and memory exhaustion attacks. Oversized streams immediately raise `OversizedFileException`.
3. **Empty File Detection:** Zero-byte buffers raise `CorruptedImageException`.
4. **Path Traversal & Filename Randomization:** All client-provided paths are stripped down to basename and assigned a secure UUIDv4 storage identifier.

---

## 4. Format-Specific Processing Logic

### 4.1 2D Raster Processing (`RasterImageLoader`)
- **Alpha Channel Stripping:** Transparent `RGBA` images are composited over an opaque neutral background to prevent alpha channel distortion.
- **Grayscale Standardization:** 1-channel grayscale images (`L`, `1`) are replicated across 3 identical RGB color channels: $[I, I, I]$.
- **Palette / CMYK Conversion:** Automatically mapped to RGB color space.

### 4.2 DICOM Ingestion & Windowing (`DicomImageLoader`)
- **Rescale Slope & Intercept:** Raw pixel values are converted to calibrated physical / Hounsfield Units (HU):
  $$\text{HU} = \text{PixelArray} \times \text{RescaleSlope} + \text{RescaleIntercept}$$
- **Hounsfield Windowing:** When `WindowCenter` ($C$) and `WindowWidth` ($W$) tags exist ($W > 0$):
  $$\text{Min} = C - \frac{W}{2}, \quad \text{Max} = C + \frac{W}{2}$$
  $$\text{Pixel}_{\text{norm}} = \text{clip}\left(\frac{\text{HU} - \text{Min}}{\text{Max} - \text{Min}} \times 255.0, 0, 255\right)$$
  If window tags are absent, dynamic min-max normalization is applied.
- **Photometric Polarity Correction:**
  - `MONOCHROME2`: Minimum pixel value is black (standard).
  - `MONOCHROME1`: Minimum pixel value is white; inverted via $\text{Pixel} = 255.0 - \text{Pixel}$.
- **PHI De-Identification Boundary:** All identifying tags (`PatientName`, `PatientID`, `PatientBirthDate`, `InstitutionName`) are stripped. Only non-identifying technical metadata (`Modality`, `BodyPartExamined`, `WindowCenter`, `WindowWidth`, `RescaleSlope`, `RescaleIntercept`) is preserved.

### 4.3 NIfTI Volumetric Ingestion (`NiftiImageLoader`)
- **Axial Slice Extraction:** 3D/4D volumes are reduced to representative 2D slices according to configured strategies:
  - `"middle"` (Default): Selects central axial slice $S_{\text{mid}} = \lfloor \frac{N_z}{2} \rfloor$.
  - `"max_variance"`: Computes spatial variance $\sigma^2_s$ across all slices along the $z$-axis and selects $s^* = \arg\max_s \operatorname{Var}(V_{:, :, s})$, extracting the slice containing maximal anatomical tissue structure.
  - `slice_index`: Explicit integer slice index if supplied.
- **Voxel Intensity Standardization:** Min-max normalized to $[0, 255]$ uint8 and converted to 3-channel RGB.

---

## 5. Canonical Preprocessor Contract (`CanonicalImagePreprocessor`)

All loaders yield a standardized NumPy array `img_rgb_np` of shape `[H, W, 3]` uint8. The canonical preprocessor executes the following deterministic transformations:
1. **Resizing:** Bilinear interpolation to exact spatial resolution $224 \times 224$.
2. **Raw Tensor:** Generates `tensor_raw` with shape `(1, 3, 224, 224)` in range $[0.0, 1.0]$ `torch.float32` (used for Quality Encoder analysis and input visualization).
3. **Normalized Tensor:** Normalizes `tensor_raw` using authoritative ImageNet statistics:
   $$\mu = [0.485, 0.456, 0.406], \quad \sigma = [0.229, 0.224, 0.225]$$
   $$x_{\text{norm}} = \frac{x - \mu}{\sigma}$$
4. **Contract Validation:** Enforces strict compliance with `backend.ml.preprocessing_contract.validate_input_tensor`.
5. **Typed Packaging:** Returns `PreprocessedImage` containing `img_rgb_224_np`, `img_pil`, `tensor_raw`, `tensor_normalized`, and validated `InferenceInput`.

---

## 6. High-Level Ingestion Pipeline (`IngestionPipeline`)

Orchestrates the entire lifecycle:
```
Incoming Stream (bytes, filename)
       │
       ▼
FileSecurityValidator (Magic Bytes, Size <= 50MB, Path Sanitization)
       │
       ▼
Format Dispatcher (DicomImageLoader / NiftiImageLoader / RasterImageLoader)
       │
       ▼
CanonicalImagePreprocessor (224x224, ImageNet Normalization)
       │
       ├─► (Optional) StorageManager: Save to storage/uploads/{uuid}.{ext}
       │
       ├─► (Optional) Database: Create Upload record linked to Case
       │
       └─► Returns IngestionResult ready for Stage 2 Inference
```

---

## 7. Error Handling Specification

Explicit, typed domain exceptions inheriting from `IngestionException`:
- `UnsupportedFileFormatException`: Unrecognized file signature or unsupported extension.
- `CorruptedImageException`: Zero-byte file or unparsable pixel stream.
- `InvalidDicomException`: Missing `PixelData`, corrupt tags, or invalid transfer syntax.
- `InvalidNiftiException`: 1D/invalid dimensional shape, out-of-bounds slice index.
- `OversizedFileException`: Stream exceeds $50\text{ MB}$.
- `PreprocessingContractException`: Failure to produce `(1, 3, 224, 224)` float32 tensor.
