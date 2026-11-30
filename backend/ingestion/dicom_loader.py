"""
DICOM Medical Image Loader & Preprocessor.
Handles 2D DICOM datasets (.dcm), HU windowing, Rescale Slope/Intercept,
Photometric Interpretation (MONOCHROME1/2), and PHI de-identification.
"""

import io
import os
import numpy as np
from typing import Tuple, Dict, Any, Union, Optional
from backend.ingestion.exceptions import InvalidDicomException, CorruptedImageException

try:
    import pydicom
    from pydicom.multival import MultiValue
except ImportError:
    pydicom = None
    MultiValue = tuple


class DicomImageLoader:
    """
    Parses DICOM imaging files, applies Hounsfield rescaling and windowing,
    corrects photometric polarity, and safely isolates clinical technical metadata.
    """

    @staticmethod
    def _extract_scalar_float(value: Any) -> Optional[float]:
        """Extracts float value from scalar or pydicom MultiValue list."""
        if value is None:
            return None
        if isinstance(value, (list, tuple, MultiValue)):
            return float(value[0])
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    @classmethod
    def load(cls, data_or_path: Union[bytes, bytearray, str], filename: str = "") -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Loads 2D DICOM dataset and produces normalized [H, W, 3] uint8 RGB image.
        Returns: (image_rgb_np, technical_metadata)
        """
        if pydicom is None:
            raise InvalidDicomException("pydicom library is not installed in the environment.")

        try:
            if isinstance(data_or_path, (bytes, bytearray)):
                ds = pydicom.dcmread(io.BytesIO(data_or_path), force=True)
            elif isinstance(data_or_path, str) and os.path.exists(data_or_path):
                ds = pydicom.dcmread(data_or_path, force=True)
            else:
                raise InvalidDicomException("Invalid DICOM input source.")

            # Validate presence of pixel data
            if not hasattr(ds, "pixel_array"):
                raise InvalidDicomException("DICOM file contains no PixelData element.")

            raw_pixels = ds.pixel_array.astype(np.float32)

            if raw_pixels.ndim < 2:
                raise InvalidDicomException(f"Invalid pixel array dimensionality: {raw_pixels.ndim}D")

            # Handle multi-frame / 3D DICOM if passed by selecting primary frame
            if raw_pixels.ndim == 3 and raw_pixels.shape[0] < raw_pixels.shape[1] and raw_pixels.shape[0] < raw_pixels.shape[2]:
                # Shape (Frames, H, W)
                raw_pixels = raw_pixels[raw_pixels.shape[0] // 2]
            elif raw_pixels.ndim == 3 and raw_pixels.shape[2] in (3, 4):
                # RGB or RGBA DICOM
                pass

            # Extract Photometric Interpretation
            photometric = str(getattr(ds, "PhotometricInterpretation", "MONOCHROME2")).strip().upper()

            # Rescale Slope & Intercept
            slope = cls._extract_scalar_float(getattr(ds, "RescaleSlope", 1.0)) or 1.0
            intercept = cls._extract_scalar_float(getattr(ds, "RescaleIntercept", 0.0)) or 0.0

            # Window Center & Width
            wc = cls._extract_scalar_float(getattr(ds, "WindowCenter", None))
            ww = cls._extract_scalar_float(getattr(ds, "WindowWidth", None))

            # Apply Rescale Slope / Intercept (converts raw pixels to Hounsfield Units or physical units)
            if raw_pixels.ndim == 2:
                hu_pixels = raw_pixels * slope + intercept

                # Apply Windowing
                if wc is not None and ww is not None and ww > 0:
                    min_val = wc - (ww / 2.0)
                    max_val = wc + (ww / 2.0)
                    clipped = np.clip(hu_pixels, min_val, max_val)
                    if max_val > min_val:
                        norm_pixels = (clipped - min_val) / (max_val - min_val) * 255.0
                    else:
                        norm_pixels = np.zeros_like(clipped)
                else:
                    # Dynamic Min-Max scaling
                    p_min, p_max = hu_pixels.min(), hu_pixels.max()
                    if p_max > p_min:
                        norm_pixels = (hu_pixels - p_min) / (p_max - p_min) * 255.0
                    else:
                        norm_pixels = np.zeros_like(hu_pixels)

                # Correct MONOCHROME1 Polarity (0 is white, max is black in MONOCHROME1)
                if photometric == "MONOCHROME1":
                    norm_pixels = 255.0 - norm_pixels

                uint8_pixels = np.clip(norm_pixels, 0, 255).astype(np.uint8)

                # Convert to 3-channel RGB array [H, W, 3]
                img_rgb_np = np.stack([uint8_pixels, uint8_pixels, uint8_pixels], axis=-1)

            elif raw_pixels.ndim == 3 and raw_pixels.shape[2] == 3:
                # Direct RGB DICOM
                p_min, p_max = raw_pixels.min(), raw_pixels.max()
                if p_max > p_min:
                    norm_pixels = (raw_pixels - p_min) / (p_max - p_min) * 255.0
                else:
                    norm_pixels = np.zeros_like(raw_pixels)
                img_rgb_np = np.clip(norm_pixels, 0, 255).astype(np.uint8)
            elif raw_pixels.ndim == 3 and raw_pixels.shape[2] == 4:
                # RGBA DICOM
                p_min, p_max = raw_pixels[:, :, :3].min(), raw_pixels[:, :, :3].max()
                if p_max > p_min:
                    norm_pixels = (raw_pixels[:, :, :3] - p_min) / (p_max - p_min) * 255.0
                else:
                    norm_pixels = np.zeros_like(raw_pixels[:, :, :3])
                img_rgb_np = np.clip(norm_pixels, 0, 255).astype(np.uint8)
            else:
                raise InvalidDicomException(f"Unsupported DICOM pixel shape: {raw_pixels.shape}")

            # Extract Strictly De-Identified Technical Metadata (NO PHI)
            metadata = {
                "source_format": "DICOM",
                "modality": str(getattr(ds, "Modality", "Radiography")).strip(),
                "body_part": str(getattr(ds, "BodyPartExamined", "Thorax")).strip(),
                "photometric_interpretation": photometric,
                "rescale_slope": float(slope),
                "rescale_intercept": float(intercept),
                "window_center": wc,
                "window_width": ww,
                "rows": int(getattr(ds, "Rows", img_rgb_np.shape[0])),
                "columns": int(getattr(ds, "Columns", img_rgb_np.shape[1])),
                "bits_allocated": int(getattr(ds, "BitsAllocated", 16)),
                "is_dicom": True,
                "is_nifti": False,
            }

            return img_rgb_np, metadata

        except Exception as e:
            if isinstance(e, InvalidDicomException):
                raise e
            raise InvalidDicomException(f"Failed to parse DICOM data: {str(e)}") from e
