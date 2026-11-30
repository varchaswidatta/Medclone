"""
Unit and Integration Tests for Layer B Doctor Workflow, Database Persistence, and Email Delivery
"""

import pytest
from fastapi.testclient import TestClient
from backend.api.main import app
from backend.database.session import SessionLocal, init_db
from backend.database import crud

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


def test_database_case_ingestion_and_audit():
    # 1. Ingest sample case
    res = client.post("/api/analyze", data={
        "sample_id": "sample_1",
        "species": "human"
    })
    assert res.status_code == 200
    data = res.json()
    assert "identifiers" in data
    upload_id = data["identifiers"]["upload_id"]
    prediction_id = data["identifiers"]["prediction_id"]

    # 2. Check cases endpoint
    res_cases = client.get("/api/cases")
    assert res_cases.status_code == 200
    cases = res_cases.json()["cases"]
    assert len(cases) > 0
    assert any(c["upload_id"] == upload_id for c in cases)

    # 3. Create Doctor-Edited Version (v1.1)
    res_v11 = client.post("/api/reports/version", json={
        "prediction_id": prediction_id,
        "doctor_name": "Dr. Sarah Lin, MD",
        "doctor_license": "RAD-77124",
        "doctor_notes": "Correlated with clinical cough and fever; focal consolidation in right lower lobe verified.",
        "final_diagnosis": "Bacterial Lobar Pneumonia (Right Lower Lobe)",
        "final_severity": "Severe",
        "status": "reviewed"
    })
    assert res_v11.status_code == 200
    assert res_v11.json()["version"] == "1.1"
    assert res_v11.json()["report_status"] == "reviewed"

    # 4. Create Doctor-Approved Final Version (v2.0)
    res_v20 = client.post("/api/reports/version", json={
        "prediction_id": prediction_id,
        "doctor_name": "Dr. Sarah Lin, MD",
        "doctor_license": "RAD-77124",
        "doctor_notes": "Final signoff. Sputum culture and empiric antibiotic therapy initiated.",
        "final_diagnosis": "Bacterial Lobar Pneumonia (Right Lower Lobe)",
        "final_severity": "Severe",
        "status": "approved"
    })
    assert res_v20.status_code == 200
    assert res_v20.json()["version"] == "2.0"
    assert res_v20.json()["report_status"] == "approved"

    # 5. Submit Doctor Feedback
    res_fb = client.post("/api/feedback", json={
        "prediction_id": prediction_id,
        "doctor_name": "Dr. Sarah Lin, MD",
        "agrees_with_ai": True,
        "diagnostic_accuracy_rating": 5,
        "localization_rating": 5,
        "routing_utility_rating": 5,
        "clinical_comments": "Dynamic routing highlighted local texture boundaries accurately."
    })
    assert res_fb.status_code == 200
    assert res_fb.json()["status"] == "success"

    # 6. Fetch Full Case Audit Trail
    res_audit = client.get(f"/api/cases/{upload_id}/audit-trail")
    assert res_audit.status_code == 200
    audit = res_audit.json()
    assert audit["upload_id"] == upload_id
    pred_data = audit["predictions"][0]
    assert len(pred_data["reports"]) >= 3  # v1.0, v1.1, v2.0
    assert len(pred_data["feedback"]) >= 1


def test_email_dispatch_simulation():
    res_analysis = client.post("/api/analyze", data={
        "sample_id": "sample_1",
        "species": "human"
    })
    analysis_data = res_analysis.json()

    res_email = client.post("/api/reports/send-email", json={
        "recipient_email": "physician@hospital.org",
        "prediction_result": analysis_data,
        "doctor_name": "Dr. Sarah Lin, MD",
        "doctor_notes": "Attached official diagnostic report for your records.",
        "report_status": "approved"
    })
    assert res_email.status_code == 200
    email_res = res_email.json()
    assert email_res["recipient"] == "physician@hospital.org"
    assert email_res["status"] in ("sent", "simulated_sent")
