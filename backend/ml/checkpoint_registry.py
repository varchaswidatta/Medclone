"""
Checkpoint Registry & Metadata for MedViTV2 Inference Engine.
Registers all 6 verified benchmark checkpoints with authoritative SHA-256 hashes,
task types, and class labels.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from pathlib import Path
from backend.ml.config import CHECKPOINTS_DIR, MODEL_DIMS, MODEL_HEADS, MODEL_DILATIONS, MODEL_SR_RATIOS, MODEL_D_DEG


@dataclass(frozen=True)
class BenchmarkMetadata:
    benchmark_id: str
    display_name: str
    relative_path: str
    sha256_hash: str
    num_classes: int
    task_type: str  # multiclass | multilabel
    class_labels: List[str]
    dims: tuple = MODEL_DIMS
    heads: tuple = MODEL_HEADS
    dilations: tuple = MODEL_DILATIONS
    sr_ratios: tuple = MODEL_SR_RATIOS
    d_deg: int = MODEL_D_DEG

    @property
    def absolute_path(self) -> Path:
        return CHECKPOINTS_DIR / self.relative_path


CHECKPOINT_REGISTRY: Dict[str, BenchmarkMetadata] = {
    "pneumoniamnist": BenchmarkMetadata(
        benchmark_id="pneumoniamnist",
        display_name="PneumoniaMNIST (Chest X-Ray)",
        relative_path="medvitv2_adaptive_pneumoniamnist_best.pth",
        sha256_hash="3666b419d5c8213af1ed3dacc3dfd875675a2274a95d62d3348ba0dc560ece62",
        num_classes=2,
        task_type="multiclass",
        class_labels=["Normal", "Pneumonia"]
    ),
    "dermamnist": BenchmarkMetadata(
        benchmark_id="dermamnist",
        display_name="DermaMNIST (Dermatoscopy Lesions)",
        relative_path="medvitv2_adaptive_dermamnist_best.pth",
        sha256_hash="422eff0ca183b121ef7363519729fd7d72d8ffe46c422b379bd0fa05b19813e3",
        num_classes=7,
        task_type="multiclass",
        class_labels=[
            "Actinic Keratoses", "Basal Cell Carcinoma", "Benign Keratosis",
            "Dermatofibroma", "Melanoma", "Melanocytic Nevi", "Vascular Lesions"
        ]
    ),
    "chestmnist": BenchmarkMetadata(
        benchmark_id="chestmnist",
        display_name="ChestMNIST (Multi-Pathology Radiography)",
        relative_path="phase2b/chestmnist/medvitv2_adaptive_chestmnist_best.pth",
        sha256_hash="4e258ea91a46e5a798fa24b4b8e25c780bf0faa1d7d601505cc8e9338dcb1cf3",
        num_classes=14,
        task_type="multilabel",
        class_labels=[
            "Atelectasis", "Cardiomegaly", "Effusion", "Infiltration", "Mass",
            "Nodule", "Pneumonia", "Pneumothorax", "Consolidation", "Edema",
            "Emphysema", "Fibrosis", "Pleural Thickening", "Hernia"
        ]
    ),
    "retinamnist": BenchmarkMetadata(
        benchmark_id="retinamnist",
        display_name="RetinaMNIST (Diabetic Retinopathy Grade)",
        relative_path="phase2b/retinamnist/medvitv2_adaptive_retinamnist_best.pth",
        sha256_hash="c8d081eb959e12555cd5ab0785c326dcf7b52f2bb56e05e67e0c674ca4d26845",
        num_classes=5,
        task_type="multiclass",
        class_labels=[
            "Grade 0 (No DR)", "Grade 1 (Mild DR)", "Grade 2 (Moderate DR)",
            "Grade 3 (Severe DR)", "Grade 4 (Proliferative DR)"
        ]
    ),
    "pathmnist": BenchmarkMetadata(
        benchmark_id="pathmnist",
        display_name="PathMNIST (Colorectal Histopathology)",
        relative_path="phase2b/pathmnist/medvitv2_adaptive_pathmnist_best.pth",
        sha256_hash="65fa50edba70a7b229c5a394e7fd5a441fd4e46e62864600e81e1c0aa5e13cc3",
        num_classes=9,
        task_type="multiclass",
        class_labels=[
            "Adipose", "Complex Stroma", "Debris", "Empty", "Lymphocytes",
            "Mucus", "Smooth Muscle", "Normal Colon Mucosa", "Cancer-Associated Stroma"
        ]
    ),
    "canine_veterinary": BenchmarkMetadata(
        benchmark_id="canine_veterinary",
        display_name="Canine Thoracic Radiographs (Veterinary)",
        relative_path="veterinary/medvitv2_adaptive_canine_best.pth",
        sha256_hash="6e98ba5e4d95af6f886fa35829107cc9cd449c04866eb0d465655ac1cd5b9315",
        num_classes=3,
        task_type="multiclass",
        class_labels=["Normal", "Cardiomegaly", "Pneumonia / Consolidation"]
    )
}


def get_benchmark_metadata(benchmark_id: str) -> BenchmarkMetadata:
    """Retrieves metadata definition for a given benchmark key."""
    norm_key = benchmark_id.lower().strip()
    if norm_key not in CHECKPOINT_REGISTRY:
        raise KeyError(f"Unknown benchmark: '{benchmark_id}'. Available: {list(CHECKPOINT_REGISTRY.keys())}")
    return CHECKPOINT_REGISTRY[norm_key]


def list_available_benchmarks() -> List[Dict[str, Any]]:
    """Returns list of all available benchmarks for UI selection."""
    return [
        {
            "benchmark_id": meta.benchmark_id,
            "display_name": meta.display_name,
            "num_classes": meta.num_classes,
            "task_type": meta.task_type,
            "class_labels": meta.class_labels
        }
        for meta in CHECKPOINT_REGISTRY.values()
    ]
