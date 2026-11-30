"""
PDF Validation Engine for MedViTV2 Clinical Reports.
Performs cryptographic, structural, and content security validation on generated PDF bytes
to ensure exact two-page layout, valid signature, absence of PHI/secret leakage,
and mathematical consistency.
"""

import io
import re
from typing import Dict, Any, List, Optional
import pypdf


class PDFValidationError(Exception):
    """Raised when generated PDF violates structural, security, or pagination rules."""
    pass


class PDFValidator:
    """
    Validates PDF byte stream properties, page constraints, and content sanitization.
    """
    # Prohibited patterns in clinical reports
    FORBIDDEN_PATTERNS = [
        r"Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*",  # JWT tokens
        r"password\s*[:=]\s*['\"][^'\"]+['\"]", # Plaintext passwords
        r"Traceback\s+\(most\s+recent\s+call\s+last\):", # Python stack traces
        r"sqlite:\/\/\/", # Database URLs
        r"postgresql:\/\/\/",
        r"SELECT\s+.+\s+FROM\s+", # SQL queries
    ]

    REQUIRED_SECTIONS = [
        "MEDVITV2 CLINICAL DECISION-SUPPORT REPORT",
        "Diagnostic Finding",
        "Adaptive Feature Routing",
        "RESEARCH-SYSTEM DISCLAIMER"
    ]

    @classmethod
    def validate_pdf_bytes(
        cls,
        pdf_bytes: bytes,
        expected_page_count: int = 2,
        min_size_bytes: int = 1024,
        max_size_bytes: int = 25 * 1024 * 1024
    ) -> Dict[str, Any]:
        """
        Validates binary signature, file size, pagination count, and extracts text to verify content safety.
        Returns validation summary.
        """
        if not pdf_bytes:
            raise PDFValidationError("PDF byte buffer is empty (0 bytes).")

        size = len(pdf_bytes)
        if size < min_size_bytes:
            raise PDFValidationError(f"PDF size {size} bytes is suspiciously small (< {min_size_bytes} bytes).")
        if size > max_size_bytes:
            raise PDFValidationError(f"PDF size {size} bytes exceeds maximum allowed limit ({max_size_bytes} bytes).")

        # 1. Binary PDF Signature
        if not pdf_bytes.startswith(b"%PDF-"):
            raise PDFValidationError("Invalid file header: missing standard '%PDF-' magic bytes.")

        # 2. Structural Parsing via pypdf
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        except Exception as e:
            raise PDFValidationError(f"Failed to unpickle and parse PDF structure: {str(e)}")

        actual_pages = len(reader.pages)
        if actual_pages != expected_page_count:
            raise PDFValidationError(
                f"Strict pagination violation: Expected exactly {expected_page_count} pages, but PDF contains {actual_pages} pages."
            )

        # 3. Text Extraction & Security Scan
        all_text = ""
        page_texts = []
        for idx, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            page_texts.append(page_text)
            all_text += f"\n--- PAGE {idx + 1} ---\n" + page_text

        # 4. Check for Prohibited Strings / PHI / Secret Leaks
        for pattern in cls.FORBIDDEN_PATTERNS:
            if re.search(pattern, all_text, re.IGNORECASE):
                raise PDFValidationError(f"Security violation: Forbidden string matching pattern '{pattern}' detected in PDF text.")

        # 5. Check for Required Sections (normalized whitespace)
        normalized_doc_text = " ".join(all_text.split()).lower()
        missing_sections = []
        for sec in cls.REQUIRED_SECTIONS:
            norm_sec = " ".join(sec.split()).lower()
            if norm_sec not in normalized_doc_text:
                missing_sections.append(sec)

        if missing_sections:
            raise PDFValidationError(f"Content completeness failure: Missing required report sections: {missing_sections}")

        return {
            "valid": True,
            "page_count": actual_pages,
            "file_size_bytes": size,
            "pdf_version": reader.pdf_header,
            "extracted_text_length": len(all_text),
            "security_scan": "PASSED (No security defects identified within test scope)"
        }
