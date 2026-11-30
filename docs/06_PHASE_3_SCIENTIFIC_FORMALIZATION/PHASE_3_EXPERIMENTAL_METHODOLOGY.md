# Chapter 4: Experimental Methodology & Setup
## Comprehensive Evaluation Protocol for Adaptive MedViTV2

---

## 4.1 Experimental Objectives

The experimental methodology is designed to rigorously evaluate:
1. **Diagnostic Performance:** Whether the proposed adaptive routing mechanism (Model D) improves classification performance across heterogeneous clinical domains relative to the static baseline (Model A).
2. **Quality & Degradation Invariance:** Whether the router dynamically responds to physical image degradation (blur and noise) by systematically adapting routing weights.
3. **Synergy of Components:** The individual and collective contributions of the Quality Encoder ($d \in \mathbb{R}^{16}$), maximal-entropy regularization ($\mathcal{L}_{\text{entropy}}$), and consistency loss ($\mathcal{L}_{\text{consistency}}$).
4. **Cross-Species Domain Generalization:** Whether the domain-agnostic architecture operates on non-human, veterinary medical imaging without metadata injection.

---

## 4.2 Benchmark Datasets Specification

The framework was evaluated across **6 heterogeneous medical image classification benchmarks**:

| Benchmark Dataset | Modality & Anatomy | Species | Task Type | Total Cohort ($N$) | Split ($N_{\text{train}} / N_{\text{val}} / N_{\text{test}}$) | Number of Classes / Labels | Class Names / Target Manifest |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **1. PneumoniaMNIST** | Pediatric Chest X-Ray | Human | Binary Classification | 5,856 | 4,708 / 524 / 624 | 2 | 0: Normal, 1: Pneumonia |
| **2. DermaMNIST** | Skin Lesion Dermatoscopy | Human | Multi-Class | 10,015 | 7,007 / 1,003 / 2,005 | 7 | 0: Actinic Keratoses, 1: Basal Cell Carcinoma, 2: Benign Keratosis, 3: Dermatofibroma, 4: Melanocytic Nevi, 5: Melanoma, 6: Vascular Lesions |
| **3. ChestMNIST** | Adult Thoracic Radiography | Human | Multi-Label Binary | 112,120 | 78,468 / 11,219 / 22,433 | 14 | 14 Thoracic Conditions: Atelectasis, Cardiomegaly, Effusion, Infiltration, Mass, Nodule, Pneumonia, Pneumothorax, Consolidation, Edema, Emphysema, Fibrosis, Pleural Thickening, Hernia |
| **4. RetinaMNIST** | Retinal Fundus Imaging | Human | 5-Class Ordinal Grading | 1,600 | 1,080 / 120 / 400 | 5 | 0: No DR, 1: Mild, 2: Moderate, 3: Severe, 4: Proliferative Diabetic Retinopathy |
| **5. PathMNIST** | Colorectal Histopathology | Human | Multi-Class | 107,180 | 89,996 / 10,004 / 7,180 | 9 | 9 Tissue Types: Adipose, Background, Debris, Lymphocytes, Mucus, Smooth Muscle, Normal Colon Mucosa, Cancer-Associated Stroma, Colorectal Adenocarcinoma Epithelium |
| **6. Canine-ThoracicXray** | Veterinary Thoracic X-Ray | Canine (*Canis familiaris*) | Multi-Class | 989 | 692 / 98 / 199 | 3 | 0: Normal Canine Radiograph, 1: Canine Cardiomegaly, 2: Canine Microcardia |

---

## 4.3 Data Preprocessing & Input Formatting

All images undergo deterministic preprocessing to ensure fair evaluation:
1. **Spatial Resizing:** Bilinear interpolation to uniform spatial resolution $224 \times 224$ pixels.
2. **Channel Formatting:** Single-channel grayscale images (PneumoniaMNIST, ChestMNIST, Canine-ThoracicXray) are broadcast to 3 identical RGB channels ($C_{\text{in}} = 3$) to maintain architectural consistency with color datasets (DermaMNIST, RetinaMNIST, PathMNIST).
3. **Standard Normalization:** Pixel tensors in $[0, 1]$ are standardized using ImageNet distribution parameters:
   $$\mu = [0.485, 0.456, 0.406], \quad \sigma = [0.229, 0.224, 0.225]$$

---

## 4.4 Data Augmentation Protocol

Training sets receive stochastic spatial and photometric augmentations:
- **Random Resized Crop:** Scale range $[0.9, 1.0]$ to simulate clinical acquisition framing variations.
- **Random Horizontal Flip:** $p = 0.5$ (omitted where lateral orientation is anatomically significant).
- **Random Rotation:** Uniform range $[-10^\circ, +10^\circ]$ to simulate patient posture skew.
- **Color Jitter:** Subtle brightness ($0.1$) and contrast ($0.1$) jitter.

Validation and test sets use strictly deterministic resizing and normalization without augmentation.

---

## 4.5 Training & Optimization Configuration

