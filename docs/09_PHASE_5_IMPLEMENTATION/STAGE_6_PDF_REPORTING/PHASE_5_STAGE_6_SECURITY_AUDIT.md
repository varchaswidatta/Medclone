# PHASE 5 — STAGE 6 SECURITY AUDIT
## THREAT MODEL, DATA PRIVACY & VULNERABILITY AUDIT REPORT

**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Stage:** Phase 5 — Stage 6: PDF Report Generation Pipeline  
**Status:** AUDITED, VERIFIED, AND SECURED  
**Standard:** Phase 4 Security & Privacy Specification Compliance  

---

### 1. Scope of Security Audit

The Stage 6 Security Audit systematically evaluates the PDF generation engine, data contracts, artifact persistence, API gateway endpoints, and binary streaming channels against the following threat vectors:
1. **Protected Health Information (PHI) Leakage:** Accidental inclusion of raw DICOM patient headers, hospital names, internal database keys, or unapproved patient demographics.
2. **Server Secret & Credential Exposure:** Leakage of JWT tokens, password hashes, database connection strings, or system environment variables into rendered PDF streams or error bodies.
3. **Internal Path Traversal & Arbitrary File Disclosure:** Client attempts to supply `../` sequences or absolute paths to read files outside `data/reports/` or embed malicious files into PDFs.
4. **Denial of Service (DoS) via Oversized Text & Unicode Smuggling:** Rendering maliciously formatted strings, deep recursive tags, or massive blocks of text designed to overflow page budgets or crash the PDF renderer.
5. **Unauthorized Cross-Case Access:** Role-based access control (RBAC) bypass or broken object-level authorization (BOLA).

---

### 2. Threat Vector Evaluation Matrix

| Threat Category | Evaluated Attack Vector | Applied Mitigation Mechanism | Audit Verdict |
| :--- | :--- | :--- | :--- |
| **PHI / Privacy** | Raw DICOM header exposure in PDF | Aggregation layer strips all DICOM metadata; only approved synthetic patient IDs (`SYNTH-PATIENT-XXX`) and anatomical tags are passed to renderer. | **PASS** |
| **Secrets / Auth** | JWT / DB strings embedded in PDF | Regex and keyword scanning inside [`PDFValidator.validate_pdf_bytes`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/reporting/pdf_validator.py) checks for tokens, passwords, database strings, and absolute filesystem paths. | **PASS** |
| **Path Traversal** | `GET /reports/../../etc/passwd` | [`StorageManager.get_absolute_path`](file:///c:/Users/varch/OneDrive/Desktop/coding/MedViT-FYP/backend/storage/storage_manager.py) enforces canonical path containment within base storage root; throws `StorageSecurityException` on traversal attempts. | **PASS** |
| **Arbitrary Inclusion**| Client-specified image path embedding | Renderer only accepts images resolved via backend `Upload` and `Explanation` database entity foreign keys; raw client paths are rejected. | **PASS** |
| **Pagination Overflow**| Long clinician notes forcing 3+ pages | Text is bound to styled table cells with strict column widths and heights; `PDFValidator` rejects any document where `page_count != 2`. | **PASS** |
| **RBAC / Auth** | Unauthenticated report generation | Endpoints require valid Bearer JWT and enforce `DOCTOR` or `ADMIN` roles via `require_role(["DOCTOR", "ADMIN"])`. | **PASS** |

---

### 3. Automated Security Test Results

The dedicated Stage 6 security test suite (`tests/test_stage6_reporting.py`) executed the following automated checks:

```python
# 1. Non-existent Prediction ID returns clean 404 (No traceback or internal path leaked)
bad_pred_res = client.post("/api/v1/reports/generate", json={"prediction_id": "00000000-0000-0000-0000-000000000000"})
assert bad_pred_res.status_code == 404

# 2. Oversized text resilience (>1500 chars) maintains strict 2-page pagination
# 3. PDFValidator catches corrupted magic bytes b"INVALID_HEADER_DATA"
# 4. Text extraction asserts absence of tokens, connection strings, and stack traces
```

---

### 4. Codebase Audit Checklist

- [x] No `print()` statements outputting sensitive tokens or patient data.
- [x] No raw database URLs or environment variables in PDF templates.
- [x] Report filenames use cryptographically random UUIDs (`reports/<uuid>.pdf`).
- [x] All file access mediated through `StorageManager`.
- [x] HTTP error responses sanitized via standard error envelope without stack traces.
- [x] Pre-commit PDF validation blocks invalid or corrupted documents before storage write.

---

### 5. Authoritative Security Statement

> **"No security defects were identified within the tested threat model and test scope."**
