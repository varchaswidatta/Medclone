"""
Standard 2D Raster Image Loader (PNG, JPEG, TIFF).
Converts arbitrary raster inputs into standardized 3-channel RGB uint8 representations.
"""

import io
import os
import numpy as np
from PIL import Image
from typing import Tuple, Dict, Any, Union
from backend.ingestion.exceptions import CorruptedImageException, UnsupportedFileFormatException

# Limit image pixel count to protect against decompression bombs
Image.MAX_IMAGE_PIXELS = 100_000_000


class RasterImageLoader:
    """
    Safely decodes standard raster image files (PNG, JPG/JPEG, TIFF).
    Handles transparency/alpha channels, palette modes, and grayscale normalization.
    """

    @staticmethod
    def load(data_or_path: Union[bytes, bytearray, str], filename: str = "") -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Loads raster image and converts to standard [H, W, 3] uint8 RGB array.
        Returns: (image_rgb_np, technical_metadata)
        """
        try:
            if isinstance(data_or_path, (bytes, bytearray)):
                img = Image.open(io.BytesIO(data_or_path))
            elif isinstance(data_or_path, str) and os.path.exists(data_or_path):
                img = Image.open(data_or_path)
            else:
                raise CorruptedImageException("Invalid raster image input source.")

            # Read image metadata before conversion
            orig_mode = img.mode
            orig_size = img.size  # (W, H)
            orig_format = img.format or "RASTER"

            if orig_size[0] <= 0 or orig_size[1] <= 0:
                raise CorruptedImageException(f"Invalid image dimensions: {orig_size}")

            # Handle color spaces & transparency
            if orig_mode == "RGBA":
                # Create white background and composite to remove alpha channel cleanly
                background = Image.new("RGB", orig_size, (255, 255, 255))
                background.paste(img, mask=img.split()[3])
                img_rgb = background
            elif orig_mode in ("LA", "PA"):
                img_rgb = img.convert("RGBA")
                background = Image.new("RGB", orig_size, (255, 255, 255))
                background.paste(img_rgb, mask=img_rgb.split()[3])
                img_rgb = background
            elif orig_mode in ("L", "1"):
                # Grayscale to 3-channel RGB
                img_rgb = img.convert("RGB")
            elif orig_mode == "CMYK":
                img_rgb = img.convert("RGB")
            elif orig_mode == "P":
                img_rgb = img.convert("RGB")
            elif orig_mode == "RGB":
                img_rgb = img
            else:
                img_rgb = img.convert("RGB")

            img_np = np.array(img_rgb, dtype=np.uint8)

            metadata = {
                "source_format": orig_format,
                "original_mode": orig_mode,
                "original_width": orig_size[0],
                "original_height": orig_size[1],
                "channels": 3,
                "is_dicom": False,
                "is_nifti": False,
            }

            return img_np, metadata

        except Exception as e:
            if isinstance(e, (CorruptedImageException, UnsupportedFileFormatException)):
                raise e
            raise CorruptedImageException(f"Failed to decode raster image: {str(e)}") from e
