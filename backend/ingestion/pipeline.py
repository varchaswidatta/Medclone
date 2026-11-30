"""
High-Level Medical Image Ingestion Pipeline.
Orchestrates file security checks, format dispatch, canonical preprocessing,
Stage 1 StorageManager persistence, and Stage 1 Database Upload entity creation.
"""

from dataclasses import dataclass
from typing import Union, Optional, Dict, Any, BinaryIO
from sqlalchemy.orm import Session

from backend.ingestion.security import FileSecurityValidator
from backend.ingestion.raster_loader import RasterImageLoader
from backend.ingestion.dicom_loader import DicomImageLoader
from backend.ingestion.nifti_loader import NiftiImageLoader
from backend.ingestion.preprocessor import CanonicalImagePreprocessor, PreprocessedImage
from backend.ingestion.exceptions import (
    IngestionException,
    UnsupportedFileFormatException,
    CorruptedImageException
)
from backend.storage.storage_manager import storage_manager, StorageManager
from backend.database.repository import UploadRepository


@dataclass
class IngestionResult:
    """Complete result container for an ingested medical image."""
    preprocessed: PreprocessedImage
    sha256_hash: str
    detected_format: str
    upload_id: Optional[str] = None
    stored_file_path: Optional[str] = None
    file_size_bytes: int = 0
    storage_metadata: Optional[Dict[str, Any]] = None


class IngestionPipeline:
    """
    Unified entry point for medical image ingestion.
    Coordinates security validation, decoding, tensor preprocessing, storage, and database persistence.
    """
    def __init__(
        self,
        security_validator: Optional[FileSecurityValidator] = None,
        preprocessor: Optional[CanonicalImagePreprocessor] = None,
        storage: Optional[StorageManager] = None
    ):
        self.validator = security_validator or FileSecurityValidator()
        self.preprocessor = preprocessor or CanonicalImagePreprocessor()
        self.storage = storage or storage_manager

    def process(
        self,
        data: Union[bytes, bytearray, BinaryIO],
        filename: str = "image.png",
        benchmark_id: str = "pneumoniamnist",
        species: str = "human",
        case_id: Optional[str] = None,
        patient_id: str = "ANON-CASE",
        slice_strategy: str = "middle",
        slice_index: Optional[int] = None,
        persist_to_storage: bool = False,
        persist_to_db: bool = False,
        db_session: Optional[Session] = None
    ) -> IngestionResult:
        """
        Executes complete ingestion pipeline:
        1. Validates magic bytes, size limits, and sanitizes filename.
        2. Dispatches to format-specific loader (DICOM, NIfTI, Raster).
        3. Standardizes image via CanonicalImagePreprocessor.
        4. (Optional) Saves raw file in storage/uploads/ via StorageManager.
        5. (Optional) Creates Upload record in SQLAlchemy database.
        """
        # 1. Security & MIME validation
        file_bytes, detected_fmt = self.validator.validate_file(data, filename=filename)
        sha256 = self.validator.compute_sha256(file_bytes)
        file_size = len(file_bytes)

        # 2. Format-specific decoding
        if detected_fmt == "DICOM":
            img_np, raw_metadata = DicomImageLoader.load(file_bytes, filename=filename)
        elif detected_fmt == "NIFTI":
            img_np, raw_metadata = NiftiImageLoader.load(
                file_bytes,
                filename=filename,
                slice_strategy=slice_strategy,
                slice_index=slice_index
            )
        elif detected_fmt in ("PNG", "JPEG", "TIFF"):
            img_np, raw_metadata = RasterImageLoader.load(file_bytes, filename=filename)
        else:
            raise UnsupportedFileFormatException(f"Unsupported detected format: {detected_fmt}")

        raw_metadata["sha256_hash"] = sha256
        raw_metadata["original_filename"] = filename
        raw_metadata["species"] = species

        # 3. Canonical Preprocessing to [1, 3, 224, 224]
        preprocessed = self.preprocessor.preprocess(
            img_rgb_np=img_np,
            metadata=raw_metadata,
            benchmark_id=benchmark_id
        )

        stored_file_path = None
        storage_meta = None
        upload_id = None

        # 4. Optional Storage Persistence
        if persist_to_storage:
            storage_meta = self.storage.save_file(
                file_data=file_bytes,
                subfolder="uploads",
                original_filename=filename
            )
            stored_file_path = storage_meta["relative_path"]

        # 5. Optional Database Persistence
        if persist_to_db and db_session is not None:
            upload_record = UploadRepository.create(
                db=db_session,
                filename=filename,
                case_id=case_id,
                patient_id=patient_id,
                format_str=detected_fmt,
                species=species,
                modality=raw_metadata.get("modality", "Radiography"),
                body_part=raw_metadata.get("body_part", "Thorax"),
                file_path=stored_file_path,
                file_size_bytes=file_size,
                sha256_hash=sha256,
                mime_type=f"image/{detected_fmt.lower()}",
                is_dicom=(detected_fmt == "DICOM"),
                dicom_metadata=raw_metadata if detected_fmt == "DICOM" else None
            )
            upload_id = upload_record.id

        return IngestionResult(
            preprocessed=preprocessed,
            sha256_hash=sha256,
            detected_format=detected_fmt,
            upload_id=upload_id,
            stored_file_path=stored_file_path,
            file_size_bytes=file_size,
            storage_metadata=storage_meta
        )


# Global singleton instance
ingestion_pipeline = IngestionPipeline()
