"""
Comprehensive Stage 5 Unit and Integration Tests for MedViTV2 API Gateway.
Tests all endpoints, authentication, RBAC, workflows, stability, parameter immutability,
and privacy sanitization.
"""

import io
import time
import pytest
import numpy as np
from PIL import Image
import torch
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.session import init_db, SessionLocal
from backend.database.models import User, Case, Upload, Prediction, Explanation, DoctorFeedback, AuditLog
from backend.services.auth_service import auth_service
from backend.ml.config import DEFAULT_BENCHMARK
from backend.ml.checkpoint_registry import CHECKPOINT_REGISTRY
from backend.ml.inference_service import inference_service

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


def create_test_image_bytes(format_str="PNG", size=(224, 224), color=(100, 150, 200)) -> bytes:
    """Helper creating raw valid image bytes in memory."""
    img = Image.new("RGB", size, color=color)
    buf = io.BytesIO()
    img.save(buf, format=format_str)
    return buf.getvalue()


# ==============================================================================
# 1. Health, Liveness, and Readiness Endpoints
# ==============================================================================
def test_health_endpoints():
    res_health = client.get("/health")
    assert res_health.status_code == 200
    data = res_health.json()
    assert data["status"] == "online"
    assert data["model"] == "MedViTV2-Adaptive"

    res_live = client.get("/health/live")
    assert res_live.status_code == 200
    assert res_live.json()["status"] == "alive"

    res_ready = client.get("/health/ready")
    assert res_ready.status_code == 200
    ready_data = res_ready.json()
    assert ready_data["status"] == "ready"
    assert ready_data["database_connected"] is True
    assert ready_data["storage_operational"] is True
    assert ready_data["flagship_checkpoint_verified"] is True
    assert ready_data["default_benchmark"] == "pneumoniamnist"


# ==============================================================================
# 2. Authentication & RBAC (DOCTOR and ADMIN Roles)
# ==============================================================================
def test_authentication_workflow():
    # 1. Register clinician
    username = f"dr_smith_{int(time.time())}"
    email = f"smith_{int(time.time())}@hospital.org"
    res_reg = client.post("/api/v1/auth/register", json={
        "username": username,
        "email": email,
        "password": "SecurePassword123!",
        "full_name": "Dr. Sarah Smith, MD",
        "role": "DOCTOR",
        "license_number": "MED-90210"
    })
    assert res_reg.status_code == 201
    user_data = res_reg.json()
    assert user_data["username"] == username
    assert user_data["role"] == "DOCTOR"

    # 2. Attempt duplicate registration
    res_dup = client.post("/api/v1/auth/register", json={
        "username": username,
        "email": email,
        "password": "AnotherPassword123!",
        "full_name": "Duplicate User",
        "role": "DOCTOR"
    })
    assert res_dup.status_code == 409

    # 3. Login with valid credentials
    res_login = client.post("/api/v1/auth/login", json={
        "username": username,
        "password": "SecurePassword123!"
    })
    assert res_login.status_code == 200
    token_data = res_login.json()
    assert "access_token" in token_data
    token = token_data["access_token"]

    # 4. Login with invalid password
    res_bad = client.post("/api/v1/auth/login", json={
        "username": username,
        "password": "WrongPassword!"
    })
    assert res_bad.status_code == 401

    # 5. Access /auth/me with Bearer token
    res_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res_me.status_code == 200
    assert res_me.json()["username"] == username

    # 6. Access /auth/me without token
    res_unauth = client.get("/api/v1/auth/me")
    assert res_unauth.status_code == 401