| Hyperparameter / Component | Specification | Source Verification |
| :--- | :--- | :---: |
| **Optimizer** | AdamW | `ml_core/trainer/engine.py` |
| **Base Learning Rate ($\eta$)** | $1 \times 10^{-4}$ | Verified |
| **Weight Decay** | $1 \times 10^{-2}$ | Verified |
| **Learning Rate Schedule** | Cosine Annealing ($\eta_{\min} = 10^{-6}$) | Verified |
| **Batch Size ($B$)** | 8 | Verified |
| **Label Smoothing ($\epsilon$)** | 0.1 | Verified |
| **Entropy Weight ($\lambda_1$)** | 0.01 | Verified |
| **Consistency Weight ($\lambda_2$)** | 0.10 | Verified |
| **Random Seed** | 42 | Fixed across all loaders |

---

## 4.6 Baseline (Model A) vs. Proposed (Model D) Configuration

To isolate the scientific effect of the proposed routing mechanism, Model A and Model D share the exact same backbone architecture and capacity:
- **Model A (Baseline):** Base MedViTV2 backbone with static feature fusion ($\mathbf{F}_{\text{fused}} = \mathbf{F}_L + \mathbf{F}_G$), standard Cross-Entropy/BCE loss, no Quality Encoder, no routing MLPs.
- **Model D (Proposed Adaptive):** Base MedViTV2 backbone with Quality Encoder ($d \in \mathbb{R}^{16}$), 4-stage Adaptive Routers ($\alpha^l \mathbf{F}_L^l + \beta^l \mathbf{F}_G^l$), and regularized composite loss ($\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{cls}} + 0.01\mathcal{L}_{\text{entropy}} + 0.1\mathcal{L}_{\text{consistency}}$).

---

## 4.7 Evaluation Metrics Protocol

1. **Top-1 Classification Accuracy:** Overall proportion of correct predictions.
2. **Macro-Averaged F1 Score:** Unweighted arithmetic mean of per-class F1 scores:
   $$\text{Macro-F1} = \frac{1}{K}\sum_{k=1}^K \frac{2 \cdot \text{Precision}_k \cdot \text{Recall}_k}{\text{Precision}_k + \text{Recall}_k}$$
   *Crucial for imbalanced medical cohorts where minority disease detection is critical.*
3. **Area Under the ROC Curve (ROC-AUC):** Macro-averaged one-vs-rest ROC-AUC for multiclass; binary ROC-AUC for binary datasets.
4. **Macro Sensitivity / Macro Recall:** Average true positive rate across classes.
5. **Specificity:** True negative rate (for binary tasks).
6. **Multi-Label Metrics (ChestMNIST):**
   - **Hamming Accuracy:** Fraction of correct binary label decisions across all $N \times 14$ targets.
   - **Subset Accuracy:** Fraction of images where all 14 binary labels are exactly correct simultaneously.
   - **Micro-AUC / Macro-AUC:** ROC-AUC computed globally across all instances (Micro) or averaged per label (Macro).

---

## 4.8 5-Way Ablation Study Design

Conducted on PneumoniaMNIST to isolate component synergies:
- **Configuration 1:** Static Baseline (Model A).
- **Configuration 2:** Adaptive Routing without Quality Encoder ($d=0$), trained with Composite Loss.
- **Configuration 3:** Adaptive Routing + Quality Encoder ($d=16$), trained with Classification Loss only ($\lambda_1 = 0, \lambda_2 = 0$).
- **Configuration 4:** Adaptive Routing + Quality Encoder ($d=16$), trained with Classification + Entropy Regularization ($\lambda_1 = 0.01, \lambda_2 = 0$).
- **Configuration 5:** Full Proposed Model (Model D) with Quality Encoder + Entropy Regularization + Consistency Loss ($\lambda_1 = 0.01, \lambda_2 = 0.1$).

---

## 4.9 Controlled Degradation & Robustness Protocol

Paired test-set evaluation under synthetic physical image corruptions:
1. **Gaussian Blur:** Convolution with 2D Gaussian kernel ($k=11, \sigma=2.0$), causing $>60\%$ reduction in spatial Laplacian variance and FFT high-frequency energy.
2. **Directional Shift Measurement ($\Delta\alpha$):**
   $$\Delta\alpha^l = \alpha_{\text{degraded}}^l - \alpha_{\text{clean}}^l$$
   Quantifies the percentage of test samples shifting feature reliance away from the local branch toward the global context branch ($\Delta\alpha < 0, \beta \uparrow$).

---

## 4.10 Multi-Branch Grad-CAM Explainability Protocol

Multi-Branch Grad-CAM is implemented via non-invasive forward/backward hooks on Stage 4 representations:
- **$\text{CAM}_{\text{local}}$:** Gradients backpropagated into $\mathbf{F}_L^4$ (DiNA).
- **$\text{CAM}_{\text{global}}$:** Gradients backpropagated into $\mathbf{F}_G^4$ (KAN/MHCA).
- **$\text{CAM}_{\text{fused}}$:** Gradients backpropagated into $\mathbf{F}_{\text{adaptive}}^4 = \alpha^4 \mathbf{F}_L^4 + \beta^4 \mathbf{F}_G^4$.
Heatmaps are interpolated to $224 \times 224$ and overlaid onto normalized images for qualitative interpretability.
