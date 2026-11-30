"""
Checkpoint Loader & Verification Engine for MedViTV2 Inference Engine.
Performs cryptographic SHA-256 integrity checks, architecture compatibility checks,
and sets deterministic evaluation mode.
"""

import os
import hashlib
import torch
from pathlib import Path
from typing import Optional, Dict, Any

from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from backend.ml.exceptions import (
    CheckpointNotFoundException,
    CheckpointHashMismatchException,
    IncompatibleCheckpointException
)


def compute_file_sha256(file_path: Path) -> str:
    """Computes SHA-256 hash of a file on disk."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_verified_checkpoint(
    model: MedViTV2Adaptive,
    checkpoint_path: Path,
    expected_sha256: Optional[str] = None,
    device: str = "cpu",
    strict: bool = True
) -> Dict[str, Any]:
    """
    Loads weights from checkpoint_path into model with SHA-256 verification and eval() enforcement.
    Returns checkpoint metadata dict.
    """
    if not checkpoint_path.exists():
        raise CheckpointNotFoundException(f"Checkpoint file not found at: {checkpoint_path}")

    # 1. Cryptographic Hash Verification
    actual_hash = compute_file_sha256(checkpoint_path)
    if expected_sha256 and actual_hash.lower() != expected_sha256.lower():
        raise CheckpointHashMismatchException(
            f"Checkpoint integrity verification failed for '{checkpoint_path.name}'.\n"
            f"Expected SHA-256: {expected_sha256}\n"
            f"Actual SHA-256:   {actual_hash}"
        )

    # 2. PyTorch Checkpoint Loading
    try:
        checkpoint_dict = torch.load(checkpoint_path, map_location=device, weights_only=False)
    except Exception as e:
        raise IncompatibleCheckpointException(f"Failed to unpickle checkpoint '{checkpoint_path.name}': {str(e)}")

    state_dict = checkpoint_dict.get("model_state_dict", checkpoint_dict)

    # 3. Model Weight Binding
    try:
        model.load_state_dict(state_dict, strict=strict)
    except Exception as e:
        raise IncompatibleCheckpointException(
            f"Architecture weight mismatch for checkpoint '{checkpoint_path.name}': {str(e)}"
        )

    # 4. Enforce Evaluation Mode
    model.to(device)
    model.eval()

    return {
        "checkpoint_path": str(checkpoint_path),
        "sha256_hash": actual_hash,
        "epoch": checkpoint_dict.get("epoch", "N/A"),
        "best_metric": checkpoint_dict.get("best_metric", checkpoint_dict.get("val_acc", "N/A")),
        "device": device
    }