# ==============================================================================
# 3. Case Management Lifecycle
# ==============================================================================
def test_case_management_workflow():
    # 1. Create Case
    res_create = client.post("/api/v1/cases", json={
        "patient_synthetic_id": "SYNTH-PATIENT-101",
        "modality": "Digital Radiography (DX)",
        "body_part": "Thorax",
        "patient_age": 45,
        "patient_sex": "F",
        "clinical_notes": "Presenting with productive cough and fever of 3 days duration."
    })
    assert res_create.status_code == 201
    case_data = res_create.json()
    case_id = case_data["id"]
    assert case_data["patient_synthetic_id"] == "SYNTH-PATIENT-101"
    assert case_data["status"] == "ACTIVE"

    # 2. Query Case by ID
    res_get = client.get(f"/api/v1/cases/{case_id}")
    assert res_get.status_code == 200
    assert res_get.json()["id"] == case_id

    # 3. Update Case Status
    res_patch = client.patch(f"/api/v1/cases/{case_id}/status", json={
        "status": "REVIEWED",
        "clinical_notes": "Confirmed clinical correlation with bilateral infiltrate."
    })
    assert res_patch.status_code == 200
    assert res_patch.json()["status"] == "REVIEWED"

    # 4. List Cases with pagination
    res_list = client.get("/api/v1/cases?limit=10&offset=0")
    assert res_list.status_code == 200
    list_data = res_list.json()
    assert list_data["status"] == "success"
    assert any(c["id"] == case_id for c in list_data["data"])

    # 5. Non-existent Case returns 404
    res_missing = client.get("/api/v1/cases/00000000-0000-0000-0000-000000000000")
    assert res_missing.status_code == 404


# ==============================================================================
# 4. Secure Image Upload & Validation
# ==============================================================================
def test_upload_security_and_formats():
    # Create a parent case
    res_case = client.post("/api/v1/cases", json={"patient_synthetic_id": "UPLOAD-TEST-01"})
    case_id = res_case.json()["id"]

    # 1. Valid PNG upload bound to case
    png_bytes = create_test_image_bytes(format_str="PNG")
    res_up = client.post(
        f"/api/v1/cases/{case_id}/upload",
        files={"file": ("test_chest.png", png_bytes, "image/png")},
        data={"benchmark_name": "pneumoniamnist", "species": "human"}
    )
    assert res_up.status_code == 201
    up_data = res_up.json()
    assert up_data["case_id"] == case_id
    assert up_data["format"] == "PNG"
    assert up_data["file_size_bytes"] > 0
    assert "file_path" not in up_data  # Internal path stripped

    upload_id = up_data["id"]

    # 2. Retrieve Upload details
    res_get_up = client.get(f"/api/v1/uploads/{upload_id}")
    assert res_get_up.status_code == 200
    assert res_get_up.json()["id"] == upload_id

    # 3. Direct upload without case
    res_dir = client.post(
        "/api/v1/uploads",
        files={"file": ("direct_scan.png", png_bytes, "image/png")},
        data={"benchmark_name": "pneumoniamnist"}
    )
    assert res_dir.status_code == 201
    assert res_dir.json()["case_id"] is None

    # 4. Reject empty file
    res_empty = client.post(
        "/api/v1/uploads",
        files={"file": ("empty.png", b"", "image/png")}
    )
    assert res_empty.status_code == 400

    # 5. Reject unsupported format / malicious extension disguise
    res_bad = client.post(
        "/api/v1/uploads",
        files={"file": ("script.exe", b"MZ_EXECUTABLE_HEADER_CONTENT_HERE", "application/octet-stream")}
    )
    assert res_bad.status_code in [400, 415]


# ==============================================================================
# 5. ML Forward Prediction & Telemetry
# ==============================================================================
def test_ml_prediction_and_telemetry():
    # Upload test image
    png_bytes = create_test_image_bytes(format_str="PNG")
    res_up = client.post(
        "/api/v1/uploads",
        files={"file": ("xray.png", png_bytes, "image/png")},
        data={"benchmark_name": "pneumoniamnist"}
    )
    upload_id = res_up.json()["id"]

    # 1. Execute Prediction on Flagship PneumoniaMNIST (Binary)
    res_pred = client.post(
        f"/api/v1/uploads/{upload_id}/predict",
        json={"benchmark_name": "pneumoniamnist"}
    )
    assert res_pred.status_code == 201
    pred_data = res_pred.json()
    pred_id = pred_data["id"]
    assert pred_data["benchmark_name"] == "pneumoniamnist"
    assert pred_data["predicted_class_index"] in [0, 1]
    assert pred_data["predicted_class_name"] in ["Normal", "Pneumonia"]
    assert 0.0 <= pred_data["confidence_score"] <= 1.0
    assert "Normal" in pred_data["probabilities"]
    assert "Pneumonia" in pred_data["probabilities"]
    assert pred_data["inference_time_ms"] > 0.0

    # 2. Verify Routing Telemetry
    rt = pred_data["routing_telemetry"]
    assert rt is not None
    assert 0.0 <= rt["effective_alpha"] <= 1.0
    assert 0.0 <= rt["effective_beta"] <= 1.0
    assert abs((rt["effective_alpha"] + rt["effective_beta"]) - 1.0) < 0.02
    assert len(rt["stages"]) == 4

    # 3. Verify Quality Telemetry
    qm = pred_data["quality_telemetry"]
    assert qm is not None
    assert qm["quality_vector_norm"] > 0.0
    assert qm["laplacian_variance"] >= 0.0

    # 4. Retrieve Prediction via GET
    res_get_pred = client.get(f"/api/v1/predictions/{pred_id}")
    assert res_get_pred.status_code == 200
    assert res_get_pred.json()["id"] == pred_id

    # 5. Retrieve isolated telemetry
    res_telem = client.get(f"/api/v1/predictions/{pred_id}/telemetry")
    assert res_telem.status_code == 200
    assert "routing_telemetry" in res_telem.json()


