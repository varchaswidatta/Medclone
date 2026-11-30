# Final Research Status Document
## Project: Input-Adaptive Local–Global Feature Routing for MedViTV2
**Date:** September 13, 2026  
**Final Status:** ALL PHASES COMPLETE, AUDITED, VERIFIED, AND PERMANENTLY FROZEN  

---

## 1. Project Phase Audit Summary

| Project Phase | Focus & Scope | Execution Status | Key Output / Artifacts |
| :--- | :--- | :---: | :--- |
| **Phase 0** | ML Codebase Architecture Audit | **COMPLETE** | Verified DiNA, KAN, QE, Router, Loss modules; 17/17 tests passing. |
| **Phase 1** | Core Training Pipeline & Pneumonia Benchmark | **COMPLETE** | Model A vs Model D on PneumoniaMNIST; demonstrated +3.98% Macro-F1 gain. |
| **Phase 2** | Extended Benchmarks, Robustness & Ablation | **COMPLETE** | DermaMNIST, 5-Way Ablation, Laplacian/HFER Degradation, Multi-Branch Grad-CAM. |
| **Phase 2B** | Heterogeneous Cross-Domain Generalization | **COMPLETE** | ChestMNIST (14-label), RetinaMNIST (5-class), PathMNIST (9-class); +10.98% F1 (Retina), +7.08% F1 (Path). |
| **Veterinary Extension** | Non-Human Domain-Agnostic Validation | **COMPLETE** | Canine Thoracic Radiography ($N=989$); verified 96.48% directional routing shift in Stage 1. |
| **Final Forensic Audit** | Result Reconciliation & Permanent Freeze | **COMPLETE** | Authoritative Results Registry, Claims Demarcation, 43/43 tests passing. |

---

## 2. Final Authoritative Experimental Summary

Across **6 heterogeneous medical image classification benchmarks** spanning human pediatric radiography, dermatoscopy, adult thoracic multi-label radiography, fundus retinopathy, digital histopathology, and canine veterinary thoracic radiography:

- **Model D improves Macro-F1 on 5 out of 6 benchmarks** (+3.98% Pneumonia, +1.00% Derma, +10.98% Retina, +7.08% Path, +1.37% Canine Thoracic).
- **Directional Degradation Adaptation:** Under optical blur, early stages dynamically shift routing weight toward the global branch ($\Delta\alpha < 0, \beta \uparrow$) across both human (82.5%–100%) and veterinary (96.48%) cohorts.
- **Strict Domain-Agnostic Gating:** No species, modality, organ, or domain metadata enters the network.
- **Computational Overhead:** Only **+1.31% parameter overhead** (+92.7k parameters) and $<4.5\%$ inference overhead.

---

## 3. Regression Test Suite Status

- **Automated Test Suite:** `python -m pytest tests/`
- **Total Tests:** **43 PASSED, 0 FAILED** (36 historical regression tests + 7 veterinary extension tests).
- **Test Modules Verified:**
  - `tests/test_api.py` (6/6 PASS)
  - `tests/test_doctor_workflow.py` (2/2 PASS)
  - `tests/test_ingestion.py` (2/2 PASS)
  - `tests/test_ml_core.py` (7/7 PASS)
  - `tests/test_phase1_pipeline.py` (7/7 PASS)
  - `tests/test_phase2_experiments.py` (6/6 PASS)
  - `tests/test_phase2b_experiments.py` (6/6 PASS)
  - `tests/test_veterinary_experiments.py` (7/7 PASS)

---

## 4. Final Scientific Conclusion

The ML experimental research phase for **"Input-Adaptive Local–Global Feature Routing for MedViTV2"** is **officially closed and frozen**. No further ML training, hyperparameter tuning, or experimental reruns are required. All findings are documented in the Master Authoritative Results Registry and ready for thesis manuscript writing.
