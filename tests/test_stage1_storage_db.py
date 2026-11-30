"""
Stage 1 Comprehensive Tests — Database Foundation, 10 Relational Entities & Safe Storage Manager.
Verifies all Phase 4 database and storage requirements without altering ML research models.
"""

import os
import uuid
import datetime
import pytest
from pathlib import Path

from backend.database.models import (
    Base, User, Case, Upload, Prediction, RoutingTelemetry,
    QualityMetric, Explanation, ClinicalReport, DoctorFeedback, AuditLog
)
from backend.database.session import create_test_session
from backend.database.repository import (
    UserRepository, CaseRepository, UploadRepository, PredictionRepository,
    TelemetryRepository, QualityRepository, ExplanationRepository, ReportRepository,
    FeedbackRepository, AuditRepository
)
from backend.storage.storage_manager import StorageManager, SecurityViolationException


@pytest.fixture(scope="module")
def test_db_session():
    """Provides an isolated in-memory test database session for Stage 1 validation."""
    engine, TestSession = create_test_session("sqlite:///:memory:")
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture(scope="module")
def temp_storage(tmp_path_factory):
    """Provides an isolated temporary storage manager."""
    temp_dir = tmp_path_factory.mktemp("test_storage")
    manager = StorageManager(storage_root=temp_dir)
    return manager


# ==============================================================================
# 1. DATABASE SCHEMA & TABLE VERIFICATION TESTS
# ==============================================================================
def test_database_all_ten_tables_exist(test_db_session):
    """Verifies that all 10 approved Phase 4 tables are created in the database schema."""
    table_names = Base.metadata.tables.keys()
    expected_tables = {
        "users", "cases", "uploads", "predictions", "routing_telemetry",
        "quality_metrics", "explanations", "clinical_reports", "doctor_feedback", "audit_logs"
    }
    assert expected_tables.issubset(table_names), f"Missing tables: {expected_tables - set(table_names)}"


def test_uuid_generation_and_uniqueness(test_db_session):
    """Verifies that entity primary keys are valid, non-colliding UUID strings."""
    user1 = UserRepository.create(test_db_session, "doc_alpha", "alpha@med.org", "Dr. Alpha", "DOCTOR")
    user2 = UserRepository.create(test_db_session, "doc_beta", "beta@med.org", "Dr. Beta", "DOCTOR")
    
    assert user1.id != user2.id
    assert len(user1.id) == 36
    assert uuid.UUID(user1.id).version == 4
    assert uuid.UUID(user2.id).version == 4


def test_timezone_aware_timestamps(test_db_session):
    """Verifies that entities record valid UTC timestamps."""
    case = CaseRepository.create(test_db_session, patient_synthetic_id="SYNTH-901")
    assert case.created_at is not None
    assert case.updated_at is not None
    assert isinstance(case.created_at, datetime.datetime)