# ==============================================================================
# 6. Multi-Branch Grad-CAM & Quad-CAM Explainability
# ==============================================================================
def test_explainability_and_artifacts():
    # Upload & Predict
    png_bytes = create_test_image_bytes(format_str="PNG")
    res_up = client.post(
        "/api/v1/uploads",
        files={"file": ("explain_scan.png", png_bytes, "image/png")},
        data={"benchmark_name": "pneumoniamnist"}
    )
    upload_id = res_up.json()["id"]

    res_pred = client.post(
        f"/api/v1/uploads/{upload_id}/predict",
        json={"benchmark_name": "pneumoniamnist"}
    )
    pred_id = res_pred.json()["id"]

    # 1. Trigger Multi-Branch Grad-CAM
    res_exp = client.post(
        f"/api/v1/predictions/{pred_id}/explain",
        json={"colormap": "turbo", "overlay_alpha": 0.5}
    )
    assert res_exp.status_code == 201
    exp_data = res_exp.json()
    exp_id = exp_data["id"]
    assert exp_data["prediction_id"] == pred_id
    assert exp_data["method"] == "MultiBranchGradCAM"
    assert "artifacts" in exp_data
    assert "fused" in exp_data["artifacts"]
    assert "composite" in exp_data["artifacts"]

    # 2. Securely Stream Artifacts (Fused, Local, Global, Composite, Input)
    for art_type in ["fused", "local", "global", "composite", "input"]:
        res_art = client.get(f"/api/v1/explanations/{exp_id}/artifacts/{art_type}")
        assert res_art.status_code == 200
        assert res_art.headers["content-type"] == "image/png"
        assert len(res_art.content) > 100

    # 3. Invalid artifact type returns 404
    res_bad_art = client.get(f"/api/v1/explanations/{exp_id}/artifacts/non_existent_type")
    assert res_bad_art.status_code == 404

    # 4. Out-of-bounds target class returns 400
    res_bad_target = client.post(
        f"/api/v1/predictions/{pred_id}/explain",
        json={"target_class": 999}
    )
    assert res_bad_target.status_code == 400


# ==============================================================================
# 7. Doctor Review & Clinical Feedback
# ==============================================================================
def test_doctor_feedback_submission():
    # Setup prediction
    png_bytes = create_test_image_bytes(format_str="PNG")
    res_up = client.post("/api/v1/uploads", files={"file": ("fb_scan.png", png_bytes, "image/png")})
    res_pred = client.post(f"/api/v1/uploads/{res_up.json()['id']}/predict", json={"benchmark_name": "pneumoniamnist"})
    pred_id = res_pred.json()["id"]

    # 1. Submit Feedback
    res_fb = client.post(f"/api/v1/predictions/{pred_id}/feedback", json={
        "agrees_with_ai": True,
        "diagnostic_accuracy_rating": 5,
        "localization_rating": 4,
        "routing_utility_rating": 5,
        "clinical_comments": "Grad-CAM highlighted right lower lobe consolidation with high precision."
    })
    assert res_fb.status_code == 201
    fb_data = res_fb.json()
    assert fb_data["prediction_id"] == pred_id
    assert fb_data["agrees_with_ai"] is True
    assert fb_data["diagnostic_accuracy_rating"] == 5

    # 2. Retrieve feedback entries for prediction
    res_get_fb = client.get(f"/api/v1/predictions/{pred_id}/feedback")
    assert res_get_fb.status_code == 200
    assert len(res_get_fb.json()) >= 1


