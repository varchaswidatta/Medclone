# Chapter 3: Proposed Methodology & Final Algorithm Specification
## Input-Adaptive Local–Global Feature Routing for MedViTV2

---

## 3.1 Problem Definition & Mathematical Formulation

In clinical diagnostic imaging, pathological indicators span diverse spatial frequencies and morphological scales:
1. **High-Frequency Local Structures:** Fine tissue textures, microcalcifications, sharp lesion margins, and retinal microaneurysms require localized receptive fields with high spatial resolution.
2. **Low-Frequency Global Context:** Gross cardiomegaly, organ consolidation, global symmetry, and tissue architecture boundaries require long-range contextual attention.
3. **Acquisition Degradation:** Medical images frequently suffer from physical corruption (e.g., patient movement blur, optical defocus, sensor Poisson-Gaussian noise) that selectively attenuates high-frequency signal content.

Static hybrid architectures (such as base MedViTV2) combine local and global feature maps using a fixed linear sum:
$$\mathbf{F}_{\text{static}} = \mathbf{F}_L + \mathbf{F}_G$$
This uniform fusion treats all images, tissue types, and image quality levels identically, failing to adapt when local details are corrupt or when global context is diagnostically paramount.

**Core Research Objective:** Formulate a dynamic, input-adaptive routing mechanism that computes image-conditioned gating coefficients $\alpha^l \in (0, 1)$ and $\beta^l \in (0, 1)$ at each stage $l$, performing convex feature fusion:
$$\mathbf{F}_{\text{adaptive}}^l = \alpha^l \mathbf{F}_L^l + \beta^l \mathbf{F}_G^l, \quad \text{subject to } \alpha^l + \beta^l = 1.0$$

---

## 3.2 MedViTV2 Baseline Architecture Foundation

The baseline model is **MedViTV2**, a hierarchical hybrid vision transformer. MedViTV2 processes an input image $\mathbf{I} \in \mathbb{R}^{B \times 3 \times H \times W}$ across four hierarchical stages ($l \in \{1, 2, 3, 4\}$) with channel dimensions $\mathbf{C} = (C_1, C_2, C_3, C_4) = (32, 64, 128, 256)$ and attention heads $\mathbf{H} = (2, 2, 4, 8)$.

At each stage, the representation $\mathbf{X}^{l-1}$ is processed concurrently through:
- A **Local Branch** $\mathbf{F}_L^l$
- A **Global Branch** $\mathbf{F}_G^l$

---

## 3.3 Local Feature Branch (DiNA + LFFN)

The local branch models localized spatial interactions using Dilated Neighborhood Attention (DiNA) paired with a Local Feed-Forward Network (LFFN):

$$\mathbf{F}_L^l = \text{LFFN}^l\left(\text{DiNA}^l(\mathbf{X}^{l-1})\right) \in \mathbb{R}^{B \times C_l \times H_l \times W_l}$$

1. **Dilated Neighborhood Attention (DiNA):** Computes self-attention strictly within a localized $k \times k$ window (default $k=7$) with stage-specific dilation rates $\delta_l \in \{1, 2, 3, 4\}$. DiNA extracts fine-grained local textures without incurring global quadratic complexity.
2. **Local Feed-Forward Network (LFFN):** Employs depthwise separable $3 \times 3$ convolutions, pointwise projections, BatchNorm, and GELU activations to preserve localized structural inductive bias.

---

## 3.4 Global Feature Branch (E-MHSA/MHCA + KAN)

The global branch models long-range semantic dependencies using Efficient Multi-Head Self-Attention (E-MHSA), Multi-Head Cross-Attention (MHCA), and Kolmogorov-Arnold Network (KAN) non-linear feed-forward layers:

$$\mathbf{F}_G^l = \text{KAN-FFN}^l\left(\text{MHCA}^l(\text{E-MHSA}^l(\mathbf{X}^{l-1}))\right) \in \mathbb{R}^{B \times C_l \times H_l \times W_l}$$

1. **Efficient Multi-Head Self-Attention (E-MHSA):** Employs spatial-reduction ratios ($sr \in \{8, 4, 2, 1\}$) to downsample key and value projections, enabling global attention over full spatial dimensions.
2. **Multi-Head Cross-Attention (MHCA):** Fuses cross-stage global contextual descriptors.
3. **KAN Feed-Forward Network (KAN-FFN):** Replaces static linear weight matrices with learnable non-linear B-spline activation functions on network edges ($G=3$, spline order $k=2$), expanding the functional approximation capacity of the global representation.

---

