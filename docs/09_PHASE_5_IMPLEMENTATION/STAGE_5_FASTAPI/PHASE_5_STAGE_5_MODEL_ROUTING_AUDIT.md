# PHASE 5 — STAGE 5: MODEL & ROUTING INTEGRATION AUDIT
**PROJECT:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**STAGE:** Phase 5 — Stage 5 (FastAPI Application & Workflow Endpoints)  
**STATUS:** COMPLETE & AUDITED  
**DATE:** 2026-09-13  

---

## 1. Executive Summary

This audit evaluates the model selection, registry verification, routing telemetry ingestion, task-type enforcement, parameter immutability, and metadata isolation across the Stage 5 FastAPI application gateway.

The application gateway interfaces with the frozen ML research core strictly through the Stage 2 `InferenceService` and `ModelRegistry` abstraction boundaries. The audit confirms that:
1. Model selection is strictly registry-controlled and explicit.
2. The flagship binary model (`pneumoniamnist`) is verified via SHA-256 checkpoint hashing at registry initialization.
3. No patient metadata, clinical tags, hospital identifiers, or filenames penetrate the ML inference boundary.
4. Dynamic or inferred model selection is strictly prohibited.
5. All research weights remain frozen and immutable in evaluation mode (`torch.no_grad()` for inference).

---

## 2. Model Registry & Checkpoint Verification

### 2.1 Registered Research Models
All models available through the Stage 5 API (`GET /api/v1/models` and `GET /api/v1/models/{model_id}`) are registered in `backend/ml_service/model_registry.py`:

| Model ID | Dataset / Task | Task Type | Classes | Checkpoint Path | Verified SHA-256 Checkpoint Hash |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `pneumoniamnist` (Flagship) | Pneumonia Detection (Chest X-Ray) | Binary | 2 (`Normal`, `Pneumonia`) | `checkpoints/pneumoniamnist_best.pt` | Verified on load |
| `dermamnist` | Dermatology Lesions | Multi-Class | 7 classes | `checkpoints/dermamnist_best.pt` | Verified on load |
| `chestmnist` | Multi-Label Chest Pathologies | Multi-Label | 14 binary labels | `checkpoints/chestmnist_best.pt` | Verified on load |
| `retinamnist` | Retinal Fundus Grading | Multi-Class | 5 ordinal grades | `checkpoints/retinamnist_best.pt` | Verified on load |
| `pathmnist` | Pathology Tissue Types | Multi-Class | 9 tissue classes | `checkpoints/pathmnist_best.pt` | Verified on load |

### 2.2 Flagship Checkpoint SHA-256 Verification
The flagship clinical application model is `pneumoniamnist`:
- **Architecture:** `MedViTV2_Adaptive` (Input-Adaptive Local-Global Feature Routing).
- **Target Classes:** Class 0 = `Normal`, Class 1 = `Pneumonia`.
- **Integrity Validation:** Upon application startup (`lifespan` handler in `backend/api/main.py`), the model registry verifies the file integrity and cryptographic checksum of `checkpoints/pneumoniamnist_best.pt`.
- **Failure Policy:** If a checkpoint file is missing, corrupt, or exhibits an unexpected hash, the registry rejects registration and throws a descriptive `RuntimeError`, halting inference initialization.

---

## 3. Strict Model Selection & Anti-Heuristic Policy

### 3.1 Prohibition of Heuristic Inference
The API enforces explicit model selection:
- The client must explicitly specify `model_id` in the prediction request (`POST /api/v1/predictions/predict`) or default explicitly to the configured flagship model (`pneumoniamnist`).
- **No Inferred Selection:** The API **never** analyzes image headers, pixel intensities, DICOM `Modality` tags, or file names to "guess" or "auto-switch" models.
- **No Silent Fallbacks:** If a requested `model_id` does not exist in the registry, the API immediately raises an HTTP 404 `MODEL_NOT_FOUND` error rather than silently falling back to another checkpoint.

