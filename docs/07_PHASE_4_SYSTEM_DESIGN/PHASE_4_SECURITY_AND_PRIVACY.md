# Phase 4 — Security, Privacy & Local Safeguards Specification
**Project:** Input-Adaptive Local–Global Feature Routing for MedViTV2  
**Document Type:** Security Architecture, Data Privacy & Threat Mitigation Plan  
**Status:** Frozen Design (Phase 4 System Design Blueprint)

---

## 1. Executive Summary & Security Philosophy

Even though the MedViTV2 application is designed as a **Local-First Academic Research & Clinical Decision-Support System**, handling medical imaging data requires robust security hygiene, patient privacy safeguards, and strict input validation.

This specification outlines the defense-in-depth architecture covering:
1. **Local Security Model & Threat Boundaries**.
2. **Authentication, Session Management & Password Hashing**.
3. **Role-Based Access Control (RBAC)**.
4. **File Ingestion Sanitization & Path Traversal Protections**.
5. **DICOM / Medical Metadata De-Identification & Privacy Safeguards**.
6. **Audit Trail Integrity & Logging Policies**.
7. **Safe Error Handling & Information Disclosure Boundaries**.

---

## 2. Threat Modeling & Risk Matrix

| Threat ID | Threat Vector | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **TH-01** | **Path Traversal Attack** (e.g., `../../etc/passwd` via image upload) | High | Filename hashing (UUIDv4), strict sanitization, and canonical path resolution validation (`os.path.realpath`). |
| **TH-02** | **Malicious File Ingestion / Polyglot Files** (Executable disguised as `.png`) | High | Binary magic-number inspection via `python-magic` / Pillow verification; strict MIME-type allowlist; zero server-side execution. |
| **TH-03** | **Denial of Service via Oversized Images** (Zip bomb, decompression bomb) | Medium | Strict HTTP payload limits ($50\text{ MB}$ 2D, $200\text{ MB}$ volumetric); Pillow decompression bomb protection (`Image.MAX_IMAGE_PIXELS = 100_000_000`). |
| **TH-04** | **Unauthorized PHI Disclosure** (DICOM metadata leaking patient PII) | High | Client-side anonymization preview + server-side DICOM header de-identification using standard DICOM PS 3.15 tag scrubbing. |
| **TH-05** | **Privilege Escalation** (Clinician attempting admin configuration changes) | Medium | Explicit FastAPI dependency injection enforcing RBAC scopes on every protected route. |
| **TH-06** | **Model Parameter Tampering** (Modifying frozen checkpoint files) | Critical | Checkpoint SHA-256 integrity verification against the immutable `AUTHORITATIVE_RESULTS_REGISTRY.md` during model load. |
| **TH-07** | **Information Disclosure via Stack Traces** | Low | Centralized global exception handler mapping internal errors to sanitized error codes and generic messages. |

---

## 3. Authentication & Session Architecture

### 3.1 Password Hashing & Credentials
* **Algorithm:** `bcrypt` with a minimum work factor of 12 rounds.
* **Storage:** Passwords are never stored in plaintext. Stored in `users.hashed_password`.
* **Complexity Policy:** Minimum 8 characters, requiring at least one numeral and one symbol.

### 3.2 Token Architecture (JWT)
* **Standard:** JSON Web Tokens (RFC 7519) with HMAC-SHA256 (`HS256`).
* **Secret Management:** Loaded via `JWT_SECRET_KEY` environment variable. Defaults to an auto-generated random 32-byte hex string in local development if unconfigured.
* **Token Expiration:** 
  * Access Token: 60 minutes.
  * Refresh Token: 7 days.
* **Token Payload Claims:**
  ```json
  {
    "sub": "usr_99a81f3b-e02c-48d7-b31c-6d88fbc71142",
    "username": "clinician_jane",
    "role": "DOCTOR",
    "iat": 1789389600,
    "exp": 1789393200
  }
  ```

### 3.3 Local Development Mode (Dev Bypass Option)
To maintain rapid development velocity during local testing, an optional configuration flag `DEV_AUTH_BYPASS=True` permits automatic authentication as a designated default `DOCTOR` user without disrupting production security logic.

---

## 4. Role-Based Access Control (RBAC) Matrix

The system enforces a minimal, granular 3-tier role hierarchy:

```mermaid
graph TD
    subgraph Roles [Role Hierarchy]
        Admin[SYSTEM ADMINISTRATOR]
        Doctor[DOCTOR / CLINICIAN]
        Researcher[RESEARCHER / OPERATOR]
    end

    Admin -->|Full Access| Config[System Config & Audit Logs]
    Admin & Doctor -->|Case Operations| Cases[Create Cases & Run Inference]
    Doctor -->|Attestation| Feedback[Submit Clinical Feedback & Sign Reports]
    Researcher -->|Telemetry Only| Telemetry[Inspect Alpha/Beta & CAM Maps (Read-Only)]
    Researcher -.->|No Clinical Attestation| Feedback
```

| Permission Scope | Doctor / Clinician | System Administrator | Researcher / Operator |
| :--- | :---: | :---: | :---: |
| `cases:create` | Yes | Yes | No |
| `cases:read` | Yes | Yes | Yes |
| `images:upload` | Yes | Yes | No |
| `analysis:execute` | Yes | Yes | Yes |
| `feedback:submit` | Yes | No | No |
| `reports:generate` | Yes | Yes | Yes |
| `reports:approve_lock`| Yes | No | No |
| `audit:read` | No | Yes | No |
| `models:manage` | No | Yes | Yes (Read-Only) |

