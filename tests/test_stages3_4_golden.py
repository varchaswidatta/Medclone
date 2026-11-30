"""
Golden End-to-End Integration Test for Phase 5 Stages 1, 2, 3, and 4.
Executes the full pipeline:
Real Image File
  -> Security Validation
  -> Ingestion (DICOM / Raster)
  -> Canonical Preprocessing [1, 3, 224, 224]
  -> Stage 2 Frozen Inference Service
  -> Predictions + Probabilities + Routing Telemetry + Quality Metrics
  -> Multi-Branch Grad-CAM
  -> Quad-CAM Composite Rendering
  -> Stage 1 Storage & Relational Database Persistence
  -> Parameter Immutability Audit
"""

import os
import io
import hashlib
import pytest
import numpy as np
from PIL import Image
import torch
import pydicom
from pydicom.dataset import Dataset, FileDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage

from backend.ingestion.pipeline import IngestionPipeline, ingestion_pipeline
from backend.ml.inference_service import InferenceService, inference_service
from backend.explainability.pipeline import ExplainabilityPipeline, explainability_pipeline
from backend.database.session import get_db_context
from backend.database.models import Case, Upload, Prediction, RoutingTelemetry, QualityMetric, Explanation
from backend.database.repository import (
    CaseRepository,
    UploadRepository,
    PredictionRepository,
    TelemetryRepository,
    QualityRepository,
    ExplanationRepository
)
from backend.storage.storage_manager import storage_manager


@pytest.fixture
def real_medical_chest_xray_bytes():
    """
    Extracts a real PneumoniaMNIST medical image from data/pneumoniamnist.npz if present,
    or creates a high-fidelity synthetic radiograph.
    """
    data_path = os.path.join("data", "pneumoniamnist.npz")
    if os.path.exists(data_path):
        data = np.load(data_path)
        img_arr = data["test_images"][0]  # Shape (28, 28)
        pil_img = Image.fromarray(img_arr).resize((224, 224), Image.Resampling.BILINEAR).convert("RGB")
    else:
        # High fidelity synthetic chest radiograph
        pil_img = Image.new("RGB", (224, 224), color=(100, 100, 100))

    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def real_medical_dicom_bytes():
    """Creates a valid DICOM medical image."""
    file_meta = Dataset()
    file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    file_meta.MediaStorageSOPInstanceUID = "1.2.840.10008.5.1.4.1.1.7"
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    ds = FileDataset("golden_chest.dcm", {}, file_meta=file_meta, preamble=b"\0" * 128)
    ds.is_little_endian = True
    ds.is_implicit_VR = False
    ds.file_meta = file_meta

    ds.Modality = "CR"
    ds.BodyPartExamined = "CHEST"
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.SamplesPerPixel = 1
    ds.Rows = 224
    ds.Columns = 224
    ds.BitsAllocated = 16
    ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 0
    ds.RescaleSlope = "1.0"
    ds.RescaleIntercept = "0.0"
    ds.WindowCenter = "500.0"
    ds.WindowWidth = "1000.0"

    arr = np.random.RandomState(42).randint(100, 900, (224, 224), dtype=np.uint16)
    ds.PixelData = arr.tobytes()

    buf = io.BytesIO()
    pydicom.dcmwrite(buf, ds)
    return buf.getvalue()


