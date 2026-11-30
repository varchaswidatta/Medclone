"""
Automated Unit Tests for Multi-Format Ingestion & Knowledge Base Service
"""

import io
import pytest
import numpy as np
from PIL import Image
import torch

from backend.ingestion.file_parsers import MedicalFileIngestionPipeline
from backend.knowledge_base.kb_service import ClinicalKnowledgeService


def test_standard_image_ingestion():
    pipeline = MedicalFileIngestionPipeline(target_size=(224, 224))
    
    # Create test PIL image
    img = Image.new("RGB", (300, 400), color=(100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    file_bytes = buf.getvalue()

    result = pipeline.ingest(file_bytes, filename="chest_xray.png")
    assert result["tensor_raw"].shape == (1, 3, 224, 224)
    assert result["img_np_rgb"].shape == (224, 224, 3)
    assert result["metadata"]["format"] == "PNG"


def test_knowledge_base_lookup():
    kb = ClinicalKnowledgeService()

    # Human lookups
    finding_pneumonia = kb.lookup(class_id=1, species="human")
    assert finding_pneumonia["diagnosis_name"] == "Bacterial Pneumonia"
    assert len(finding_pneumonia["common_pathogens"]["bacterial"]) > 0
    assert "Streptococcus pneumoniae (Pneumococcus)" in finding_pneumonia["common_pathogens"]["bacterial"]

    # Veterinary lookup
    finding_vet_hcm = kb.lookup(class_id=2, species="veterinary")
    assert "Feline Hypertrophic Cardiomyopathy" in finding_vet_hcm["diagnosis_name"]
    assert "MYBPC3" in finding_vet_hcm["typical_causes"][0]