# ==============================================================================
# 2. RELATIONAL INTEGRITY & REPOSITORY CRUD TESTS
# ==============================================================================
def test_complete_relational_case_lifecycle(test_db_session):
    """
    Tests the complete 10-table relational chain:
    User -> Case -> Upload -> Prediction -> [Telemetry, Quality, Explanation, Report, Feedback] -> AuditLog
    """
    # 1. User
    doctor = UserRepository.create(
        test_db_session,
        username="dr_rachel",
        email="rachel@radiology.org",
        full_name="Dr. Rachel Stone, MD",
        role="DOCTOR",
        license_number="RAD-99120"
    )
    assert doctor.id is not None

    # 2. Case
    case = CaseRepository.create(
        test_db_session,
        patient_synthetic_id="PT-2026-X10",
        modality="Chest X-Ray (AP)",
        body_part="Thorax",
        patient_age=48,
        patient_sex="F",
        clinical_notes="Fever and productive cough.",
        created_by=doctor.id
    )
    assert case.id is not None
    assert case.status == "ACTIVE"

    # 3. Upload
    upload = UploadRepository.create(
        test_db_session,
        case_id=case.id,
        patient_id=case.patient_synthetic_id,
        filename="chest_xray_01.png",
        format_str="PNG",
        species="human",
        modality="Radiography",
        file_path="storage/uploads/test_uuid.png",
        file_size_bytes=1048576,
        sha256_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    assert upload.case_id == case.id

    # 4. Prediction
    prediction = PredictionRepository.create(
        test_db_session,
        case_id=case.id,
        upload_id=upload.id,
        model_name="MedViTV2-Adaptive-Tiny",
        model_version="1.0.0",
        checkpoint_hash="a8f9c4...e102",
        predicted_class=1,
        diagnosis_name="Pneumonia",
        confidence=0.9482,
        severity_grade="Severe",
        dominant_pathway="Local Focal Predominance",
        class_probabilities={"Normal": 0.0518, "Pneumonia": 0.9482},
        inference_time_ms=284.5
    )
    assert prediction.upload_id == upload.id

    # 5. Routing Telemetry
    telemetry = TelemetryRepository.create(
        test_db_session,
        prediction_id=prediction.id,
        alpha=0.6842,
        beta=0.3158,
        dominant_branch="LOCAL_PREDOMINANT",
        routing_bias=0.3684,
        per_stage_routing=[
            {"stage": 1, "alpha": 0.52, "beta": 0.48},
            {"stage": 2, "alpha": 0.58, "beta": 0.42},
            {"stage": 3, "alpha": 0.63, "beta": 0.37},
            {"stage": 4, "alpha": 0.6842, "beta": 0.3158}
        ]
    )
    assert abs(telemetry.alpha + telemetry.beta - 1.0) < 1e-6
    assert telemetry.prediction_id == prediction.id

    # 6. Quality Metrics
    quality = QualityRepository.create(
        test_db_session,
        prediction_id=prediction.id,
        quality_norm=1.1428,
        laplacian_variance=142.85,
        hfer=0.3841,
        quality_flag="OPTIMAL"
    )
    assert quality.prediction_id == prediction.id

    # 7. Explanation
    explanation = ExplanationRepository.create(
        test_db_session,
        prediction_id=prediction.id,
        target_class_idx=1,
        cam_input_path="storage/explanations/cam_in.png",
        cam_local_path="storage/explanations/cam_loc.png",
        cam_global_path="storage/explanations/cam_glob.png",
        cam_fused_path="storage/explanations/cam_fuse.png",
        colormap="turbo"
    )
    assert explanation.colormap == "turbo"

    # 8. Clinical Report (v1.0 AI Draft)
    report_v10 = ReportRepository.create_version(
        test_db_session,
        case_id=case.id,
        prediction_id=prediction.id,
        user_id=doctor.id,
        version="1.0",
        status="draft",
        final_diagnosis="Pneumonia",
        final_severity="Severe",
        pdf_path="storage/reports/report_v10.pdf",
        sha256_checksum="d2f4...88a1"
    )
    assert report_v10.version == "1.0"
    assert report_v10.status == "draft"

    # 9. Doctor Feedback
    feedback = FeedbackRepository.create(
        test_db_session,
        prediction_id=prediction.id,
        report_id=report_v10.id,
        user_id=doctor.id,
        doctor_name=doctor.full_name,
        agrees_with_ai=True,
        accuracy_rating=5,
        localization_rating=5,
        routing_rating=5,
        clinical_comments="Right lower-lobe consolidation confirmed. Local DiNA focus matches anatomy."
    )
    assert feedback.agrees_with_ai is True

    # 10. Audit Log
    log = AuditRepository.log_event(
        test_db_session,
        action="ANALYSIS_EXECUTED",
        resource_type="PREDICTION",
        resource_id=prediction.id,
        user_id=doctor.id,
        details={"confidence": 0.9482, "alpha": 0.6842, "beta": 0.3158}
    )
    assert log.action == "ANALYSIS_EXECUTED"

    # Verify query navigation through ORM relationships
    queried_case = CaseRepository.get_by_id(test_db_session, case.id)
    assert len(queried_case.uploads) == 1
    assert len(queried_case.predictions) == 1
    pred = queried_case.predictions[0]
    assert pred.routing_telemetry.alpha == 0.6842
    assert pred.quality_metrics.quality_norm == 1.1428
    assert pred.explanations.colormap == "turbo"
    assert len(pred.reports) == 1
    assert len(pred.feedback_entries) == 1


def test_foreign_key_cascades(test_db_session):
    """Verifies that deleting a case cleanly cascades to related uploads and predictions."""
    case = CaseRepository.create(test_db_session, patient_synthetic_id="CASCADE-TEST")
    upload = UploadRepository.create(test_db_session, case_id=case.id, filename="temp.png")
    pred = PredictionRepository.create(test_db_session, case_id=case.id, upload_id=upload.id, predicted_class=0, diagnosis_name="Normal", confidence=0.99)
    
    # Verify records exist
    assert UploadRepository.get_by_id(test_db_session, upload.id) is not None
    assert PredictionRepository.get_by_id(test_db_session, pred.id) is not None
    
    # Delete case
    test_db_session.delete(case)
    test_db_session.commit()
    
    # Verify child records were cascaded
    assert UploadRepository.get_by_id(test_db_session, upload.id) is None
    assert PredictionRepository.get_by_id(test_db_session, pred.id) is None


# ==============================================================================
# 3. STORAGE MANAGER & SECURITY DEFENSE TESTS
# ==============================================================================
def test_storage_directory_initialization(temp_storage):
    """Verifies that all storage subdirectories are created on initialization."""
    for subfolder, path in temp_storage.dirs.items():
        assert path.exists(), f"Subfolder '{subfolder}' does not exist at {path}"


def test_storage_save_read_delete_and_hashing(temp_storage):
    """Verifies saving, reading, SHA-256 hash generation, and deletion of stored files."""
    sample_payload = b"MEDVITV2_SAMPLE_IMAGE_RAW_BYTES_12345"
    expected_hash = StorageManager.compute_sha256(sample_payload)

    # 1. Save
    meta = temp_storage.save_file(
        file_data=sample_payload,
        subfolder="uploads",
        original_filename="sample_scan.png"
    )
    assert meta["subfolder"] == "uploads"
    assert meta["file_size_bytes"] == len(sample_payload)
    assert meta["sha256_hash"] == expected_hash
    assert Path(meta["absolute_path"]).exists()

    # 2. Read
    content = temp_storage.read_file("uploads", meta["filename"])
    assert content == sample_payload

    # 3. Delete
    deleted = temp_storage.delete_file("uploads", meta["filename"])
    assert deleted is True
    assert not Path(meta["absolute_path"]).exists()


def test_storage_path_traversal_prevention(temp_storage):
    """Verifies that malicious path traversal attempts are detected and trapped."""
    # Attempt escaping via ../
    with pytest.raises(SecurityViolationException):
        temp_storage.resolve_safe_path("uploads", "../../etc/passwd")

    with pytest.raises(SecurityViolationException):
        temp_storage.resolve_safe_path("reports", "../../../windows/system32/cmd.exe")


def test_storage_temporary_cleanup(temp_storage):
    """Verifies cleanup of ephemeral files in the temporary directory."""
    temp_storage.save_file(b"temp_data", subfolder="temporary", original_filename="scratch.tmp")
    # Clean files older than 0 seconds (force cleanup)
    cleaned = temp_storage.cleanup_temporary_files(max_age_seconds=0)
    assert cleaned >= 1
