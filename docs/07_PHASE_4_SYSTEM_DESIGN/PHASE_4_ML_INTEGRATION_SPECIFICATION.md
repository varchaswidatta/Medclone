# Phase 4 ML Integration & Inference Engine Specification
## Frozen MedViTV2 Model Serving & Explainability Contracts

---

## 1. Frozen ML Model Serving Principles

1. **Strict Immutability:** Checkpoint binaries (`.pth`) are loaded in read-only evaluation mode (`model.eval()`). All forward calls execute within `torch.no_grad()` contexts (except for Grad-CAM activation backpropagation).
2. **Deterministic Preprocessing:** The application image pipeline exactly mirrors the experimental validation protocol ($224 \times 224$ bilinear interpolation, ImageNet standardization $\mu, \sigma$).
3. **No Ingress Metadata:** The model accepts only the preprocessed image tensor $\mathbf{I} \in \mathbb{R}^{1 \times 3 \times 224 \times 224}$. No species, patient, or domain metadata is passed to the network.

---

## 2. Multi-Benchmark Model Checkpoint Registry

The `InferenceService` dynamically maps requested clinical benchmarks to frozen checkpoint binaries:

| Benchmark Key | Modality | Classes | Target Checkpoint Path | Backbone Shape ($\mathbf{C}, \mathbf{H}$) |
| :--- | :--- | :---: | :--- | :--- |
| `pneumoniamnist` | Pediatric Chest X-Ray | 2 | `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` | $\mathbf{C}=(32, 64, 128, 256), \mathbf{H}=(2, 2, 4, 8)$ |
| `dermamnist` | Skin Lesion Dermatoscopy | 7 | `checkpoints/medvitv2_adaptive_dermamnist_best.pth` | $\mathbf{C}=(32, 64, 128, 256), \mathbf{H}=(2, 2, 4, 8)$ |
| `chestmnist` | Adult Thoracic Radiography | 14 | `checkpoints/phase2b/chestmnist/medvitv2_adaptive_chestmnist_best.pth` | $\mathbf{C}=(32, 64, 128, 256), \mathbf{H}=(2, 2, 4, 8)$ |
| `retinamnist` | Retinal Fundus Imaging | 5 | `checkpoints/phase2b/retinamnist/medvitv2_adaptive_retinamnist_best.pth` | $\mathbf{C}=(32, 64, 128, 256), \mathbf{H}=(2, 2, 4, 8)$ |
| `pathmnist` | Colorectal Histopathology | 9 | `checkpoints/phase2b/pathmnist/medvitv2_adaptive_pathmnist_best.pth` | $\mathbf{C}=(32, 64, 128, 256), \mathbf{H}=(2, 2, 4, 8)$ |
| `canine_thoracic_xray` | Veterinary Cardiology Radiography | 3 | `checkpoints/veterinary/medvitv2_adaptive_canine_best.pth` | $\mathbf{C}=(32, 64, 128, 256), \mathbf{H}=(2, 2, 4, 8)$ |

---

## 3. Inference Service Python Interface Specification

```python
class MedViTInferenceService:
    """
    Isolated inference wrapper around the frozen MedViTV2 Adaptive Core.
    """
    def __init__(self, device: str = "cpu"):
        self.device = device
        self._loaded_models = {}

    def load_model(self, benchmark_name: str) -> MedViTV2Adaptive:
        """Loads and caches the frozen PyTorch model for the requested benchmark."""
        if benchmark_name not in self._loaded_models:
            config = BENCHMARK_REGISTRY[benchmark_name]
            model = MedViTV2Adaptive(
                num_classes=config["num_classes"],
                dims=config["dims"],
                heads=config["heads"],
                d_deg=16
            ).to(self.device)
            
            checkpoint = torch.load(config["checkpoint_path"], map_location=self.device)
            model.load_state_dict(checkpoint["model_state_dict"])
            model.eval()
            self._loaded_models[benchmark_name] = model
            
        return self._loaded_models[benchmark_name]

    def predict(self, image_tensor: torch.Tensor, benchmark_name: str) -> dict:
        """
        Executes forward inference, telemetry extraction, and probability calibration.
        """
        model = self.load_model(benchmark_name)
        
        with torch.no_grad():
            out = model(image_tensor.to(self.device), return_intermediates=True)
            
            logits = out["logits"]
            probs = F.softmax(logits, dim=-1)[0].cpu().numpy()
            predicted_class = int(np.argmax(probs))
            routing_weights = out["routing_weights"][0].cpu().numpy() # [4, 2]
            d_vec = out["degradation_embedding"][0].cpu().numpy()     # [16]
            deg_metrics = out["degradation_metrics"]
            
        return {
            "predicted_class": predicted_class,
            "confidence": float(probs[predicted_class]),
            "probabilities": probs.tolist(),
            "routing_weights": routing_weights.tolist(),
            "degradation_vector": d_vec.tolist(),
            "degradation_metrics": deg_metrics
        }
```

---

## 4. Multi-Branch Grad-CAM Engine Contract

```python
class MultiBranchGradCAMService:
    """
    Computes isolated Local (DiNA), Global (KAN), and Adaptive (Fused) CAM heatmaps.
    """
    def __init__(self, inference_service: MedViTInferenceService):
        self.inference_service = inference_service

    def generate_cams(
        self,
        image_tensor: torch.Tensor,
        benchmark_name: str,
        target_class: int
    ) -> dict:
        model = self.inference_service.load_model(benchmark_name)
        gradcam = MultiBranchGradCAM(model=model, target_stage_idx=-1)
        
        cam_dict = gradcam.compute_cam(image_tensor, target_class=target_class)
        
        # Returns numpy arrays in [0, 1] for visual rendering
        return {
            "cam_local": cam_dict["cam_local"],   # [H, W] float32
            "cam_global": cam_dict["cam_global"], # [H, W] float32
            "cam_fused": cam_dict["cam_fused"]    # [H, W] float32
        }
```

---

## 5. Model Versioning & Traceability Guarantee

Every stored diagnosis record in the database contains:
- `model_version`: `'MedViTV2-Adaptive-v2.1'`
- `checkpoint_hash`: SHA256 cryptographic hash of the `.pth` binary file.
- `benchmark_identifier`: Exact dataset key evaluated.
- `inference_timestamp`: UTC timestamp of analysis execution.
This guarantees 100% audit reproducibility across clinical report generations.
