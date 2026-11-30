"""
Medical Image Ingestion Package.
Provides secure ingestion for DICOM, NIfTI, TIFF, JPEG, and PNG medical images,
standardizing inputs to the canonical (1, 3, 224, 224) model tensor contract.
"""

from backend.ingestion.exceptions import (
    IngestionException,
    UnsupportedFileFormatException,
    CorruptedImageException,
    InvalidDicomException,
    InvalidNiftiException,
    OversizedFileException,
    SecurityViolationException,
    PreprocessingContractException,
)
from backend.ingestion.security import FileSecurityValidator
from backend.ingestion.raster_loader import RasterImageLoader
from backend.ingestion.dicom_loader import DicomImageLoader
from backend.ingestion.nifti_loader import NiftiImageLoader
from backend.ingestion.preprocessor import CanonicalImagePreprocessor, PreprocessedImage
from backend.ingestion.pipeline import IngestionPipeline, IngestionResult, ingestion_pipeline
from backend.ingestion.file_parsers import MedicalFileIngestionPipeline

__all__ = [
    "IngestionException",
    "UnsupportedFileFormatException",
    "CorruptedImageException",
    "InvalidDicomException",
    "InvalidNiftiException",
    "OversizedFileException",
    "SecurityViolationException",
    "PreprocessingContractException",
    "FileSecurityValidator",
    "RasterImageLoader",
    "DicomImageLoader",
    "NiftiImageLoader",
    "CanonicalImagePreprocessor",
    "PreprocessedImage",
    "IngestionPipeline",
    "IngestionResult",
    "ingestion_pipeline",
    "MedicalFileIngestionPipeline",
]
