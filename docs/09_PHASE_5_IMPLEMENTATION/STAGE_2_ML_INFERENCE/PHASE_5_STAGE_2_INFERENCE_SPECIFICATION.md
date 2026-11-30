# PHASE 5 — STAGE 2: INFERENCE SPECIFICATION
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Service Layer:** `backend/ml/`  
**Status:** SPECIFICATION APPROVED & IMPLEMENTED  

---

## 1. Model Definition

The application inference service invokes the frozen **`MedViTV2Adaptive`** neural network architecture ([`ml_core.models.medvitv2_adaptive.MedViTV2Adaptive`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/ml_core/models/medvitv2_adaptive.py)).

### Structural Architecture Summary
- **Input Channels:** 3 (RGB standard / 3-channel duplicate grayscale).
- **Spatial Resolution:** $224 \times 224$ pixels.
- **Stage Progression:** 4 hierarchical stages.
- **Stage Dimensions ($C_i$):** `(32, 64, 128, 256)`.
- **Attention Heads ($H_i$):** `(2, 2, 4, 8)`.
- **Branch Parallelism:**
  - **DiNA Local Feature Processor (LFP):** Extracts high-frequency texture and localized morphological features via Dilated Neighborhood Attention.
  - **KAN Global Feature Processor (GFP):** Extracts broad topological context and global dependencies using Kolmogorov-Arnold Networks.
- **Adaptive Router:** 2-layer MLP per stage receiving concatenated $[F_{\text{local}}, F_{\text{global}}, d]$ where $d \in \mathbb{R}^{16}$ is the physical degradation embedding, producing dynamic convex weights $\alpha_i, \beta_i \in [0, 1]$ satisfying $\alpha_i + \beta_i = 1$.
- **Quality Encoder:** `PhysicalDegradationQualityEncoder` computing Laplacian variance, high-frequency energy ratio (HFER), downsampled mean/variance, and projecting into $d \in \mathbb{R}^{16}$.

---

## 2. Checkpoint Binding

The service binds checkpoints through a strict, controlled [`CheckpointRegistry`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ml/checkpoint_registry.py).

### Authoritative Application Checkpoint (Flagship)
- **Benchmark ID:** `pneumoniamnist`
- **Model Target:** MedViTV2Adaptive (Flagship Pneumonia Detection)
- **Relative Path:** `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth`
- **File Size:** $24,534,443$ bytes ($\approx 23.40\text{ MB}$)
- **Cryptographic SHA-256:** `3666b419d5c8213af1ed3dacc3dfd875675a2274a95d62d3348ba0dc560ece62`
- **Number of Classes:** 2 (`["Normal", "Pneumonia"]`)
- **Task Type:** Binary Classification (Softmax activated)

### Supported Multi-Benchmark Checkpoint Registry
| Benchmark ID | Path | SHA-256 Digest | Classes | Task Type |
| :--- | :--- | :--- | :--- | :--- |
| `pneumoniamnist` | `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` | `3666b419...ece62` | 2 | Binary |
| `dermamnist` | `checkpoints/medvitv2_adaptive_dermamnist_best.pth` | `422eff0c...813e3` | 7 | Multiclass |
| `chestmnist` | `checkpoints/phase2b/chestmnist/medvitv2_adaptive_chestmnist_best.pth` | `4e258ea9...cb1cf3` | 14 | Multilabel |
| `retinamnist` | `checkpoints/phase2b/retinamnist/medvitv2_adaptive_retinamnist_best.pth` | `c8d081eb...26845` | 5 | Multiclass |
| `pathmnist` | `checkpoints/phase2b/pathmnist/medvitv2_adaptive_pathmnist_best.pth` | `65fa50ed...13cc3` | 9 | Multiclass |
| `canine_veterinary` | `checkpoints/veterinary/medvitv2_adaptive_canine_best.pth` | `6e98ba5e...5b9315` | 3 | Multiclass |

---

## 3. Model Versioning & Provenance

Every inference execution generates full provenance metadata embedded directly in the output schema:
```json
{
  "model_name": "MedViTV2Adaptive",
  "model_version": "2.0.0-frozen",
  "benchmark_id": "pneumoniamnist",
  "checkpoint_sha256": "3666b419d5c8213af1ed3dacc3dfd875675a2274a95d62d3348ba0dc560ece62"
}
```
No inference result can be created without explicit binding to the verified checkpoint hash.

---

## 4. Input Contract

The input to [`InferenceService.predict()`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ml/inference_service.py) must be encapsulated in an `InferenceInput` typed dataclass:

```python
@dataclass
class InferenceInput:
    tensor: torch.Tensor
    benchmark_id: str = "pneumoniamnist"
    metadata: Optional[Dict[str, Any]] = None
```

### Tensor Invariant Rules
- **Data Type:** `torch.float32`.
- **Dimensions:** Strict 4D tensor with shape `(1, 3, 224, 224)`.
- **Batch Size:** Exactly $1$ for real-time single-image medical inference.
- **Channel Ordering:** `(B, C, H, W)` where $C=3$.
- **Clinical/Patient Data:** Strictly forbidden in `tensor`. Only pure visual features and degradation signatures are processed by the network.

---

## 5. Preprocessing Contract