---

## 5. Secure File Ingestion Pipeline

All uploaded files undergo rigorous validation before being saved to storage or passed to the ML preprocessing engine.

```mermaid
flowchart TD
    Upload[Incoming Multipart File] --> SizeCheck{File Size <= Limit?}
    SizeCheck -->|No| RejectSize[HTTP 413: Payload Too Large]
    SizeCheck -->|Yes| ExtensionCheck{Extension in Allowlist?}
    
    ExtensionCheck -->|No| RejectExt[HTTP 415: Unsupported Media Type]
    ExtensionCheck -->|Yes| MagicCheck{Magic Bytes Match Extension?}
    
    MagicCheck -->|No| RejectMagic[HTTP 400: Corrupted or Mismatched Content]
    MagicCheck -->|Yes| SanitizeName[Generate Secure UUIDv4 Filename]
    
    SanitizeName --> TargetPath[Compute Target Path under storage/uploads/]
    TargetPath --> PathCheck{Canonical Path inside storage/?}
    
    PathCheck -->|No| RejectPath[HTTP 403: Path Traversal Denied]
    PathCheck -->|Yes| WriteFile[Write to Storage with 0644 Permissions]
    
    WriteFile --> Checksum[Compute SHA-256 Checksum]
    Checksum --> DBRecord[Persist to uploads Table]
```

### 5.1 Validation Parameters
1. **Size Limits:**
   * Standard 2D Raster (`.png`, `.jpg`, `.jpeg`, `.tiff`): $\le 50\text{ MB}$.
   * Medical Volumetric / Structured (`.dcm`, `.nii`, `.nii.gz`): $\le 200\text{ MB}$.
2. **MIME & Magic Allowlist:**
   * `image/png` $\to$ `\x89PNG\r\n\x1a\n`
   * `image/jpeg` $\to$ `\xff\xd8\xff`
   * `image/tiff` $\to$ `\x49\x49\x2a\x00` or `\x4d\x4d\x00\x2a`
   * `application/dicom` $\to$ 128-byte preamble + `DICM` at offset 128
   * `application/x-nifti` $\to$ `\x1f\x8b` (gzipped) or sizeof_hdr $= 348$
3. **Path Traversal Defense:**
   ```python
   # Absolute containment enforcement
   base_dir = os.path.realpath(STORAGE_BASE_PATH)
   target_path = os.path.realpath(os.path.join(base_dir, subfolder, generated_uuid_filename))
   if not target_path.startswith(base_dir + os.sep):
       raise SecurityViolationException("Illegal path traversal attempt detected.")
   ```

---

## 6. Medical Metadata Privacy & De-Identification

### 6.1 Protected Health Information (PHI) Handling
When medical DICOM files are ingested, sensitive header tags are scrubbed or masked according to DICOM PS 3.15 Application Level Confidentiality Profile:

| DICOM Tag | Tag Name | Action | Replacement Value |
| :--- | :--- | :--- | :--- |
| `(0010,0010)` | Patient Name | Scrubbed | `ANONYMIZED` or Case ID |
| `(0010,0020)` | Patient ID | Replaced | Synthetic UUID (`CASE-XXXX`) |
| `(0010,0030)` | Patient Birth Date | Masked | Year Only (or Null) |
| `(0008,0080)` | Institution Name | Scrubbed | `LOCAL_RESEARCH_SITE` |
| `(0008,0090)` | Referring Physician | Scrubbed | `REDACTED` |
| `(0008,1030)` | Study Description | Preserved | Clinical Study Context (e.g., "Chest AP") |
| `(0028,0010)` | Rows / Columns | Preserved | Necessary for geometric preprocessing |
| `(0028,1050)` | Window Center / Width | Preserved | Necessary for Hounsfield windowing |

---

## 7. Audit Trail Integrity & Logging

### 7.1 What Must Be Logged
All state-changing, security-sensitive, and inference events must generate an immutable record in the `audit_logs` table:
* `AUTH_LOGIN_SUCCESS`, `AUTH_LOGIN_FAILED`
* `CASE_CREATED`, `CASE_DELETED`
* `IMAGE_UPLOADED`, `IMAGE_DELETED`
* `ANALYSIS_EXECUTED` (including exact model name, checkpoint checksum, execution time)
* `FEEDBACK_SUBMITTED`, `FEEDBACK_MODIFIED`
* `REPORT_GENERATED`, `REPORT_DOWNLOADED`, `REPORT_APPROVED`
* `SECURITY_VIOLATION_ATTEMPT`

### 7.2 What Must NEVER Be Logged
* Plaintext passwords or authentication secret keys.
* Full raw image byte payloads in log messages.
* Raw unmasked patient identification strings.
* Database connection strings containing database credentials.

---

## 8. Safe Error Handling & Information Disclosure

To prevent reconnaissance and security leaks, the API uses a unified error handling middleware:

```json
// Safe Client Error Response
{
  "status": "error",
  "error_code": "INVALID_IMAGE_PAYLOAD",
  "message": "The provided image file is corrupted or unsupported.",
  "details": null,
  "request_id": "req_88a91c-14b2"
}
```

* **Internal Errors (500):** Generic message returned to client (`"An unexpected internal error occurred. Please contact the administrator."`).
* **Debug Logging:** Full traceback and local context logged securely to local server logs on disk (`storage/logs/backend.log`), never returned over the HTTP wire.