## 3.5 Image-Derived Degradation Quality Encoder (QE)

To inform the routing gate of optical degradation and high-frequency loss without relying on human metadata, an image-derived **Degradation Quality Encoder** is evaluated directly on input $\mathbf{I}$:

$$\mathbf{d} = \text{QualityEncoder}(\mathbf{I}) \in \mathbb{R}^{B \times 16}$$

The encoder computes three complementary physical and spatial descriptors:

### 1. Differentiable Laplacian High-Frequency Variance
Measures high-frequency edge energy and spatial sharpness:
$$\mathbf{I}_{\text{gray}} = 0.2989 I_R + 0.5870 I_G + 0.1140 I_B$$
$$\nabla^2 \mathbf{I} = \mathbf{I}_{\text{gray}} * \mathbf{K}_{\text{Laplacian}}, \quad \mathbf{K}_{\text{Laplacian}} = \begin{bmatrix} 0 & 1 & 0 \\ 1 & -4 & 1 \\ 0 & 1 & 0 \end{bmatrix}$$
$$v_{\text{lap}} = \ln\left(1 + \text{Var}_{H, W}(\nabla^2 \mathbf{I})\right) \in \mathbb{R}^{B \times 1}$$

### 2. 2D FFT High-Frequency Energy Ratio (HFER)
Quantifies the proportion of spectral energy in high spatial frequencies:
$$\mathcal{F}(u, v) = \text{FFT2D}(\mathbf{I}_{\text{gray}})$$
$$e_{\text{hf}} = \frac{\sum_{r(u, v) > 0.25 r_{\max}} |\mathcal{F}(u, v)|^2}{\sum_{u, v} |\mathcal{F}(u, v)|^2 + \epsilon} \in \mathbb{R}^{B \times 1}$$

### 3. Lightweight CNN Quality Features
A 3-layer convolutional feature extractor captures localized multi-scale blur/noise spatial artifacts:
$$\mathbf{f}_{\text{cnn}} = \text{GAP}\left(\text{ConvNet}_{3\text{-layer}}(\mathbf{I})\right) \in \mathbb{R}^{B \times 32}$$

### 4. Projection to $\mathbb{R}^{16}$
$$\mathbf{d} = \text{LayerNorm}\left(\mathbf{W}_p [\mathbf{f}_{\text{cnn}} \,\|\, v_{\text{lap}} \,\|\, e_{\text{hf}}] + \mathbf{b}_p\right) \in \mathbb{R}^{B \times 16}$$

*Domain Invariance Property:* The Quality Encoder does **not** accept species labels, human/veterinary tags, domain identifiers, patient metadata, or clinical indicators. It is strictly computed from image pixels.

---

## 3.6 Adaptive Feature Router & Routing Formulation

At each stage $l \in \{1, 2, 3, 4\}$, the router receives spatial representations from both branches along with the degradation vector $\mathbf{d}$:

1. **Global Spatial Descriptors:**
   $$\mathbf{s}_L^l = \text{GAP}(\mathbf{F}_L^l) = \frac{1}{H_l W_l}\sum_{h=1}^{H_l}\sum_{w=1}^{W_l} \mathbf{F}_L^l(h, w) \in \mathbb{R}^{B \times C_l}$$
   $$\mathbf{s}_G^l = \text{GAP}(\mathbf{F}_G^l) = \frac{1}{H_l W_l}\sum_{h=1}^{H_l}\sum_{w=1}^{W_l} \mathbf{F}_G^l(h, w) \in \mathbb{R}^{B \times C_l}$$
2. **Conditioning Vector:**
   $$\mathbf{z}^l = [\mathbf{s}_L^l \,\|\, \mathbf{s}_G^l \,\|\, \mathbf{d}] \in \mathbb{R}^{B \times (2C_l + 16)}$$
3. **Router MLP & Softmax Gating:**
   $$\mathbf{u}^l = \mathbf{W}_2^l \cdot \text{GELU}\left(\text{LayerNorm}(\mathbf{W}_1^l \mathbf{z}^l + \mathbf{b}_1^l)\right) + \mathbf{b}_2^l \in \mathbb{R}^{B \times 2}$$
   $$[\alpha^l, \beta^l] = \text{Softmax}(\mathbf{u}^l) = \left[\frac{e^{u_1^l}}{e^{u_1^l} + e^{u_2^l}}, \, \frac{e^{u_2^l}}{e^{u_1^l} + e^{u_2^l}}\right]$$
