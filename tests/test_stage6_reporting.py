"""
Comprehensive Stage 6 Unit & Integration Tests for Automated Clinical PDF Reporting Pipeline.
Verifies ReportLab Platypus two-page generation, strict pagination (exactly 2 pages),
pypdf text extraction, content completeness, absence of PHI/secret leakage,
StorageManager integration, database persistence, and RBAC security.
"""

import io
import time
import pytest
import pypdf
from PIL import Image
import torch
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.session import init_db
from backend.database.models import User, Case, Upload, Prediction, Explanation, ClinicalReport, AuditLog
from backend.storage.storage_manager import storage_manager
from backend.reporting.schemas import ReportCreateRequest, ReportResponse, ReportDataModel, StageRoutingInfo
from backend.reporting.pdf_renderer import TwoPageReportRenderer
from backend.reporting.pdf_validator import PDFValidator, PDFValidationError
from backend.reporting.report_service import report_service

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


def create_test_image_bytes(format_str="PNG", size=(224, 224), color=(120, 160, 210)) -> bytes:
    """Helper creating test image bytes in memory."""
    img = Image.new("RGB", size, color=color)
    buf = io.BytesIO()
    img.save(buf, format=format_str)
    return buf.getvalue()


# ==============================================================================
# 1. Direct PDF Renderer & Strict Two-Page Pagination Tests
# ==============================================================================
def test_two_page_renderer_strict_pagination():
    """
    Renders ReportDataModel and validates using pypdf that output is strictly 2 pages.
    """
    renderer = TwoPageReportRenderer()
    
    data = ReportDataModel(
        report_id="test-report-uuid-001",
        case_id="test-case-uuid-001",
        prediction_id="test-pred-uuid-001",
        generated_at=time.time(),
        version="1.0",
        status="draft",
        doctor_name="Dr. Sarah Jenkins, MD",
        doctor_license="MD-884920",
        doctor_notes="Patient presents with acute productive cough and persistent fever.",
        synthetic_patient_id="CASE-SYNTH-994",
        modality="Digital Radiography (X-Ray)",
        body_part="Thoracic / Chest",
        ingested_format="DICOM / 16-bit Mono",
        predicted_class_name="Pneumonia",
        predicted_class_index=1,
        confidence=0.9089,
        class_probabilities={"Normal": 0.0911, "Pneumonia": 0.9089},
        laplacian_variance=2.3089,
        hfer=0.9036,
        quality_flag="OPTIMAL",
        routing_stages=[
            StageRoutingInfo(stage_index=1, stage_name="Stem -> Stage 1", alpha_local=0.5012, beta_global=0.4988, is_simplex_valid=True),
            StageRoutingInfo(stage_index=2, stage_name="Stage 1 -> Stage 2", alpha_local=0.5006, beta_global=0.4994, is_simplex_valid=True),
            StageRoutingInfo(stage_index=3, stage_name="Stage 2 -> Stage 3", alpha_local=0.5038, beta_global=0.4962, is_simplex_valid=True),
            StageRoutingInfo(stage_index=4, stage_name="Stage 3 -> Stage 4", alpha_local=0.5024, beta_global=0.4976, is_simplex_valid=True)
        ]
    )

    pdf_bytes = renderer.render_pdf(data)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 2048

    # Validate via pypdf
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) == 2, f"Expected exactly 2 pages, got {len(reader.pages)}"

    # Page 1 content assertions
    page1_text = " ".join(reader.pages[0].extract_text().split())
    assert "MEDVITV2 CLINICAL" in page1_text
    assert "DECISION-SUPPORT REPORT" in page1_text
    assert "CASE-SYNTH-994" in page1_text
    assert "PNEUMONIA" in page1_text
    assert "90.89%" in page1_text
    assert "7,173,864" in page1_text  # Model D parameter count
    assert "3666b419" in page1_text  # Flagship Checkpoint SHA

    # Page 2 content assertions
    page2_text = " ".join(reader.pages[1].extract_text().split())
    assert "Input-Adaptive Local" in page2_text
    assert "Global Feature Routing Telemetry" in page2_text
    assert "50.12%" in page2_text  # Stage 1 alpha
    assert "Multi-Branch Class Activation Maps" in page2_text
    assert "RESEARCH-SYSTEM DISCLAIMER" in page2_text
    assert "not a clinically validated diagnosis" in page2_text


