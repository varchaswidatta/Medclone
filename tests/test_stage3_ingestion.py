"""
Stage 3 Unit & Integration Tests: Medical Image Ingestion & Preprocessing Pipeline.
Validates raster formats (PNG, JPEG, TIFF), DICOM (MONOCHROME1/2, windowing), NIfTI (3D axial slicing),
security guards, canonical preprocessing, Stage 1 storage persistence, and database integration.
"""

import io
import os
import pytest
import numpy as np
from PIL import Image
import torch
import pydicom
from pydicom.dataset import Dataset, FileDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage
import nibabel as nib
import tempfile

from backend.ingestion.security import FileSecurityValidator
from backend.ingestion.raster_loader import RasterImageLoader
from backend.ingestion.dicom_loader import DicomImageLoader
from backend.ingestion.nifti_loader import NiftiImageLoader
from backend.ingestion.preprocessor import CanonicalImagePreprocessor
from backend.ingestion.pipeline import IngestionPipeline, IngestionResult
from backend.ingestion.exceptions import (
    UnsupportedFileFormatException,
    CorruptedImageException,
    InvalidDicomException,
    InvalidNiftiException,
    OversizedFileException
)
from backend.database.session import get_db_context
from backend.database.repository import UploadRepository, CaseRepository


@pytest.fixture
def sample_png_bytes():
    """Generates synthetic RGB PNG image bytes."""
    img = Image.new("RGB", (320, 240), color=(120, 160, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def sample_grayscale_png_bytes():
    """Generates synthetic grayscale PNG image bytes."""
    img = Image.new("L", (256, 256), color=128)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def sample_rgba_png_bytes():
    """Generates synthetic RGBA PNG image bytes with transparent background."""
    img = Image.new("RGBA", (200, 200), color=(255, 0, 0, 128))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def sample_jpeg_bytes():
    """Generates synthetic JPEG image bytes."""
    img = Image.new("RGB", (300, 300), color=(50, 100, 150))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def sample_tiff_bytes():
    """Generates synthetic TIFF image bytes."""
    img = Image.new("RGB", (180, 180), color=(80, 120, 160))
    buf = io.BytesIO()
    img.save(buf, format="TIFF")
    return buf.getvalue()


@pytest.fixture
def sample_dicom_monochrome2_bytes():
    """Creates synthetic DICOM file bytes with MONOCHROME2 and windowing tags."""
    file_meta = Dataset()
    file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    file_meta.MediaStorageSOPInstanceUID = "1.2.3.4.5.6.7"
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    ds = FileDataset("test.dcm", {}, file_meta=file_meta, preamble=b"\0" * 128)
    ds.is_little_endian = True
    ds.is_implicit_VR = False
    ds.file_meta = file_meta

    ds.Modality = "CR"
    ds.BodyPartExamined = "CHEST"
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.SamplesPerPixel = 1
    ds.Rows = 128
    ds.Columns = 128
    ds.BitsAllocated = 16
    ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 0
    ds.RescaleSlope = "1.0"
    ds.RescaleIntercept = "0.0"
    ds.WindowCenter = "500.0"
    ds.WindowWidth = "1000.0"

    # Synthetic chest X-ray pixel gradient
    arr = np.linspace(0, 1000, 128 * 128, dtype=np.uint16).reshape(128, 128)
    ds.PixelData = arr.tobytes()

    buf = io.BytesIO()
    pydicom.dcmwrite(buf, ds)
    return buf.getvalue()


@pytest.fixture
def sample_dicom_monochrome1_bytes():
    """Creates synthetic DICOM file bytes with MONOCHROME1 (inverted grayscale)."""
    file_meta = Dataset()
    file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    file_meta.MediaStorageSOPInstanceUID = "1.2.3.4.5.6.8"
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    ds = FileDataset("test_mono1.dcm", {}, file_meta=file_meta, preamble=b"\0" * 128)
    ds.is_little_endian = True
    ds.is_implicit_VR = False
    ds.file_meta = file_meta

    ds.Modality = "DX"
    ds.BodyPartExamined = "THORAX"
    ds.PhotometricInterpretation = "MONOCHROME1"
    ds.SamplesPerPixel = 1
    ds.Rows = 64
    ds.Columns = 64
    ds.BitsAllocated = 16
    ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 0
    ds.RescaleSlope = 1.0
    ds.RescaleIntercept = 0.0

    arr = np.full((64, 64), fill_value=500, dtype=np.uint16)
    ds.PixelData = arr.tobytes()

    buf = io.BytesIO()
    pydicom.dcmwrite(buf, ds)
    return buf.getvalue()



@pytest.fixture
def sample_nifti_3d_bytes():
    """Creates synthetic 3D NIfTI volume bytes."""
    data = np.zeros((32, 32, 10), dtype=np.float32)
    # Put high variance signal in slice 7
    data[:, :, 7] = np.random.RandomState(42).randn(32, 32) * 50.0 + 100.0
    img = nib.Nifti1Image(data, np.eye(4))

    with tempfile.NamedTemporaryFile(suffix=".nii", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        nib.save(img, tmp_path)
        with open(tmp_path, "rb") as f:
            nii_bytes = f.read()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return nii_bytes


# ==============================================================================
# 1. RASTER LOADER TESTS
# ==============================================================================

def test_raster_loader_png_rgb(sample_png_bytes):
    img_np, meta = RasterImageLoader.load(sample_png_bytes, filename="xray.png")
    assert img_np.shape == (240, 320, 3)
    assert img_np.dtype == np.uint8
    assert meta["channels"] == 3


def test_raster_loader_png_grayscale(sample_grayscale_png_bytes):
    img_np, meta = RasterImageLoader.load(sample_grayscale_png_bytes, filename="gray.png")
    assert img_np.shape == (256, 256, 3)
    assert meta["channels"] == 3
    # Check 3 channels are identical for grayscale
    assert np.array_equal(img_np[:, :, 0], img_np[:, :, 1])
    assert np.array_equal(img_np[:, :, 1], img_np[:, :, 2])


def test_raster_loader_rgba_transparency_handling(sample_rgba_png_bytes):
    img_np, meta = RasterImageLoader.load(sample_rgba_png_bytes, filename="alpha.png")
    assert img_np.shape == (200, 200, 3)
    assert img_np.dtype == np.uint8


def test_raster_loader_jpeg_and_tiff(sample_jpeg_bytes, sample_tiff_bytes):
    jpeg_np, _ = RasterImageLoader.load(sample_jpeg_bytes, filename="image.jpg")
    assert jpeg_np.shape == (300, 300, 3)

    tiff_np, _ = RasterImageLoader.load(sample_tiff_bytes, filename="micrograph.tif")
    assert tiff_np.shape == (180, 180, 3)


# ==============================================================================
# 2. DICOM LOADER TESTS
# ==============================================================================

def test_dicom_loader_monochrome2_with_windowing(sample_dicom_monochrome2_bytes):
    img_np, meta = DicomImageLoader.load(sample_dicom_monochrome2_bytes)
    assert img_np.shape == (128, 128, 3)
    assert img_np.dtype == np.uint8
    assert meta["is_dicom"] is True
    assert meta["modality"] == "CR"
    assert meta["window_center"] == 500.0
    assert meta["window_width"] == 1000.0


def test_dicom_loader_monochrome1_inversion(sample_dicom_monochrome1_bytes):
    img_np, meta = DicomImageLoader.load(sample_dicom_monochrome1_bytes)
    assert img_np.shape == (64, 64, 3)
    assert meta["photometric_interpretation"] == "MONOCHROME1"


def test_dicom_loader_rejects_missing_pixels():
    file_meta = Dataset()
    file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    file_meta.MediaStorageSOPInstanceUID = "1.2.3.4.5"
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    ds = FileDataset("missing_pixel.dcm", {}, file_meta=file_meta, preamble=b"\0" * 128)
    ds.is_little_endian = True
    ds.is_implicit_VR = False
    ds.file_meta = file_meta
    ds.Modality = "CT"

    buf = io.BytesIO()
    pydicom.dcmwrite(buf, ds)
    with pytest.raises(InvalidDicomException):
        DicomImageLoader.load(buf.getvalue())



# ==============================================================================
# 3. NIFTI LOADER TESTS
# ==============================================================================

def test_nifti_loader_middle_slice(sample_nifti_3d_bytes):
    img_np, meta = NiftiImageLoader.load(sample_nifti_3d_bytes, slice_strategy="middle")
    assert img_np.shape == (32, 32, 3)
    assert meta["total_slices"] == 10
    assert meta["selected_slice"] == 5  # 10 // 2


def test_nifti_loader_max_variance_slice(sample_nifti_3d_bytes):
    img_np, meta = NiftiImageLoader.load(sample_nifti_3d_bytes, slice_strategy="max_variance")
    assert img_np.shape == (32, 32, 3)
    assert meta["selected_slice"] == 7  # Slice 7 had the injected high variance


# ==============================================================================
# 4. CANONICAL PREPROCESSOR TESTS
# ==============================================================================

def test_canonical_preprocessor_output_contract():
    preprocessor = CanonicalImagePreprocessor()
    dummy_np = np.random.randint(0, 256, (350, 480, 3), dtype=np.uint8)
    meta = {"source_format": "PNG"}

    res = preprocessor.preprocess(dummy_np, metadata=meta, benchmark_id="pneumoniamnist")

    # Verify preprocessed container fields
    assert res.img_rgb_224_np.shape == (224, 224, 3)
    assert res.img_pil.size == (224, 224)
    assert res.tensor_raw.shape == (1, 3, 224, 224)
    assert res.tensor_raw.dtype == torch.float32
    assert (res.tensor_raw >= 0.0).all() and (res.tensor_raw <= 1.0).all()

    # Normalized tensor checks
    assert res.tensor_normalized.shape == (1, 3, 224, 224)
    assert res.tensor_normalized.dtype == torch.float32

    # InferenceInput checks
    assert res.inference_input.benchmark_id == "pneumoniamnist"
    assert res.inference_input.tensor.shape == (1, 3, 224, 224)


# ==============================================================================
# 5. SECURITY & VALIDATION TESTS
# ==============================================================================

def test_security_oversized_file_rejection():
    validator = FileSecurityValidator(max_file_size_bytes=1024)  # 1 KB limit
    big_bytes = b"\x00" * 2048
    with pytest.raises(OversizedFileException):
        validator.validate_file(big_bytes, filename="big.png")


def test_security_empty_file_rejection():
    validator = FileSecurityValidator()
    with pytest.raises(CorruptedImageException):
        validator.validate_file(b"", filename="empty.png")


def test_security_unsupported_format_rejection():
    validator = FileSecurityValidator()
    garbage = b"SOME_RANDOM_EXECUTABLE_OR_TEXT_DATA_12345"
    with pytest.raises(UnsupportedFileFormatException):
        validator.validate_file(garbage, filename="virus.exe")


# ==============================================================================
# 6. HIGH-LEVEL INGESTION PIPELINE & DB INTEGRATION
# ==============================================================================

def test_ingestion_pipeline_end_to_end(sample_png_bytes):
    pipeline = IngestionPipeline()
    result = pipeline.process(
        data=sample_png_bytes,
        filename="patient_chest.png",
        benchmark_id="pneumoniamnist",
        species="human",
        persist_to_storage=True
    )

    assert isinstance(result, IngestionResult)
    assert result.detected_format == "PNG"
    assert len(result.sha256_hash) == 64
    assert result.stored_file_path is not None
    assert result.preprocessed.tensor_normalized.shape == (1, 3, 224, 224)


def test_ingestion_pipeline_db_persistence(sample_dicom_monochrome2_bytes):
    pipeline = IngestionPipeline()
    with get_db_context() as db:
        # Create a test case
        test_case = CaseRepository.create(
            db=db,
            patient_synthetic_id="TEST-INGEST-CASE-01",
            modality="Radiography",
            body_part="Thorax"
        )

        result = pipeline.process(
            data=sample_dicom_monochrome2_bytes,
            filename="chest_study.dcm",
            benchmark_id="pneumoniamnist",
            case_id=test_case.id,
            persist_to_storage=True,
            persist_to_db=True,
            db_session=db
        )

        assert result.upload_id is not None

        # Verify record in DB
        db_upload = UploadRepository.get_by_id(db, result.upload_id)
        assert db_upload is not None
        assert db_upload.case_id == test_case.id
        assert db_upload.format == "DICOM"
        assert db_upload.is_dicom is True
        assert db_upload.sha256_hash == result.sha256_hash
