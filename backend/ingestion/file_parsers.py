"""
Multi-Format Medical Data Ingestion Engine (Compatibility Wrapper).
Preserves backward compatibility for legacy callers while delegating to modular loaders.
"""

from typing import Tuple, Dict, Any, Union, Optional
from PIL import Image
import numpy as np
import torch
import torchvision.transforms as T

from backend.ingestion.raster_loader import RasterImageLoader
from backend.ingestion.dicom_loader import DicomImageLoader
from backend.ingestion.nifti_loader import NiftiImageLoader
from backend.ingestion.preprocessor import CanonicalImagePreprocessor


class MedicalFileIngestionPipeline:
    """
    Unified Ingestion and Preprocessing Pipeline for All Medical Image Formats.
    Maintained for seamless backward compatibility.
    """
    def __init__(self, target_size=(224, 224)):
        self.target_size = target_size
        self.preprocessor = CanonicalImagePreprocessor(target_size=target_size)
        self.to_tensor_raw = T.Compose([
            T.Resize(target_size),
            T.ToTensor()
        ])

    def parse_dicom(self, file_bytes_or_path: Union[bytes, str]) -> Tuple[Image.Image, Dict[str, Any]]:
        img_np, metadata = DicomImageLoader.load(file_bytes_or_path)
        img_pil = Image.fromarray(img_np)
        return img_pil, metadata

    def parse_nifti(
        self,
        file_bytes_or_path: Union[bytes, str],
        slice_strategy: str = "middle",
        slice_index: Optional[int] = None
    ) -> Tuple[Image.Image, Dict[str, Any]]:
        img_np, metadata = NiftiImageLoader.load(
            file_bytes_or_path,
            slice_strategy=slice_strategy,
            slice_index=slice_index
        )
        img_pil = Image.fromarray(img_np)
        return img_pil, metadata

    def parse_standard_image(
        self,
        file_bytes_or_path: Union[bytes, str],
        filename: str = ""
    ) -> Tuple[Image.Image, Dict[str, Any]]:
        img_np, metadata = RasterImageLoader.load(file_bytes_or_path, filename=filename)
        img_pil = Image.fromarray(img_np)
        metadata["format"] = metadata.get("source_format", "PNG")
        metadata["original_dimensions"] = [metadata.get("original_width", 224), metadata.get("original_height", 224)]
        return img_pil, metadata

    def ingest(self, file_bytes: bytes, filename: str = "scan.png", slice_index: Optional[int] = None) -> Dict[str, Any]:
        """
        Unified entrypoint: auto-detects file format and executes corresponding pipeline.
        Returns:
            tensor_raw: [1, 3, 224, 224] in [0, 1] (suitable for QualityEncoder & visualization)
            img_pil: PIL image resized to 224x224
            img_np_rgb: numpy uint8 array [224, 224, 3]
            metadata: dict of clinical & file parameters
        """
        import os
        ext = os.path.splitext(filename)[1].lower()

        if ext in (".dcm", ".dicom"):
            img_pil, metadata = self.parse_dicom(file_bytes)
        elif ext in (".nii", ".gz") or filename.lower().endswith(".nii.gz"):
            img_pil, metadata = self.parse_nifti(file_bytes, slice_index=slice_index)
        else:
            img_pil, metadata = self.parse_standard_image(file_bytes, filename=filename)

        img_resized = img_pil.resize(self.target_size, Image.Resampling.BILINEAR)
        img_np_rgb = np.array(img_resized)
        tensor_raw = self.to_tensor_raw(img_resized).unsqueeze(0)

        return {
            "tensor_raw": tensor_raw,
            "img_pil": img_resized,
            "img_np_rgb": img_np_rgb,
            "metadata": metadata
        }
