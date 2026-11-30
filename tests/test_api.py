"""
API Integration Tests for FastAPI Backend Server
"""

import pytest
from fastapi.testclient import TestClient
from backend.api.main import app

client = TestClient(app)


def test_api_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "online"
    assert data["model"] == "MedViTV2-Adaptive"


def test_api_samples():
    res = client.get("/api/samples")
    assert res.status_code == 200
    data = res.json()
    assert "samples" in data
    assert len(data["samples"]) > 0


def test_api_benchmark_stats():
    res = client.get("/api/benchmark-stats")
    assert res.status_code == 200
    data = res.json()
    assert "parameters" in data
    assert "gflops" in data
    assert "latency" in data
    assert "ablation_matrix" in data


def test_api_analyze_sample():
    res = client.post("/api/analyze", data={
        "sample_id": "sample_1",
        "species": "human",
        "degradation_type": "clean",
        "severity": "0"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert "diagnosis" in data
    assert "routing_telemetry" in data
    assert len(data["routing_telemetry"]["stages"]) == 4
    assert "visuals" in data
    assert "fused_cam" in data["visuals"]
    assert "local_cam" in data["visuals"]
    assert "global_cam" in data["visuals"]


def test_api_analyze_with_blur():
    res = client.post("/api/analyze", data={
        "sample_id": "sample_1",
        "species": "human",
        "degradation_type": "gaussian",
        "severity": "3"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["degradation"]["severity"] == 3


def test_api_generate_pdf_report():
    # First get an analysis result
    res_analysis = client.post("/api/analyze", data={
        "sample_id": "sample_1",
        "species": "human"
    })
    analysis_data = res_analysis.json()

    # Request PDF report
    res_pdf = client.post("/api/generate-report", json={
        "prediction_result": analysis_data,
        "metadata": analysis_data["metadata"]
    })
    assert res_pdf.status_code == 200
    assert res_pdf.headers["content-type"] == "application/pdf"
    assert len(res_pdf.content) > 1000  # valid non-empty PDF