# ==============================================================================
# 8. Model Registry Discovery & Profiling
# ==============================================================================
def test_model_registry_discovery():
    # 1. List models
    res_models = client.get("/api/v1/models")
    assert res_models.status_code == 200
    models_list = res_models.json()
    assert len(models_list) == 6
    benchmark_ids = [m["benchmark_id"] for m in models_list]
    assert "pneumoniamnist" in benchmark_ids
    assert "dermamnist" in benchmark_ids
    assert "chestmnist" in benchmark_ids

    # 2. Get specific model info
    res_single = client.get("/api/v1/models/pneumoniamnist")
    assert res_single.status_code == 200
    p_info = res_single.json()
    assert p_info["task_type"] == "multiclass"
    assert p_info["num_classes"] == 2
    assert p_info["class_labels"] == ["Normal", "Pneumonia"]
    assert p_info["is_flagship"] is True

    # 3. Profiling stats
    res_stats = client.get("/api/benchmark-stats")
    assert res_stats.status_code == 200
    assert "parameters" in res_stats.json()


# ==============================================================================
# 9. Audit Trail Logging
# ==============================================================================
def test_audit_trail_logging():
    res_audit = client.get("/api/v1/audit/logs?limit=50")
    assert res_audit.status_code == 200
    audit_data = res_audit.json()
    assert audit_data["status"] == "success"
    assert len(audit_data["data"]) > 0
    actions = [log["action"] for log in audit_data["data"]]
    assert any(a in ["IMAGE_UPLOADED", "PREDICTION_EXECUTED", "CASE_CREATED", "USER_REGISTERED"] for a in actions)


# ==============================================================================
# 10. Stability, Concurrency & Model Weight Immutability
# ==============================================================================
def test_stability_and_parameter_immutability():
    """
    Executes 10 sequential inference requests and verifies that model weights
    remain 100% frozen and unmodified before and after API operations.
    """
    model, meta = inference_service.get_model("pneumoniamnist")

    # Record parameter checksum before API runs
    with torch.no_grad():
        initial_checksum = sum(p.sum().item() for p in model.parameters())

    png_bytes = create_test_image_bytes(format_str="PNG")
    res_up = client.post("/api/v1/uploads", files={"file": ("stress.png", png_bytes, "image/png")})
    upload_id = res_up.json()["id"]

    # 10 Sequential forward requests
    latencies = []
    for _ in range(10):
        t0 = time.perf_counter()
        res = client.post(f"/api/v1/uploads/{upload_id}/predict", json={"benchmark_name": "pneumoniamnist"})
        assert res.status_code == 201
        latencies.append((time.perf_counter() - t0) * 1000.0)

    # Trigger Grad-CAM
    pred_id = res.json()["id"]
    res_exp = client.post(f"/api/v1/predictions/{pred_id}/explain", json={"colormap": "turbo"})
    assert res_exp.status_code == 201

    # Verify model parameter checksum is identical
    with torch.no_grad():
        final_checksum = sum(p.sum().item() for p in model.parameters())

    assert abs(initial_checksum - final_checksum) < 1e-5, "Model parameters were mutated during inference or Grad-CAM!"
    assert np.mean(latencies) < 500.0, f"Average inference latency too high: {np.mean(latencies):.2f} ms"


# ==============================================================================
# 11. Request Correlation ID & Error Envelope Sanitization
# ==============================================================================
def test_correlation_id_and_sanitized_errors():
    # 1. Custom correlation ID is echoed
    custom_req_id = "test-correlation-uuid-9999"
    res = client.get("/health", headers={"X-Request-ID": custom_req_id})
    assert res.headers.get("X-Request-ID") == custom_req_id

    # 2. Auto-generated correlation ID on 404
    res_404 = client.get("/api/v1/cases/00000000-0000-0000-0000-000000000000")
    assert res_404.status_code == 404
    err_body = res_404.json()
    assert err_body["status"] == "error"
    assert "error" in err_body
    assert err_body["error"]["code"] == "NOT_FOUND"
    assert "request_id" in err_body["error"]
    assert "Traceback" not in str(err_body)
    assert "C:\\" not in str(err_body)
