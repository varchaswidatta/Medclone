"""
Golden End-to-End Clinical Report Workflow Test for MedViTV2.
Executes the definitive full-lifecycle workflow:
Doctor Auth -> Case -> Upload -> Ingest -> Frozen ML Predict -> Multi-Branch Quad-CAM
-> Two-Page ReportLab PDF Generation -> pypdf Text Extraction & Validation -> Artifact Streaming
-> Diagnostic Feedback -> Admin Audit Trail Verification.
"""

import io
import time
import pytest
import pypdf
from PIL import Image
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.session import init_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


def test_stage6_golden_e2e_reporting_workflow():
    """
    Definitive end-to-end integration test validating the complete clinical workflow
    culminating in a publication-grade two-page PDF report.
    """
    # --------------------------------------------------------------------------
    # 1. Doctor Registration & Authentication
    # --------------------------------------------------------------------------
    ts = int(time.time() * 1000)
    doctor_username = f"dr_golden_{ts}"
    res_reg = client.post("/api/v1/auth/register", json={
        "username": doctor_username,
        "email": f"dr_golden_{ts}@hospital.org",
        "password": "GoldenPassword123!",
        "full_name": "Dr. Marcus Vance, MD",
        "role": "DOCTOR",
        "license_number": "MED-GOLDEN-007"
    })
    assert res_reg.status_code == 201

    res_login = client.post("/api/v1/auth/login", json={
        "username": doctor_username,
        "password": "GoldenPassword123!"
    })
    assert res_login.status_code == 200
    doctor_token = res_login.json()["access_token"]
    doctor_headers = {"Authorization": f"Bearer {doctor_token}"}

    # --------------------------------------------------------------------------
    # 2. Case Creation
    # --------------------------------------------------------------------------
    res_case = client.post(
        "/api/v1/cases/",
        json={"patient_synthetic_id": "SYNTH-PATIENT-GOLDEN", "notes": "Suspected bacterial pneumonia presentation."},
        headers=doctor_headers
    )
    assert res_case.status_code == 201
    case_id = res_case.json()["id"]

    # --------------------------------------------------------------------------
    # 3. Medical Image Upload
    # --------------------------------------------------------------------------
    img = Image.new("RGB", (224, 224), color=(140, 180, 220))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw_png_bytes = buf.getvalue()

    res_upload = client.post(
        f"/api/v1/cases/{case_id}/upload",
        files={"file": ("chest_golden.png", raw_png_bytes, "image/png")},
        data={"patient_id": "SYNTH-PATIENT-GOLDEN", "benchmark_name": "pneumoniamnist"},
        headers=doctor_headers
    )
    assert res_upload.status_code == 201
    upload_id = res_upload.json()["id"]

    # --------------------------------------------------------------------------
    # 4. Frozen ML Inference Execution (Stage 2)
    # --------------------------------------------------------------------------
    res_pred = client.post(
        f"/api/v1/uploads/{upload_id}/predict",
        json={"benchmark_name": "pneumoniamnist"},
        headers=doctor_headers
    )
    assert res_pred.status_code == 201
    prediction_id = res_pred.json()["id"]
    predicted_class = res_pred.json()["predicted_class_name"]
    confidence = res_pred.json()["confidence_score"]
    assert predicted_class in ["Normal", "Pneumonia"]


    # --------------------------------------------------------------------------
    # 5. Multi-Branch Grad-CAM Generation (Stage 4)
    # --------------------------------------------------------------------------
    res_exp = client.post(
        f"/api/v1/predictions/{prediction_id}/explain",
        json={"colormap": "turbo"},
        headers=doctor_headers
    )
    assert res_exp.status_code == 201
    explanation_id = res_exp.json()["id"]

    # --------------------------------------------------------------------------
    # 6. Two-Page ReportLab PDF Report Generation (Stage 6)
    # --------------------------------------------------------------------------
    t0 = time.perf_counter()
    res_report = client.post(
        "/api/v1/reports/generate",
        json={
            "prediction_id": prediction_id,
            "case_id": case_id,
            "doctor_notes": "Clinical consolidation observed in right lower lobe congruent with model prediction.",
            "status": "approved",
            "version": "1.0"
        },
        headers=doctor_headers
    )
    gen_duration = (time.perf_counter() - t0) * 1000.0
    assert res_report.status_code == 201
    report_data = res_report.json()
    report_id = report_data["id"]
    assert report_data["status"] == "approved"
    assert report_data["file_size_bytes"] > 1024
    assert report_data["sha256_checksum"] is not None

    # --------------------------------------------------------------------------
    # 7. Binary PDF Artifact Streaming & Text Extraction Assertions
    # --------------------------------------------------------------------------
    res_artifact = client.get(f"/api/v1/reports/{report_id}/artifact", headers=doctor_headers)
    assert res_artifact.status_code == 200
    assert res_artifact.headers["content-type"] == "application/pdf"
    pdf_bytes = res_artifact.content

    # Strict PDF Validation using pypdf
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) == 2, f"Expected exactly 2 pages, got {len(reader.pages)}"

    # Page 1 Text Extraction & Verification
    page1_text = " ".join(reader.pages[0].extract_text().split())
    assert "MEDVITV2 CLINICAL" in page1_text
    assert "SYNTH-PATIENT-GOLDEN" in page1_text
    assert predicted_class.upper() in page1_text
    assert "7,173,864" in page1_text  # Model D parameter count
    assert "3666b419" in page1_text  # SHA Checkpoint verification
    assert "Page 1 of 2" in page1_text

    # Page 2 Text Extraction & Verification
    page2_text = " ".join(reader.pages[1].extract_text().split())
    assert "Input-Adaptive Local" in page2_text
    assert "Simplex Check" in page2_text
    assert "Multi-Branch Class Activation Maps" in page2_text
    assert "RESEARCH-SYSTEM DISCLAIMER" in page2_text
    assert "not a clinically validated diagnosis" in page2_text
    assert "Page 2 of 2" in page2_text


    # --------------------------------------------------------------------------
    # 8. Doctor Diagnostic Feedback
    # --------------------------------------------------------------------------
    res_fb = client.post(
        f"/api/v1/predictions/{prediction_id}/feedback",
        json={
            "prediction_id": prediction_id,
            "case_id": case_id,
            "agrees_with_ai": True,
            "diagnostic_accuracy_rating": 5,
            "localization_rating": 5,
            "routing_utility_rating": 5,
            "clinical_comments": "Quad-CAM accurately localizes the consolidation."
        },
        headers=doctor_headers
    )
    assert res_fb.status_code == 201

    # --------------------------------------------------------------------------
    # 9. Admin Audit Trail Verification
    # --------------------------------------------------------------------------
    admin_username = f"admin_{ts}"
    client.post("/api/v1/auth/register", json={
        "username": admin_username,
        "email": f"admin_{ts}@hospital.org",
        "password": "AdminSecurePassword123!",
        "full_name": "Compliance Administrator",
        "role": "ADMIN"
    })
    admin_res_login = client.post("/api/v1/auth/login", json={
        "username": admin_username,
        "password": "AdminSecurePassword123!"
    })
    assert admin_res_login.status_code == 200
    admin_token = admin_res_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}


    audit_res = client.get("/api/v1/audit/logs", headers=admin_headers)
    assert audit_res.status_code == 200
    logs = audit_res.json()["data"]
    actions = [l["action"] for l in logs]
    assert "REPORT_GENERATED" in actions
    assert "REPORT_ARTIFACT_STREAMED" in actions
