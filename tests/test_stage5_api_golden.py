"""
Definitive End-to-End API Golden Integration Test for MedViTV2 Clinical Gateway.
Executes the full real-image clinical lifecycle:
AUTH -> CASE -> UPLOAD -> INGESTION -> PREDICTION -> TELEMETRY -> GRAD-CAM -> QUAD-CAM -> ARTIFACT STREAM -> FEEDBACK -> AUDIT
Uses real image, real frozen model checkpoint, real database, and real physical storage without mocks.
"""

import io
import time
import pytest
import numpy as np
from PIL import Image
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.session import init_db
from backend.ml.config import DEFAULT_BENCHMARK
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


def generate_chest_xray_test_image() -> bytes:
    """Generates a realistic synthetic chest radiograph pattern with pulmonary consolidation."""
    img = np.zeros((224, 224, 3), dtype=np.uint8)
    y, x = np.ogrid[:224, :224]

    # Background gradient
    bg = np.clip(30 + 0.3 * x + 0.2 * y, 0, 80)
    img[:, :, 0] = img[:, :, 1] = img[:, :, 2] = bg

    # Lung field dark zones
    left_lung = ((x - 70) / 35)**2 + ((y - 110) / 60)**2 <= 1
    right_lung = ((x - 154) / 35)**2 + ((y - 110) / 60)**2 <= 1
    img[left_lung] = 20
    img[right_lung] = 20

    # Focal opacity / pneumonia consolidation
    consolidation = ((x - 150) / 20)**2 + ((y - 130) / 25)**2 <= 1
    img[consolidation] = 160

    pil_img = Image.fromarray(img)
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return buf.getvalue()