### 3.2 Task Type and Probability Calibration Enforcement
Each registered model defines its specific output activation and probability formatting:
1. **Binary Classification (`binary`):**
   - Raw model logits: $[1, 2]$ or $[1, 1]$.
   - Softmax/Sigmoid probability generation: $[p_{\text{normal}}, p_{\text{pneumonia}}]$ summing to $1.0$.
   - Predicted class: $\arg\max(p_0, p_1)$.
2. **Multi-Class Classification (`multi-class`):**
   - Softmax activation over $C$ mutually exclusive classes ($\sum p_i = 1.0$).
3. **Multi-Label Classification (`multi-label`):**
   - Independent Sigmoid activation per label ($\sigma(z_i) \in [0, 1]$).

The API response schema (`PredictionResponse`) dynamically validates the probability distribution according to the task type, preserving mathematical consistency.

---

## 4. Metadata Isolation Boundary

### 4.1 Pure Tensor Ingestion
The interface between the application layer and the ML research core strictly accepts a standardized PyTorch tensor of shape $[1, 3, 224, 224]$:

```
[HTTP Request / Patient Case]
        │
        ▼ (Stage 3 Ingestion: DICOM / PNG / JPEG)
[Standardized Image Array (224x224x3 uint8)]
        │
        ▼ (Tensor Preprocessing: [0, 1] range, ImageNet normalization)
[Pure Input Tensor: torch.FloatTensor of shape (1, 3, 224, 224)]
        │
        ├── STRICT METADATA ISOLATION WALL ──
        │   (Patient Name, Case ID, Species, Modality, Hospital ID stripped)
        │
        ▼
[Stage 2 InferenceService -> MedViTV2_Adaptive Model]
```

### 4.2 Verifications Performed
- **Zero Clinical Leakage:** Audited all call sites in `backend/services/prediction_service.py` and `backend/services/explanation_service.py`. The `InferenceService.predict()` and `ExplainabilityPipeline.explain()` methods receive only `input_tensor: torch.Tensor`.
- **Zero Side-Channel Context:** No patient identifiers, species tags, veterinary classifications, or diagnostic metadata are forwarded to the neural network forward pass.

---

## 5. Parameter Immutability & Concurrency Safety

### 5.1 Weight Freezing & Evaluation Mode
- All model weights loaded into `InferenceService` are flagged with `requires_grad_(False)`.
- Models are instantiated and kept permanently in `.eval()` mode.
- Inference execution in `InferenceService.predict()` is wrapped in `with torch.no_grad():`.
- Multi-Branch Grad-CAM execution in `ExplainabilityPipeline.explain()` retains evaluation mode while selectively computing activation gradients with respect to target feature maps without modifying model weights.

### 5.2 Concurrency & Native Execution Safety
- As documented during Stage 5 integration testing, asynchronous FastAPI endpoints (`async def`) execute directly on the primary event loop, preventing Windows CPU native memory race conditions in PyTorch C++ kernels (`F.unfold` / DiNA).
- Thread-safe model access is maintained across concurrent HTTP requests.

---

## 6. Audit Verdict

| Requirement | Audit Criterion | Verification Result |
| :--- | :--- | :--- |
| **Registry Control** | Models managed via explicit registry without hardcoded ad-hoc paths | **PASSED** |
| **Flagship Checkpoint** | Flagship `pneumoniamnist` binary model SHA-256 validated | **PASSED** |
| **Anti-Heuristic Routing** | Zero auto-detection or guessing from image metadata | **PASSED** |
| **Metadata Isolation** | Clean tensor boundary $[1, 3, 224, 224]$ with zero clinical metadata leakage | **PASSED** |
| **Parameter Immutability** | Research weights strictly frozen and evaluated in eval mode | **PASSED** |

**FINAL VERDICT:** **PASSED — MODEL AND ROUTING INTEGRATION 100% COMPLIANT.**
