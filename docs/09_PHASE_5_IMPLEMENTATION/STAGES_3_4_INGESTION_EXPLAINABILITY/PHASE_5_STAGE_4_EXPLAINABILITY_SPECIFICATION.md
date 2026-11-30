# PHASE 5 — STAGE 4: EXPLAINABILITY & MULTI-BRANCH GRAD-CAM SPECIFICATION
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Service Layer:** `backend/explainability/`  
**Status:** SPECIFICATION APPROVED & IMPLEMENTED  

---

## 1. Objective & Scope

The Explainability Pipeline provides clinical practitioners with fine-grained visual attribution explaining how `MedViTV2Adaptive` makes diagnostic decisions. It computes isolated class activation maps across the network's dual feature extraction branches (Local DiNA vs Global KAN/E-MHSA) and its adaptive fused representation, rendering a composite 2x2 Quad-CAM visual artifact.

---

## 2. Multi-Branch Attribution Architecture

In `MedViTV2Adaptive`, each hierarchical stage $i \in \{1, 2, 3, 4\}$ processes features through two parallel pathways:
1. **Local Feature Processor (DiNA):** Computes Dilated Neighborhood Attention $F_L \in \mathbb{R}^{H_i \times W_i \times C_i}$.
2. **Global Feature Processor (KAN / E-MHSA):** Computes Kolmogorov-Arnold Network global projections $F_G \in \mathbb{R}^{H_i \times W_i \times C_i}$.
3. **Adaptive Router Fused Map:** Computes convex combination conditioned on degradation embedding $d$:
   $$F_{\text{adaptive}} = \alpha_i F_L + \beta_i F_G, \quad \text{where } \alpha_i + \beta_i = 1$$

---

## 3. Mathematical Formulation of Multi-Branch Grad-CAM

For target class $c$ with output score $y_c = z_c$ (raw logit), the gradient w.r.t. activation map $A^k$ of branch $B \in \{\text{Local}, \text{Global}, \text{Adaptive}\}$ in stage 4 is:
$$g^k = \frac{\partial y_c}{\partial A^k}$$

Importance weights $\omega_k^c$ are computed via Global Average Pooling:
$$\omega_k^c = \frac{1}{H \times W} \sum_{u=1}^H \sum_{v=1}^W g_{u,v}^k$$

The resulting branch activation map is:
$$L_{\text{Grad-CAM}}^B = \operatorname{ReLU}\left( \sum_k \omega_k^c A^k \right)$$

The map is upsampled to input resolution $(224, 224)$ via bilinear interpolation and min-max normalized to $[0.0, 1.0]$.

---

## 4. Class-Conditioned Targeting Contract

- **Binary / Multiclass Tasks:** Defaults to the predicted class $c^* = \arg\max_k P(y=k \mid x)$. If an explicit target class is requested, $c \in \{0, \dots, N-1\}$ is validated and targeted.
- **Multilabel Tasks (ChestMNIST):** An explicit binary label index $l \in \{0, \dots, 13\}$ is targeted, allowing clinicians to independently inspect evidence for Cardiomegaly, Effusion, Atelectasis, etc.
- **Error Handling:** Out-of-bounds class indices raise `TargetClassInvalidException`.

---

## 5. Model Safety & Gradient Isolation Contract

1. **Non-Destructive Gradient Context:** Gradients are enabled strictly during backward propagation using `with torch.enable_grad():`.
2. **Zero Optimizer / Zero Training:** No optimizer step or loss backward pass is executed.
3. **Immediate Teardown:** Upon completion, `model.zero_grad(set_to_none=True)` is called in a `finally` block, ensuring no residual gradient computation graphs remain in host or GPU memory.
4. **Parameter Immutability Guarantee:** Model weights and biases before and after Grad-CAM execution remain 100% bit-for-bit identical ($\Delta = 0$).

---

## 6. Quad-CAM Composite Layout & Artifact Generator

The [`QuadCAMGenerator`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/explainability/quad_cam_generator.py) produces a standard $2 \times 2$ grid:

```
┌───────────────────────────────────────┬───────────────────────────────────────┐
│ Panel (0, 0):                         │ Panel (0, 1):                         │
│ 1. Original Input Image               │ 2. Local Pathway (DiNA)               │
│ (Un-obscured 224x224 RGB image)       │ α = 0.512 (Local Feature Weight)      │
├───────────────────────────────────────┼───────────────────────────────────────┤
│ Panel (1, 0):                         │ Panel (1, 1):                         │
│ 3. Global Pathway (KAN / E-MHSA)      │ 4. Adaptive Fused CAM (F_adaptive)    │
│ β = 0.488 (Global Feature Weight)     │ Target: Pneumonia (88.4%)             │
└───────────────────────────────────────┴───────────────────────────────────────┘
```

- **Colormaps:** Standard `"turbo"`, `"jet"`, or `"viridis"`.
- **Alpha Blending:** $\text{Overlay} = \alpha_{\text{blend}} \times \text{Heatmap} + (1 - \alpha_{\text{blend}}) \times \text{BaseImage}$ (default $\alpha_{\text{blend}} = 0.5$).
- **De-Identification:** Zero patient health identifiers (PHI) are rendered on explanation artifacts.

---

## 7. Storage & Relational Database Integration

The [`ExplainabilityPipeline`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/explainability/pipeline.py) saves individual branch maps and composite Quad-CAM PNGs to `storage/explanations/` and inserts an `Explanation` entity in the relational database linked to the originating `Prediction`.