4. **Mathematical Guarantee:**
   $$\alpha^l + \beta^l = 1.0, \quad \alpha^l \in (0, 1), \quad \beta^l \in (0, 1)$$

---

## 3.7 Adaptive Feature Fusion Across Hierarchical Stages

The fused representation at stage $l$ is computed via convex combination:
$$\mathbf{F}_{\text{adaptive}}^l = \alpha^l \mathbf{F}_L^l + \beta^l \mathbf{F}_G^l \in \mathbb{R}^{B \times C_l \times H_l \times W_l}$$

For stages $l \in \{1, 2, 3\}$, $\mathbf{F}_{\text{adaptive}}^l$ is downsampled via Patch Merging to form $\mathbf{X}^l \in \mathbb{R}^{B \times C_{l+1} \times H_{l+1} \times W_{l+1}}$. At stage $l=4$, the final feature tensor $\mathbf{F}_{\text{adaptive}}^4$ is pooled and normalized:
$$\mathbf{h} = \text{LayerNorm}\left(\text{GAP}(\mathbf{F}_{\text{adaptive}}^4)\right) \in \mathbb{R}^{B \times C_4}$$
$$\hat{y} = \text{ClassifierHead}(\mathbf{h})$$

---

## 3.8 Composite Training Objective & Regularization

The complete model is trained end-to-end using a three-component composite objective:
$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{cls}} + \lambda_1 \mathcal{L}_{\text{entropy}} + \lambda_2 \mathcal{L}_{\text{consistency}}$$
with verified hyperparameters $\lambda_1 = 0.01$, $\lambda_2 = 0.1$, and label smoothing $\epsilon = 0.1$.

### 3.8.1 Task Classification Loss $\mathcal{L}_{\text{cls}}$
- **Single-Label Multiclass & Binary:** Cross-Entropy with Label Smoothing:
  $$\mathcal{L}_{\text{cls}} = -\sum_{k=1}^K \left[(1 - \epsilon)y_k + \frac{\epsilon}{K}\right] \log \hat{y}_k$$
- **Multi-Label Classification (ChestMNIST):** Binary Cross-Entropy with Logits:
  $$\mathcal{L}_{\text{cls}} = -\frac{1}{K}\sum_{k=1}^K \left[y_k \log \sigma(z_k) + (1 - y_k)\log(1 - \sigma(z_k))\right]$$

### 3.8.2 Entropy Term as a Routing-Balance Regularizer $\mathcal{L}_{\text{entropy}}$
The implemented entropy loss is:
$$H(\mathbf{p}^l) = - \sum_{k \in \{\alpha, \beta\}} p_k^l \ln p_k^l = - (\alpha^l \ln \alpha^l + \beta^l \ln \beta^l)$$
$$\mathcal{L}_{\text{entropy}} = \frac{1}{L}\sum_{l=1}^L \sum_{k} p_k^l \ln p_k^l = - \frac{1}{L}\sum_{l=1}^L H(\mathbf{p}^l)$$

**Scientific Interpretation:** Because gradient descent minimizes $\mathcal{L}_{\text{total}}$, minimizing $\mathcal{L}_{\text{entropy}}$ is mathematically equivalent to **maximizing routing entropy $H(\mathbf{p}^l)$**.
- Maximum binary entropy occurs at $[\alpha, \beta] = [0.5, 0.5]$ where $H(p) = \ln 2 \approx 0.6931$ nats.
- This term acts as an **anti-collapse / exploration regularizer**, preventing premature collapse to binary hard routing ($\alpha \to 1$ or $\beta \to 1$).
- *Critical Distinction:* This term is **NOT** a confidence-sharpening loss; it explicitly encourages smooth, balanced routing exploration.

### 3.8.3 Consistency Regularization $\mathcal{L}_{\text{consistency}}$
Twin training batches pair clean images $x_{\text{clean}}$ with synthetically degraded counterparts $x_{\text{deg}} = \mathcal{D}(x_{\text{clean}})$. The consistency loss enforces invariant diagnostic predictions under degradation:
$$\mathcal{L}_{\text{consistency}} = D_{\text{KL}}\left(\text{Softmax}(\hat{y}_{\text{deg}}) \,\|\, \text{Softmax}(\hat{y}_{\text{clean}})_{\text{detached}}\right)$$
This term supports robustness to controlled image degradation without guaranteeing universal clinical invariance.

---

## 3.9 Complete End-to-End Algorithm (Formal Pseudocode)

