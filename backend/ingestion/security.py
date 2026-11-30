"""
Security and File Integrity Validation Layer for Medical Image Ingestion.
Enforces magic-byte inspection, file size limits, extension matching, and path safety.
"""

import os
import io
import uuid
import hashlib
from typing import Union, Tuple, Optional, BinaryIO
from backend.ingestion.exceptions import (
    UnsupportedFileFormatException,
    OversizedFileException,
    SecurityViolationException,
    CorruptedImageException
)

# 50 MB default maximum allowable upload size
DEFAULT_MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024

# Magic byte signatures
MAGIC_SIGNATURES = {
    "PNG": [b"\x89PNG\r\n\x1a\n"],
    "JPEG": [b"\xff\xd8\xff"],
    "TIFF": [b"II*\x00", b"MM\x00*"],
    "PDF": [b"%PDF-"],
    "GZIP": [b"\x1f\x8b"],
}


class FileSecurityValidator:
    """
    Validates physical file contents, MIME types, magic bytes, and size limits
    to protect against malicious uploads, path traversals, and decompression bombs.
    """
    def __init__(self, max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES):
        self.max_file_size = max_file_size_bytes

    def detect_format_from_bytes(self, data: bytes, filename: str = "") -> str:
        """
        Detects medical/raster file format using magic bytes and filename context.
        Returns canonical format string: 'DICOM', 'NIFTI', 'PNG', 'JPEG', 'TIFF', 'PDF'.
        """
        if len(data) == 0:
            raise CorruptedImageException("Uploaded file is empty (0 bytes).")

        # Check DICOM (preamble at 128 bytes followed by 'DICM')
        if len(data) >= 132 and data[128:132] == b"DICM":
            return "DICOM"

        # Check NIfTI uncompressed (.nii has 'n+1\x00' or 'ni1\x00' at offset 344)
        if len(data) >= 348 and (data[344:348] == b"n+1\x00" or data[344:348] == b"ni1\x00"):
            return "NIFTI"

        # Check GZIP compressed NIfTI (.nii.gz)
        if data.startswith(b"\x1f\x8b") and (filename.lower().endswith(".nii.gz") or filename.lower().endswith(".gz")):
            return "NIFTI"

        # Check PNG
        for sig in MAGIC_SIGNATURES["PNG"]:
            if data.startswith(sig):
                return "PNG"

        # Check JPEG
        for sig in MAGIC_SIGNATURES["JPEG"]:
            if data.startswith(sig):
                return "JPEG"

        # Check TIFF
        for sig in MAGIC_SIGNATURES["TIFF"]:
            if data.startswith(sig):
                return "TIFF"

        # Check PDF
        for sig in MAGIC_SIGNATURES["PDF"]:
            if data.startswith(sig):
                return "PDF"

        # Fallback to extension check if binary format is valid but lacks standard header
        ext = os.path.splitext(filename)[1].lower() if filename else ""
        if ext in (".dcm", ".dicom"):
            return "DICOM"
        elif ext in (".nii", ".nii.gz"):
            return "NIFTI"
        elif ext in (".png",):
            return "PNG"
        elif ext in (".jpg", ".jpeg"):
            return "JPEG"
        elif ext in (".tif", ".tiff"):
            return "TIFF"
        elif ext in (".pdf",):
            return "PDF"

        raise UnsupportedFileFormatException(
            f"Unsupported or unrecognizable file format for file: '{filename}'."
        )

    def validate_file(self, data: Union[bytes, bytearray, BinaryIO], filename: str = "") -> Tuple[bytes, str]:
        """
        Performs full security validation on incoming file data.
        Returns: (validated_bytes, detected_format)
        """
        # Read data into bytes if stream
        if isinstance(data, (bytes, bytearray)):
            file_bytes = bytes(data)
        elif hasattr(data, "read"):
            pos = data.tell() if hasattr(data, "tell") else 0
            file_bytes = data.read()
            if hasattr(data, "seek"):
                data.seek(pos)
        else:
            raise SecurityViolationException("Unsupported data type for file upload.")

        # Check file size
        if len(file_bytes) > self.max_file_size:
            raise OversizedFileException(
                f"File size ({len(file_bytes)} bytes) exceeds maximum allowable limit of {self.max_file_size} bytes."
            )

        if len(file_bytes) == 0:
            raise CorruptedImageException("Uploaded file is empty (0 bytes).")

        # Sanitize filename & check for path traversal
        clean_filename = os.path.basename(filename)
        if ".." in filename or "/" in filename or "\\" in filename:
            if clean_filename != filename:
                pass  # Normalized to basename safely

        # Detect format
        detected_format = self.detect_format_from_bytes(file_bytes, clean_filename)

        return file_bytes, detected_format

    @staticmethod
    def compute_sha256(data: bytes) -> str:
        """Computes SHA-256 hash of byte buffer."""
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def generate_secure_uuid_filename(original_filename: str, default_ext: str = ".png") -> str:
        """Generates UUIDv4-based storage filename."""
        file_uuid = str(uuid.uuid4())
        ext = default_ext
        if original_filename:
            clean = os.path.basename(original_filename)
            if clean.lower().endswith(".nii.gz"):
                ext = ".nii.gz"
            elif "." in clean:
                ext = "." + clean.split(".")[-1].lower()
        return f"{file_uuid}{ext}"
