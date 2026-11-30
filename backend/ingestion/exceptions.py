"""
Domain Exception Hierarchy for Medical Image Ingestion & Preprocessing.
"""


class IngestionException(Exception):
    """Base exception for all ingestion-related errors."""
    pass


class UnsupportedFileFormatException(IngestionException):
    """Raised when an uploaded file format is not supported or not recognized."""
    pass


class CorruptedImageException(IngestionException):
    """Raised when an image file cannot be parsed or has damaged pixel data."""
    pass


class InvalidDicomException(IngestionException):
    """Raised when a DICOM file is malformed, missing pixel data, or has invalid tags."""
    pass


class InvalidNiftiException(IngestionException):
    """Raised when a NIfTI volume has invalid dimensions, corrupted headers, or slice errors."""
    pass


class OversizedFileException(IngestionException):
    """Raised when an uploaded file exceeds the configured maximum allowable size."""
    pass


class SecurityViolationException(IngestionException):
    """Raised when a path traversal, MIME mismatch, or malicious file structure is detected."""
    pass


class PreprocessingContractException(IngestionException):
    """Raised when preprocessed tensor does not satisfy the model input contract."""
    pass
