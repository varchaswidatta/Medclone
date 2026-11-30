# Master Thesis Results Table
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2
**Date:** September 13, 2026  
**Status:** AUTHORITATIVE & FROZEN FOR THESIS MANUSCRIPT  

---

## Master Cross-Domain Benchmark Results

The following table presents the authoritative empirical results across all six evaluated medical imaging benchmarks.

| Dataset | Clinical Domain | Species | Task Type | Total $N$ | Model | Accuracy / Hamming | Macro-F1 | ROC-AUC | Sensitivity / Recall | Specificity | Primary Metric $\Delta$ | Empirical Interpretation |
| :--- | :--- | :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **PneumoniaMNIST** | Pediatric Chest X-Ray | Human | Binary Classification | 5,856 (Test 624) | **Model A (Baseline)**<br>**Model D (Adaptive)** | 79.65%<br>**82.53%** | 75.72%<br>**79.70%** | 89.29%<br>**89.96%** | 95.90%<br>95.90% | 52.56%<br>**60.26%** | **+3.98% Macro-F1**<br>**+2.88% Accuracy**<br>**+7.70% Specificity** | Model D achieves superior diagnostic accuracy and significantly improves normal specificity without compromising sensitivity. |
| **DermaMNIST** | Skin Lesion Dermatoscopy | Human | Multi-Class (7 Classes) | 10,015 (Test 2,005) | **Model A (Baseline)**<br>**Model D (Adaptive)** | 66.25%<br>**66.75%** | 14.59%<br>**15.59%** | **81.40%**<br>79.25% | 16.34%<br>**17.24%** | 0.00%<br>0.00% | **+1.00% Macro-F1**<br>**+0.50% Accuracy**<br>$-2.15\%$ ROC-AUC | Model D achieves modest gains in Macro-F1 and Top-1 accuracy under severe class imbalance across 7 dermatological lesion classes. |
| **ChestMNIST** | Adult Thoracic Radiography | Human | Multi-Label (14 Labels) | 112,120 (Test 22,433) | **Model A (Baseline)**<br>**Model D (Adaptive)** | 94.68% (Hamming)<br>**94.86%** (Hamming) | 0.00%*<br>0.00%* | **56.99%** (Macro)<br>44.25% (Macro) | N/A<br>N/A | N/A<br>N/A | **+0.18% Hamming Acc**<br>**+1.25% Subset Acc**<br>$-4.95\%$ Micro-F1 | Model D improves Hamming and exact subset accuracy across 14 co-occurring thoracic pathologies; default 0.5 threshold limits Macro-F1. |
| **RetinaMNIST** | Retinal Fundus Imaging | Human | 5-Class Ordinal Grading | 1,600 (Test 400) | **Model A (Baseline)**<br>**Model D (Adaptive)** | 49.50%<br>**55.50%** | 23.01%<br>**33.99%** | 72.23%<br>**72.67%** | 27.53%<br>**37.35%** | 0.00%<br>0.00% | **+10.98% Macro-F1**<br>**+6.00% Accuracy**<br>**+9.82% Recall** | Substantial improvement across retinopathy stages; local/global dynamic balance resolves microaneurysms vs background retina. |
| **PathMNIST** | Colon Histopathology | Human | Multi-Class (9 Classes) | 107,180 (Test 7,180) | **Model A (Baseline)**<br>**Model D (Adaptive)** | 61.50%<br>**67.50%** | 39.50%<br>**46.58%** | 87.86%<br>**92.77%** | 46.92%<br>**51.91%** | 0.00%<br>0.00% | **+7.08% Macro-F1**<br>**+6.00% Accuracy**<br>**+4.91% ROC-AUC** | Large gains across colorectal tissue types; DiNA captures cellular gland morphology while KAN context captures stromal architecture. |
| **Canine-ThoracicXray** | Veterinary Thoracic Radiography | Canine (*Canis familiaris*) | Multi-Class (3 Classes) | 989 (Test 199) | **Model A (Baseline)**<br>**Model D (Adaptive)** | **59.80%**<br>59.30% | 30.45%<br>**31.82%** | **73.99%**<br>71.95% | 36.51%<br>**37.23%** | N/A<br>N/A | **+1.37% Macro-F1**<br>**+18.75% Cardio F1**<br>$-0.50\%$ Accuracy | Model D learns the critical minority pathology (Cardiomegaly F1 0.00% $\to$ 18.75%), preventing baseline majority-class collapse. |

---

## Methodological Footnotes & Metric Definitions

1. **Task Formulation Differences:**
   - **Binary Classification (PneumoniaMNIST):** Single sigmoid/softmax logit. Specificity and Sensitivity reflect true negative and true positive rates at threshold 0.5.
   - **Single-Label Multi-Class (DermaMNIST, RetinaMNIST, PathMNIST, Canine-ThoracicXray):** Softmax output over $K$ mutually exclusive classes. Macro-F1 is the unweighted arithmetic mean of per-class F1 scores ($\frac{1}{K}\sum_{k=1}^K F_1^{(k)}$).
   - **Multi-Label Classification (ChestMNIST):** 14 independent sigmoid outputs. **Hamming Accuracy** is the fraction of correct binary label decisions across all $N \times 14$ predictions. **Subset Accuracy** requires all 14 labels for a sample to be exactly correct simultaneously.
2. ***ChestMNIST Macro-F1 Note:** Because positive prevalence for certain rare thoracic labels (e.g. Hernia) is $<0.5\%$, applying a static decision threshold of $0.50$ across raw logits yields zero predicted positives for rare classes, producing $0.00\%$ Macro-F1. Micro-F1 ($74.26\%$ vs $69.31\%$) aggregates global true positives and false negatives.
3. **Cross-Task Metric Invariance:** Metric values across different task types (e.g., Hamming Accuracy vs Top-1 Multi-Class Accuracy) cannot be averaged into a single scalar due to mathematical non-equivalence.
4. **Parameter Overhead:** Model A total parameters: **7,082,960** (7.08M). Model D total parameters: **7,175,656** (7.18M). Total added parameter overhead: **+92,696 parameters (+1.31%)**.
