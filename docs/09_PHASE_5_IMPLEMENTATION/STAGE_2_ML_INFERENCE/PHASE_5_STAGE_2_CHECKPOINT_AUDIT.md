# PHASE 5 — STAGE 2: CHECKPOINT AUDIT REPORT
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Current Stage:** Phase 5 — Stage 2 (Frozen ML Inference Service & Checkpoint Binding)  
**Status:** COMPLETE & VERIFIED  

---

## 1. Objective

To perform a comprehensive forensic audit of all PyTorch model checkpoint files (`.pt` / `.pth`) present within the repository, verify their integrity, determine state dictionary compatibility with `MedViTV2Adaptive`, compute cryptographic SHA-256 digests, and establish the authoritative checkpoint for application inference.

---

## 2. Checkpoint Discovery & Verification Inventory

The repository contains 6 authoritative checkpoints corresponding to the complete research evaluation suite across human and veterinary benchmarks. All checkpoints were loaded and verified for `strict=True` compatibility with `MedViTV2Adaptive` using hyper-parameter dimensions `dims=(32, 64, 128, 256)` and attention heads `heads=(2, 2, 4, 8)`.

| # | Benchmark ID | File Path | File Size (Bytes) | SHA-256 Checksum | Classes ($N$) | Task Type | State Dict Keys | Status |
| :- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `pneumoniamnist` | `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth` | 24,534,443 | `3666b419d5c8213af1ed3dacc3dfd875675a2274a95d62d3348ba0dc560ece62` | 2 | Binary Classification | 362 keys (100% matched) | **APPROVED (FLAGSHIP)** |
| **2** | `dermamnist` | `checkpoints/medvitv2_adaptive_dermamnist_best.pth` | 24,536,971 | `422eff0ca183b121ef7363519729fd7d72d8ffe46c422b379bd0fa05b19813e3` | 7 | Multiclass Classification | 362 keys (100% matched) | **APPROVED (MULTI-DOMAIN)** |
| **3** | `chestmnist` | `checkpoints/phase2b/chestmnist/medvitv2_adaptive_chestmnist_best.pth` | 24,540,509 | `4e258ea91a46e5a798fa24b4b8e25c780bf0faa1d7d601505cc8e9338dcb1cf3` | 14 | Multilabel Classification | 362 keys (100% matched) | **APPROVED (MULTI-DOMAIN)** |
| **4** | `retinamnist` | `checkpoints/phase2b/retinamnist/medvitv2_adaptive_retinamnist_best.pth` | 24,535,961 | `c8d081eb959e12555cd5ab0785c326dcf7b52f2bb56e05e67e0c674ca4d26845` | 5 | Ordinal Multiclass | 362 keys (100% matched) | **APPROVED (MULTI-DOMAIN)** |
| **5** | `pathmnist` | `checkpoints/phase2b/pathmnist/medvitv2_adaptive_pathmnist_best.pth` | 24,537,981 | `65fa50edba70a7b229c5a394e7fd5a441fd4e46e62864600e81e1c0aa5e13cc3` | 9 | Multiclass Classification | 362 keys (100% matched) | **APPROVED (MULTI-DOMAIN)** |
| **6** | `canine_veterinary` | `checkpoints/veterinary/medvitv2_adaptive_canine_best.pth` | 24,534,949 | `6e98ba5e4d95af6f886fa35829107cc9cd449c04866eb0d465655ac1cd5b9315` | 3 | Multiclass Classification | 362 keys (100% matched) | **APPROVED (VETERINARY)** |

---

## 3. Authoritative Application Checkpoint Selection

### Selected Flagship Checkpoint
- **Benchmark Name:** PneumoniaMNIST (Pediatric Chest Radiographs)
- **File Location:** `checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth`
- **Classes:** `["Normal", "Pneumonia"]`
- **Class Count:** 2

### Selection Rationale
1. **Core Thesis Focus:** PneumoniaMNIST represents the primary clinical dataset upon which the core research questions regarding dynamic feature routing under respiratory imaging conditions were established.
2. **Superior Benchmark Performance:** Model D demonstrated superior accuracy (82.53% vs 79.65% Model A baseline), macro-F1 (79.70%), and ROC-AUC (89.96%), providing a verified high-confidence diagnostic model.
3. **Controlled Noise Robustness:** Phase 2 degradation experiments validated that this checkpoint exhibits predictable adaptive routing behavior (shifting local weight $\alpha$ dynamically towards global weight $\beta$ under synthetic blur).
4. **Clinical Workflow Alignment:** Chest radiography is the most ubiquitous primary care imaging modality, making it the ideal centerpiece for local clinic triage applications.

---

## 4. Multi-Domain & Veterinary Support

Rather than restricting the application exclusively to PneumoniaMNIST, the `CheckpointRegistry` securely registers all 6 verified checkpoints under immutable IDs. This allows the application to support dermatoscopy, ophthalmology, histopathology, and veterinary radiography in future phases without modifying code or allowing arbitrary path execution.

### Security Guarantees
- **No Arbitrary Path Execution:** Only predefined keys in `CHECKPOINT_REGISTRY` can be loaded.
- **Hash Integrity Guarantee:** If any checkpoint file is modified or corrupted by even 1 bit, loading is immediately aborted via `CheckpointHashMismatchException`.
- **Zero Missing Keys:** Strict state dictionary enforcement ensures every parameter tensor matches the model definition exactly.

---

## 5. Non-Selected / Rejected Alternatives

During the occurrence scan, no deprecated, temporary, or unverified checkpoints were found in root directories. All 6 checkpoints represent complete, finalized artifacts from Phases 1, 2, 2B, and Veterinary validation. No checkpoints were discarded or deleted.