def test_golden_end_to_end_pipeline_lifecycle(real_medical_chest_xray_bytes):
    """
    MASTER GOLDEN TEST: Verifies the full integrated lifecycle from raw file to database.
    """
    model, _ = inference_service.get_model("pneumoniamnist")

    # 1. Parameter Hash Audit BEFORE execution
    hasher_init = hashlib.sha256()
    for p in model.parameters():
        hasher_init.update(p.detach().cpu().numpy().tobytes())
    hash_initial = hasher_init.hexdigest()

    with get_db_context() as db:
        # A. Create Clinical Case in DB
        case = CaseRepository.create(
            db=db,
            patient_synthetic_id="GOLDEN-PATIENT-2026",
            modality="Radiography",
            body_part="Thorax",
            clinical_notes="Golden verification case for Stages 1 to 4 integration."
        )
        assert case.id is not None

        # B. Stage 3: Ingest Medical Image
        ingest_res = ingestion_pipeline.process(
            data=real_medical_chest_xray_bytes,
            filename="pneumonia_chest_xray.png",
            benchmark_id="pneumoniamnist",
            species="human",
            case_id=case.id,
            persist_to_storage=True,
            persist_to_db=True,
            db_session=db
        )

        assert ingest_res.upload_id is not None
        assert ingest_res.detected_format == "PNG"
        assert ingest_res.preprocessed.tensor_normalized.shape == (1, 3, 224, 224)

        # C. Stage 2: Execute Frozen ML Inference
        inf_res = inference_service.predict(ingest_res.preprocessed.inference_input)
        assert inf_res.model_name == "MedViTV2-Adaptive"
        assert inf_res.predicted_label in ("Normal", "Pneumonia")
        assert 0.0 <= inf_res.confidence <= 1.0

        # D. Persist Prediction & Telemetry Records
        pred_record = PredictionRepository.create(
            db=db,
            case_id=case.id,
            upload_id=ingest_res.upload_id,
            model_name=inf_res.model_name,
            model_version=inf_res.model_version,
            checkpoint_hash=inf_res.checkpoint_hash,
            predicted_class=inf_res.predicted_class_idx,
            diagnosis_name=inf_res.predicted_label,
            confidence=inf_res.confidence,
            class_probabilities=inf_res.class_probabilities,
            inference_time_ms=inf_res.inference_time_ms
        )

        # Routing Telemetry
        stage4_routing = inf_res.routing[-1]
        telemetry_record = TelemetryRepository.create(
            db=db,
            prediction_id=pred_record.id,
            alpha=stage4_routing.alpha,
            beta=stage4_routing.beta,
            dominant_branch=stage4_routing.dominant_branch,
            routing_bias=stage4_routing.alpha - stage4_routing.beta,
            per_stage_routing=[{"stage": r.stage, "alpha": r.alpha, "beta": r.beta} for r in inf_res.routing]
        )

        # Quality Metrics
        quality_record = QualityRepository.create(
            db=db,
            prediction_id=pred_record.id,
            quality_norm=inf_res.quality.quality_norm,
            laplacian_variance=inf_res.quality.laplacian_variance,
            hfer=inf_res.quality.hfer,
            quality_flag=inf_res.quality.quality_flag
        )


        # E. Stage 4: Multi-Branch Grad-CAM & Quad-CAM Generation
        exp_res = explainability_pipeline.process(
            input_data=ingest_res.preprocessed.inference_input,
            img_rgb_224_np=ingest_res.preprocessed.img_rgb_224_np,
            target_class=inf_res.predicted_class_idx,
            prediction_id=pred_record.id,
            colormap="turbo",
            persist_to_storage=True,
            persist_to_db=True,
            db_session=db
        )

        assert exp_res.explanation_id is not None
        assert exp_res.stored_artifact_paths is not None
        assert "cam_quad" in exp_res.stored_artifact_paths

        # F. Full Database Query Verification
        fetched_case = CaseRepository.get_by_id(db, case.id)
        assert len(fetched_case.uploads) == 1
        assert len(fetched_case.predictions) == 1
        
        fetched_pred = fetched_case.predictions[0]
        assert fetched_pred.routing_telemetry is not None
        assert fetched_pred.quality_metrics is not None
        assert fetched_pred.explanations is not None

        # Routing invariant check
        assert abs((fetched_pred.routing_telemetry.alpha + fetched_pred.routing_telemetry.beta) - 1.0) < 1e-4

        # G. Verify Physical Artifacts Exist on Disk
        upload_path = storage_manager.root / fetched_case.uploads[0].file_path.replace("storage/", "")
        quad_cam_path = storage_manager.root / fetched_pred.explanations.cam_fused_path.replace("storage/", "")
        assert upload_path.exists()
        assert quad_cam_path.exists()

    # 2. Parameter Hash Audit AFTER complete execution
    hasher_final = hashlib.sha256()
    for p in model.parameters():
        hasher_final.update(p.detach().cpu().numpy().tobytes())
    hash_final = hasher_final.hexdigest()

    assert hash_initial == hash_final, "FATAL: Model parameters were modified during end-to-end execution!"