```python
def forward_pass_proposed_model(I_clean, I_deg=None, is_training=True):
    # 1. Image-Derived Quality Feature Extraction
    d_clean = QualityEncoder(I_clean)       # [B, 16]
    
    # 2. Patch Embedding Stem
    x = PatchEmbedStem(I_clean)             # [B, 32, 112, 112]
    
    routing_history = []
    
    # 3. Hierarchical Stages l = 1 .. 4
    for l in range(1, 5):
        # Local Branch: DiNA + LFFN
        F_L = LocalBranch_l(x)              # [B, Cl, Hl, Wl]
        
        # Global Branch: KAN + E-MHSA / MHCA
        F_G = GlobalBranch_l(x)             # [B, Cl, Hl, Wl]
        
        # Global Average Pooling Descriptors
        s_L = GAP(F_L)                      # [B, Cl]
        s_G = GAP(F_G)                      # [B, Cl]
        
        # Conditioning Vector
        z = Concatenate([s_L, s_G, d_clean]) # [B, 2*Cl + 16]
        
        # Routing Weights Computation
        u = RoutingMLP_l(z)                 # [B, 2]
        weights = Softmax(u, dim=-1)        # [B, 2] -> [alpha, beta], alpha + beta = 1.0
        alpha = weights[:, 0:1, None, None]
        beta  = weights[:, 1:2, None, None]
        
        # Convex Adaptive Fusion
        F_adaptive = alpha * F_L + beta * F_G # [B, Cl, Hl, Wl]
        routing_history.append(weights)
        
        if l < 4:
            x = PatchMerging_l(F_adaptive)
        else:
            x = F_adaptive
            
    # 4. Final Classification Head
    h = LayerNorm(GAP(x))                  # [B, 256]
    logits_clean = ClassifierHead(h)       # [B, num_classes]
    
    # 5. Training Objective Calculation (if training)
    if is_training and I_deg is not None:
        logits_deg, weights_deg, d_deg = forward_pass_proposed_model(I_deg, is_training=False)
        
        loss_cls = CrossEntropyWithSmoothing(logits_clean, targets, eps=0.1)
        loss_entropy = -(weights * log(weights)).sum(dim=-1).mean() * (-1.0)
        loss_consist = KL_Divergence(Softmax(logits_deg), Softmax(logits_clean.detach()))
        
        loss_total = loss_cls + 0.01 * loss_entropy + 0.1 * loss_consist
        return logits_clean, loss_total, routing_history
        
    return logits_clean, routing_history, d_clean
```

---

## 3.10 Architectural Demarcation vs. Base MedViTV2

| Architectural Dimension | Base MedViTV2 (Baseline Model A) | Proposed Adaptive Routing (Model D) |
| :--- | :--- | :--- |
| **Local Feature Perception** | DiNA + LFFN | DiNA + LFFN (Retained) |
| **Global Feature Perception** | E-MHSA/MHCA + KAN | E-MHSA/MHCA + KAN (Retained) |
| **Branch Fusion Mechanism** | Static Fixed Sum ($\mathbf{F}_L + \mathbf{F}_G$) | Dynamic Convex Sum ($\alpha^l \mathbf{F}_L^l + \beta^l \mathbf{F}_G^l$) |
| **Quality Representation** | None | Image-Derived $\mathbf{d} \in \mathbb{R}^{16}$ (Laplacian + FFT HFER + CNN) |
| **Gating Function** | None | 4-Stage Routing MLPs ($[\alpha^l, \beta^l] = \text{Softmax}(\text{MLP}(z^l))$) |
| **Training Objective** | Standard Task Cross-Entropy | Composite Loss ($\mathcal{L}_{\text{cls}} + \lambda_1 \mathcal{L}_{\text{entropy}} + \lambda_2 \mathcal{L}_{\text{consistency}}$) |
| **Total Parameters** | 7,082,960 (7.08M) | 7,175,656 (7.18M) (+1.31% overhead) |

---

## 3.11 Novelty Demarcation

### Inherited Components (Prior Art):
- MedViTV2 hierarchical framework (Omid Nejati et al.)
- Dilated Neighborhood Attention (DiNA) and Local Feed-Forward Networks (LFFN)
- Kolmogorov-Arnold Networks (KAN) and E-MHSA / MHCA attention
- MedMNIST benchmark suite (Jiancheng Yang et al.)

### Primary Proposed Contribution:
- **Input-Adaptive Local–Global Feature Routing:** Dynamic modulation of local and global feature maps conditioned on spatial activations and an unsupervised physical quality embedding $\mathbf{d} \in \mathbb{R}^{16}$, executed across 4 hierarchical stages in a strictly domain-agnostic manner.