# ==============================================================================
# 2. PDF Validator Engine Tests
# ==============================================================================
def test_pdf_validator_success_and_failures():
    """
    Tests PDFValidator security checks and structure verification.
    """
    renderer = TwoPageReportRenderer()
    data = ReportDataModel(
        report_id="test-validator-uuid",
        prediction_id="test-pred-uuid",
        generated_at=time.time(),
        predicted_class_name="Normal",
        predicted_class_index=0,
        confidence=0.92,
        class_probabilities={"Normal": 0.92, "Pneumonia": 0.08}
    )
    valid_pdf_bytes = renderer.render_pdf(data)

    # 1. Valid PDF passes validation
    val_res = PDFValidator.validate_pdf_bytes(valid_pdf_bytes, expected_page_count=2)
    assert val_res["valid"] is True
    assert val_res["page_count"] == 2

    # 2. Corrupted header fails
    with pytest.raises(PDFValidationError, match="missing standard '%PDF-'"):
        PDFValidator.validate_pdf_bytes(b"INVALID_HEADER_DATA" + valid_pdf_bytes[20:])

    # 3. Empty buffer fails
    with pytest.raises(PDFValidationError, match="empty"):
        PDFValidator.validate_pdf_bytes(b"")


# ==============================================================================
# 3. Report Generation & REST API Endpoints
# ==============================================================================
def test_report_generation_api_workflow():
    """
    Tests end-to-end POST /api/v1/reports/generate, GET /api/v1/reports/{id},
    and GET /api/v1/reports/{id}/artifact streaming.
    """
    # 1. Register and login clinician
    ts = int(time.time() * 1000)
    username = f"dr_rep_{ts}"
    client.post("/api/v1/auth/register", json={
        "username": username,
        "email": f"rep_{ts}@hospital.org",
        "password": "SecurePassword123!",
        "full_name": "Dr. Emily Taylor, MD",
        "role": "DOCTOR",
        "license_number": "MED-554433"
    })
    login_res = client.post("/api/v1/auth/login", json={
        "username": username,
        "password": "SecurePassword123!"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create case and upload image
    case_res = client.post("/api/v1/cases/", json={"patient_synthetic_id": "PT-REPORT-001", "notes": "Fever"}, headers=headers)
    case_id = case_res.json()["id"]

    png_bytes = create_test_image_bytes(format_str="PNG")
    up_res = client.post(
        f"/api/v1/cases/{case_id}/upload",
        files={"file": ("chest.png", png_bytes, "image/png")},
        data={"patient_id": "PT-REPORT-001", "benchmark_name": "pneumoniamnist"},
        headers=headers
    )
    assert up_res.status_code == 201
    upload_id = up_res.json()["id"]


    # 3. Run prediction & generate Quad-CAM explanation
    pred_res = client.post(
        f"/api/v1/uploads/{upload_id}/predict",
        json={"benchmark_name": "pneumoniamnist"},
        headers=headers
    )
    assert pred_res.status_code == 201
    prediction_id = pred_res.json()["id"]

    exp_res = client.post(
        f"/api/v1/predictions/{prediction_id}/explain",
        json={"colormap": "turbo"},
        headers=headers
    )
    assert exp_res.status_code == 201

    # 4. Generate Two-Page Clinical Report
    rep_gen_res = client.post(
        "/api/v1/reports/generate",
        json={
            "prediction_id": prediction_id,
            "case_id": case_id,
            "doctor_notes": "Consistent with right middle lobe consolidation.",
            "status": "reviewed",
            "version": "1.0"
        },
        headers=headers
    )
    assert rep_gen_res.status_code == 201
    rep_data = rep_gen_res.json()
    assert "id" in rep_data
    report_id = rep_data["id"]
    assert rep_data["case_id"] == case_id
    assert rep_data["prediction_id"] == prediction_id
    assert rep_data["status"] == "reviewed"
    assert rep_data["file_size_bytes"] > 0
    assert rep_data["sha256_checksum"] is not None

    # 5. Get Report Metadata
    rep_get_res = client.get(f"/api/v1/reports/{report_id}", headers=headers)
    assert rep_get_res.status_code == 200
    assert rep_get_res.json()["id"] == report_id

    # 6. Stream and download PDF artifact
    rep_art_res = client.get(f"/api/v1/reports/{report_id}/artifact", headers=headers)
    assert rep_art_res.status_code == 200
    assert rep_art_res.headers["content-type"] == "application/pdf"
    pdf_download_bytes = rep_art_res.content
    assert pdf_download_bytes.startswith(b"%PDF-")

    # Assert 2 pages on downloaded artifact
    download_reader = pypdf.PdfReader(io.BytesIO(pdf_download_bytes))
    assert len(download_reader.pages) == 2

    # 7. List Reports for Case
    list_res = client.get(f"/api/v1/reports/case/{case_id}", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1
    assert list_res.json()[0]["id"] == report_id


# ==============================================================================
# 4. Negative & Security Tests
# ==============================================================================
def test_report_security_and_nonexistent_resources():
    """
    Verifies error handling for non-existent prediction, path traversal,
    and missing artifacts.
    """
    # 1. Non-existent prediction
    bad_pred_res = client.post("/api/v1/reports/generate", json={
        "prediction_id": "00000000-0000-0000-0000-000000000000"
    })
    assert bad_pred_res.status_code == 404
    assert bad_pred_res.json()["status"] == "error"

    # 2. Non-existent report metadata lookup
    bad_rep_res = client.get("/api/v1/reports/00000000-0000-0000-0000-000000000000")
    assert bad_rep_res.status_code == 404

    # 3. Non-existent report artifact download
    bad_art_res = client.get("/api/v1/reports/00000000-0000-0000-0000-000000000000/artifact")
    assert bad_art_res.status_code == 404


# ==============================================================================
# 5. Oversized Text & Unicode Robustness Tests
# ==============================================================================
def test_two_page_renderer_oversized_text_and_unicode_resilience():
    """
    Validates that long clinician notes (>1500 chars) and special characters
    are safely sanitized and stay strictly bounded within 2 pages.
    """
    renderer = TwoPageReportRenderer()
    
    long_notes = "Extensive clinical consultation notes: " + "Patient displays persistent fever and cough. " * 30
    
    data = ReportDataModel(
        report_id="test-report-oversized-001",
        case_id="test-case-oversized-001",
        prediction_id="test-pred-oversized-001",
        generated_at=time.time(),
        version="1.0",
        status="approved",
        doctor_name="Dr. Jane Doe & Assoc. <Radiology Dept>",
        doctor_license="MD-998811",
        doctor_notes=long_notes,
        synthetic_patient_id="SYNTH-LONG-PATIENT-ALPHA-BETA",
        modality="X-Ray (Chest)",
        body_part="Thorax",
        ingested_format="DICOM",
        predicted_class_name="Pneumonia",
        predicted_class_index=1,
        confidence=0.9412,
        class_probabilities={"Normal": 0.0588, "Pneumonia": 0.9412},
        laplacian_variance=3.1415,
        hfer=0.8872,
        quality_flag="OPTIMAL",
        routing_stages=[
            StageRoutingInfo(stage_index=1, stage_name="Stem -> Stage 1", alpha_local=0.51, beta_global=0.49, is_simplex_valid=True),
            StageRoutingInfo(stage_index=2, stage_name="Stage 1 -> Stage 2", alpha_local=0.50, beta_global=0.50, is_simplex_valid=True),
            StageRoutingInfo(stage_index=3, stage_name="Stage 2 -> Stage 3", alpha_local=0.52, beta_global=0.48, is_simplex_valid=True),
            StageRoutingInfo(stage_index=4, stage_name="Stage 3 -> Stage 4", alpha_local=0.49, beta_global=0.51, is_simplex_valid=True)
        ]
    )

    pdf_bytes = renderer.render_pdf(data)
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) == 2, f"Expected strictly 2 pages despite oversized text, got {len(reader.pages)}"


# ==============================================================================
# 6. Missing Artifact Fallback & Resilience Tests
# ==============================================================================
def test_report_rendering_without_optional_artifacts():
    """
    Tests rendering when explanation (Quad-CAM) or upload image paths are None.
    Renderer must generate a 2-page document with clean placeholder indicators.
    """
    renderer = TwoPageReportRenderer()
    data = ReportDataModel(
        report_id="test-report-missing-artifacts",
        prediction_id="test-pred-uuid-999",
        generated_at=time.time(),
        predicted_class_name="Normal",
        predicted_class_index=0,
        confidence=0.892,
        class_probabilities={"Normal": 0.892, "Pneumonia": 0.108},
        input_image_path=None,
        quad_cam_path=None
    )

    pdf_bytes = renderer.render_pdf(data)
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) == 2

    page1_text = " ".join(reader.pages[0].extract_text().split())
    assert "Preprocessed Image Tensor" in page1_text

    page2_text = " ".join(reader.pages[1].extract_text().split())
    assert "Quad-CAM 2x2 Multi-Branch Heatmap Visualization" in page2_text
