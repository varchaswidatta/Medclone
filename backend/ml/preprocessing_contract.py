"""
Preprocessing Validation Contract for MedViTV2 Inference Service.
Ensures incoming tensors strictly conform to the frozen research dimensions and normalization stats.
"""

import torch
from backend.ml.config import MODEL_INPUT_SIZE, MODEL_IN_CHANNELS
from backend.ml.exceptions import InvalidInputShapeException, InvalidDtypeException



def validate_input_tensor(tensor: torch.Tensor) -> torch.Tensor:
    """
    Validates that the input tensor matches the frozen model contract:
    - dtype: torch.float32
    - dimensions: [1, 3, 224, 224] (automatically unsqueezes [3, 224, 224])
    - channel count: exactly 3 channels
    """
    if not isinstance(tensor, torch.Tensor):
        raise TypeError(f"Expected torch.Tensor, got {type(tensor).__name__}")

    if tensor.dtype != torch.float32:
        raise InvalidDtypeException(f"Expected tensor.dtype == torch.float32, got {tensor.dtype}")

    # Auto-expand single image [C, H, W] -> [1, C, H, W]
    if tensor.ndim == 3:
        tensor = tensor.unsqueeze(0)

    if tensor.ndim != 4:
        raise InvalidInputShapeException(f"Expected 4D tensor [B, C, H, W], got {tensor.ndim}D tensor of shape {list(tensor.shape)}")

    B, C, H, W = tensor.shape
    if B != 1:
        raise InvalidInputShapeException(f"InferenceService expects single-batch input B=1, got B={B}")

    if C != MODEL_IN_CHANNELS:
        raise InvalidInputShapeException(f"Expected C={MODEL_IN_CHANNELS} channels, got C={C}")

    expected_h, expected_w = MODEL_INPUT_SIZE
    if H != expected_h or W != expected_w:
        raise InvalidInputShapeException(f"Expected spatial resolution ({expected_h}, {expected_w}), got ({H}, {W})")

    return tensor


# Convenience aliases & constants
validate_inference_tensor = validate_input_tensor
TARGET_IMAGE_SIZE = MODEL_INPUT_SIZE
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

