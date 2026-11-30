"""
Canonical Preprocessor for Standardizing Ingested Images to Model Tensor Contracts.
Transforms arbitrary RGB arrays into standardized (1, 3, 224, 224) tensors with ImageNet normalization.
"""

from dataclasses import dataclass
from typing import Dict, Any, Tuple
import numpy as np
from PIL import Image
import torch
import torchvision.transforms as T

from backend.ml.schemas import InferenceInput
from backend.ml.preprocessing_contract import (
    validate_inference_tensor,
    TARGET_IMAGE_SIZE,
    IMAGENET_MEAN,
    IMAGENET_STD
)
from backend.ingestion.exceptions import PreprocessingContractException


@dataclass
class PreprocessedImage:
    """Structured container for preprocessed medical image artifacts."""
    img_rgb_224_np: np.ndarray             # [224, 224, 3] uint8
    img_pil: Image.Image                   # PIL Image (224, 224)
    tensor_raw: torch.Tensor               # [1, 3, 224, 224] in [0.0, 1.0]
    tensor_normalized: torch.Tensor        # [1, 3, 224, 224] normalized with ImageNet stats
    inference_input: InferenceInput        # Validated container ready for Stage 2 InferenceService
    metadata: Dict[str, Any]               # Technical provenance metadata


class CanonicalImagePreprocessor:
    """
    Standardizes raw RGB medical image arrays to the frozen MedViTV2 model contract.
    """
    def __init__(self, target_size: Tuple[int, int] = TARGET_IMAGE_SIZE):
        self.target_size = target_size
        self.to_tensor_raw = T.Compose([
            T.Resize(self.target_size, interpolation=T.InterpolationMode.BILINEAR),
            T.ToTensor()  # Converts [0, 255] uint8 to [0.0, 1.0] float32 tensor [3, H, W]
        ])
        self.normalize_transform = T.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD)

    def preprocess(
        self,
        img_rgb_np: np.ndarray,
        metadata: Dict[str, Any],
        benchmark_id: str = "pneumoniamnist"
    ) -> PreprocessedImage:
        """
        Executes canonical preprocessing pipeline:
        1. Converts NumPy RGB array to PIL Image
        2. Bilinearly resizes to 224x224
        3. Computes raw tensor [1, 3, 224, 224] in [0.0, 1.0]
        4. Computes normalized tensor [1, 3, 224, 224] with ImageNet stats
        5. Validates against frozen Stage 2 tensor contract
        6. Packages into PreprocessedImage dataclass
        """
        try:
            if not isinstance(img_rgb_np, np.ndarray) or img_rgb_np.ndim != 3 or img_rgb_np.shape[2] != 3:
                raise PreprocessingContractException(
                    f"Expected 3D NumPy array [H, W, 3], got shape {getattr(img_rgb_np, 'shape', None)}"
                )

            # Convert to PIL Image
            pil_img = Image.fromarray(img_rgb_np.astype(np.uint8))


            # Resize to exact 224x224 target
            resized_pil = pil_img.resize(self.target_size, resample=Image.Resampling.BILINEAR)
            resized_np = np.array(resized_pil, dtype=np.uint8)

            # Compute raw tensor [1, 3, 224, 224] in range [0, 1]
            tensor_raw = self.to_tensor_raw(pil_img).unsqueeze(0)  # Shape [1, 3, 224, 224]

            # Compute normalized tensor [1, 3, 224, 224]
            tensor_normalized = self.normalize_transform(tensor_raw.squeeze(0)).unsqueeze(0)

            # Strict Stage 2 validation check
            validate_inference_tensor(tensor_normalized)

            # Build typed InferenceInput
            inference_input = InferenceInput(
                tensor=tensor_normalized,
                benchmark_id=benchmark_id,
                metadata=metadata
            )

            # Update metadata with preprocessing records
            metadata_record = dict(metadata)
            metadata_record.update({
                "processed_width": self.target_size[0],
                "processed_height": self.target_size[1],
                "normalization": "ImageNet",
                "tensor_shape": list(tensor_normalized.shape),
                "tensor_dtype": str(tensor_normalized.dtype)
            })

            return PreprocessedImage(
                img_rgb_224_np=resized_np,
                img_pil=resized_pil,
                tensor_raw=tensor_raw,
                tensor_normalized=tensor_normalized,
                inference_input=inference_input,
                metadata=metadata_record
            )

        except Exception as e:
            if isinstance(e, PreprocessingContractException):
                raise e
            raise PreprocessingContractException(f"Canonical preprocessing failed: {str(e)}") from e