The tensor must be pre-transformed according to research standards (to be supplied by Stage 3 Ingestion):
- **Image Resizing:** Bilinear interpolation to $224 \times 224$ pixels.
- **Channel Standardization:** Single-channel grayscale images replicated to 3 channels: $[I, I, I]$.
- **Pixel Value Normalization:** ImageNet mean and standard deviation:
  $$\mu = [0.485, 0.456, 0.406], \quad \sigma = [0.229, 0.224, 0.225]$$
  $$I_{\text{normalized}} = \frac{I_{\text{scaled}} - \mu}{\sigma}, \quad \text{where } I_{\text{scaled}} \in [0.0, 1.0]$$

---

## 6. Device Management

- **Default Execution Device:** `cpu` (ensures 100% deterministic local-first execution across any client workstation).
- **Hardware Acceleration:** Configurable via environment variable `MEDVIT_DEVICE=cuda` if an NVIDIA GPU is present.
- **Safety Enforcement:** The service handles seamless device transfer (`tensor.to(device)`) and ensures output tensors are detached and converted back to host memory (`.cpu().numpy()`).

---

## 7. Output Contract & Result Schema

The inference service returns an immutable, strongly-typed [`InferenceResult`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/ml/schemas.py) object:

```python
@dataclass
class InferenceResult:
    # Model & Provenance
    model_name: str
    model_version: str
    benchmark_id: str
    checkpoint_sha256: str
    device: str
    execution_time_ms: float
    
    # Diagnostic Output
    predicted_class_idx: int
    predicted_class_label: str
    confidence: float
    probabilities: List[float]
    logits: List[float]
    class_labels: List[str]
    task_type: str
    
    # Routing Telemetry
    routing: List[StageRoutingTelemetry]
    
    # Image Quality Telemetry
    quality: PhysicalQualityTelemetry
```

---

## 8. Routing Telemetry Design

Dynamic branch routing weights are reported per stage in `routing`:
```python
@dataclass
class StageRoutingTelemetry:
    stage_idx: int
    local_weight_alpha: float   # DiNA Local contribution
    global_weight_beta: float  # KAN Global contribution
```

### Mathematical Invariants
- $\alpha_i \in [0.0, 1.0]$
- $\beta_i \in [0.0, 1.0]$
- $|\alpha_i + \beta_i - 1.0| < 10^{-5}$ (Strict convex combination simplex)

---

## 9. Quality Telemetry Design

Physical degradation parameters extracted by the frozen quality encoder are reported in `quality`:
```python
@dataclass
class PhysicalQualityTelemetry:
    laplacian_variance: float       # Sharpness metric
    hfer: float                     # High-Frequency Energy Ratio
    degradation_embedding_norm: float # L2 Norm ||d||_2
```
*Note:* Raw embedding vector $d \in \mathbb{R}^{16}$ is maintained internally for routing and feature attribution, but physical metrics are exposed for medical telemetry.

---

## 10. Error Model

The service defines explicit, typed exception classes inheriting from `MedViTInferenceException`:
- `CheckpointNotFoundException`: Raised when checkpoint `.pth` file is missing from disk.
- `CheckpointHashMismatchException`: Raised when SHA-256 cryptographic digest does not match the authoritative registry.
- `ModelNotLoadedException`: Raised when an inference call is made before model weights are bound.
- `InvalidInputShapeException`: Raised if tensor spatial dimensions or batch size differ from `(1, 3, 224, 224)`.
- `InvalidDtypeException`: Raised if tensor dtype is not `torch.float32`.
- `InferenceExecutionException`: Raised on unexpected PyTorch runtime failure.

---

## 11. Checkpoint Validation Architecture

Checkpoint loading follows a 4-step security pipeline:
1. **File System Resolution:** Resolve path from closed registry (no arbitrary external paths allowed).
2. **Cryptographic Verification:** Compute SHA-256 hash in 64 KB chunks and compare against expected hash.
3. **Strict State Dict Loading:** Instantiate `MedViTV2Adaptive(num_classes=N, dims=..., heads=...)` and load weights with `strict=True`.
4. **Evaluation Mode Enforcement:** Set `model.eval()` and disable parameter gradients (`requires_grad_(False)`).

---

## 12. Performance Expectations

Based on validation benchmarks on CPU:
- **Model Load & Verification:** $< 300\text{ ms}$ (Executed once at startup).
- **Single Image Inference Latency:** $104.16\text{ ms}$ (Average on CPU).
- **Throughput:** $\sim 9.6\text{ images/second}$ on standard multicore CPU.
- **Memory Footprint:** $\approx 95\text{ MB}$ RAM.

---

## 13. Grad-CAM Interface Readiness (Stage 4 Preparation)

The `InferenceService` sets up seamless compatibility with Stage 4 Grad-CAM:
1. Model forward executes with `return_intermediates=True`, preserving reference dictionary `inter` containing stage activations $F_1, F_2, F_3, F_4$.
2. Model parameters remain immutable, allowing PyTorch forward/backward hooks to attach cleanly to DiNA and KAN branch outputs in Stage 4 without model refactoring.

---

## 14. Future API Integration Boundary (Stage 5 Preparation)

When FastAPI endpoints are implemented in Stage 5:
- The `InferenceService` will be registered as a FastAPI singleton dependency via `app.state.inference_service`.
- Ingestion services (Stage 3) will provide the preprocessed `InferenceInput` tensor.
- API endpoints will serialize `InferenceResult` directly into response JSON schemas and database entities (`predictions`, `routing_telemetry`, `quality_metrics`).