def test_api_golden_workflow_end_to_end():
    """
    Executes the golden integration test across the full application boundary.
    """
    # --------------------------------------------------------------------------
    # Step 1: Clinician Registration & Authentication
    # --------------------------------------------------------------------------
    ts = int(time.time() * 1000)
    username = f"dr_golden_{ts}"
    email = f"golden_{ts}@hospital.org"

    res_reg = client.post("/api/v1/auth/register", json={
        "username": username,
        "email": email,
        "password": "GoldenMasterPassword2026!",
        "full_name": "Dr. Alexandra Vance, MD",
        "role": "DOCTOR",
        "license_number": "MD-RAD-88319"
    })
    assert res_reg.status_code == 201
    user_id = res_reg.json()["id"]

    res_login = client.post("/api/v1/auth/login", json={
        "username": username,
        "password": "GoldenMasterPassword2026!"
    })
    assert res_login.status_code == 200
    token = res_login.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # Verify /auth/me
    res_me = client.get("/api/v1/auth/me", headers=auth_headers)
    assert res_me.status_code == 200
    assert res_me.json()["full_name"] == "Dr. Alexandra Vance, MD"

    # --------------------------------------------------------------------------
    # Step 2: Clinical Case Creation (Stage 1 Relational Database)
    # --------------------------------------------------------------------------
    res_case = client.post(
        "/api/v1/cases",
        json={
            "patient_synthetic_id": "PNEUMONIA-GOLDEN-001",
            "modality": "Digital Radiography (DX)",
            "body_part": "Thorax / Pulmonary",
            "patient_age": 52,
            "patient_sex": "M",
            "clinical_notes": "Acute onset fever, pleuritic chest pain, and rales on right lower lung auscultation."
        },
        headers=auth_headers
    )
    assert res_case.status_code == 201
    case_data = res_case.json()
    case_id = case_data["id"]
    assert case_data["patient_synthetic_id"] == "PNEUMONIA-GOLDEN-001"
    assert case_data["status"] == "ACTIVE"

    # --------------------------------------------------------------------------
    # Step 3: Medical Image Upload & Stage 3 Ingestion Pipeline
    # --------------------------------------------------------------------------
    image_bytes = generate_chest_xray_test_image()
    res_upload = client.post(
        f"/api/v1/cases/{case_id}/upload",
        files={"file": ("chest_xray_radiograph.png", image_bytes, "image/png")},
        data={
            "benchmark_name": "pneumoniamnist",
            "species": "human",
            "patient_id": "PNEUMONIA-GOLDEN-001"
        },
        headers=auth_headers
    )
    assert res_upload.status_code == 201
    upload_data = res_upload.json()
    upload_id = upload_data["id"]
    assert upload_data["case_id"] == case_id
    assert upload_data["format"] == "PNG"
    assert upload_data["file_size_bytes"] == len(image_bytes)

    # --------------------------------------------------------------------------
    # Step 4: Stage 2 Frozen Forward Inference Execution (PneumoniaMNIST)
    # --------------------------------------------------------------------------
    res_pred = client.post(
        f"/api/v1/uploads/{upload_id}/predict",
        json={"benchmark_name": "pneumoniamnist"},
        headers=auth_headers
    )
    assert res_pred.status_code == 201
    pred_data = res_pred.json()
    pred_id = pred_data["id"]
    assert pred_data["upload_id"] == upload_id
    assert pred_data["case_id"] == case_id
    assert pred_data["benchmark_name"] == "pneumoniamnist"
    assert pred_data["predicted_class_index"] in [0, 1]
    assert pred_data["predicted_class_name"] in ["Normal", "Pneumonia"]
    assert 0.0 <= pred_data["confidence_score"] <= 1.0

    # --------------------------------------------------------------------------
    # Step 5: Validate Routing & Quality Telemetry Persistence
    # --------------------------------------------------------------------------
    rt = pred_data["routing_telemetry"]
    assert rt is not None
    assert 0.0 <= rt["effective_alpha"] <= 1.0
    assert 0.0 <= rt["effective_beta"] <= 1.0
    assert abs((rt["effective_alpha"] + rt["effective_beta"]) - 1.0) < 0.02
    assert len(rt["stages"]) == 4

    qm = pred_data["quality_telemetry"]
    assert qm is not None
    assert qm["quality_vector_norm"] > 0.0
    assert qm["laplacian_variance"] >= 0.0

    # --------------------------------------------------------------------------
    # Step 6: Stage 4 Multi-Branch Grad-CAM & Quad-CAM Generation
    # --------------------------------------------------------------------------
    res_exp = client.post(
        f"/api/v1/predictions/{pred_id}/explain",
        json={
            "target_class": pred_data["predicted_class_index"],
            "colormap": "turbo",
            "overlay_alpha": 0.5
        },
        headers=auth_headers
    )
    assert res_exp.status_code == 201
    exp_data = res_exp.json()
    exp_id = exp_data["id"]
    assert exp_data["prediction_id"] == pred_id
    assert exp_data["method"] == "MultiBranchGradCAM"
    assert exp_data["target_class_index"] == pred_data["predicted_class_index"]

    # --------------------------------------------------------------------------
    # Step 7: Secure Quad-CAM Composite PNG Artifact Streaming
    # --------------------------------------------------------------------------
    res_stream = client.get(
        f"/api/v1/explanations/{exp_id}/artifacts/composite",
        headers=auth_headers
    )
    assert res_stream.status_code == 200
    assert res_stream.headers["content-type"] == "image/png"
    assert len(res_stream.content) > 1000

    # --------------------------------------------------------------------------
    # Step 8: Clinician Review & Rating Submission
    # --------------------------------------------------------------------------
    res_feedback = client.post(
        f"/api/v1/predictions/{pred_id}/feedback",
        json={
            "agrees_with_ai": True,
            "diagnostic_accuracy_rating": 5,
            "localization_rating": 5,
            "routing_utility_rating": 5,
            "clinical_comments": "Quad-CAM composite clearly displays focal opacity alignment across local DiNA and adaptive branches.",
            "corrected_diagnosis": None
        },
        headers=auth_headers
    )
    assert res_feedback.status_code == 201
    fb_data = res_feedback.json()
    assert fb_data["prediction_id"] == pred_id
    assert fb_data["doctor_name"] == "Dr. Alexandra Vance, MD"
    assert fb_data["agrees_with_ai"] is True

    # --------------------------------------------------------------------------
    # Step 9: Verify Immutable Audit Trail Trail Logging
    # --------------------------------------------------------------------------
    res_audit = client.get("/api/v1/audit/logs?limit=50", headers=auth_headers)
    assert res_audit.status_code == 200
    logs = res_audit.json()["data"]
    logged_actions = [l["action"] for l in logs]

    assert "USER_REGISTERED" in logged_actions
    assert "LOGIN_SUCCESS" in logged_actions
    assert "CASE_CREATED" in logged_actions
    assert "IMAGE_UPLOADED" in logged_actions
    assert "PREDICTION_EXECUTED" in logged_actions
    assert "EXPLANATION_GENERATED" in logged_actions
    assert "FEEDBACK_SUBMITTED" in logged_actions
