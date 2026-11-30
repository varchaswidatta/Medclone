"""
ML Subsystem Configuration for MedViTV2 Inference Engine.
Defines model defaults, device bindings, and execution parameters.
"""

import os
import torch
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
CHECKPOINTS_DIR = BASE_DIR / "checkpoints"

# Device Configuration (Default: CPU for local reliability, CUDA if available)
DEFAULT_DEVICE = "cuda" if torch.cuda.is_available() and os.getenv("FORCE_CPU", "False").lower() not in ("true", "1") else "cpu"

# Default Application Flagship Benchmark
DEFAULT_BENCHMARK = "pneumoniamnist"

# Model Architecture Dimensions (Trained Configuration)
MODEL_DIMS = (32, 64, 128, 256)
MODEL_HEADS = (2, 2, 4, 8)
MODEL_DILATIONS = (1, 2, 4, 8)
MODEL_SR_RATIOS = (4, 2, 1, 1)
MODEL_D_DEG = 16
MODEL_INPUT_SIZE = (224, 224)
MODEL_IN_CHANNELS = 3

# ImageNet Normalization Constants
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
