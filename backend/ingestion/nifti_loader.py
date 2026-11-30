"""
NIfTI Volumetric Medical Image Loader & 2D Slice Extractor.
Parses 3D/4D NIfTI volumes (.nii, .nii.gz) and extracts standardized 2D representations.
"""

import os
import tempfile
import numpy as np
from typing import Tuple, Dict, Any, Union, Optional
from backend.ingestion.exceptions import InvalidNiftiException

try:
    import nibabel as nib
except ImportError:
    nib = None


class NiftiImageLoader:
    """
    Safely parses NIfTI volumetric data (.nii, .nii.gz) and applies
    deterministic 2D axial slice extraction for downstream 2D neural network inference.
    """

    @classmethod
    def load(
        cls,
        data_or_path: Union[bytes, bytearray, str],
        filename: str = "",
        slice_strategy: str = "middle",
        slice_index: Optional[int] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Loads NIfTI volume and extracts normalized [H, W, 3] uint8 RGB 2D slice.
        Returns: (image_rgb_np, technical_metadata)
        """
        if nib is None:
            raise InvalidNiftiException("nibabel library is not installed in the environment.")

        tmp_path = None
        try:
            if isinstance(data_or_path, (bytes, bytearray)):
                # Write to temp file for nibabel memory-mapped reader
                suffix = ".nii.gz" if filename.lower().endswith(".gz") else ".nii"
                with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                    tmp.write(data_or_path)
                    tmp_path = tmp.name
                nii = nib.load(tmp_path)
                vol = nii.get_fdata().astype(np.float32)
            elif isinstance(data_or_path, str) and os.path.exists(data_or_path):
                nii = nib.load(data_or_path)
                vol = nii.get_fdata().astype(np.float32)
            else:
                raise InvalidNiftiException("Invalid NIfTI input source.")

            shape = vol.shape
            if len(shape) < 2:
                raise InvalidNiftiException(f"NIfTI dataset has invalid dimensional shape: {shape}")

            # If 4D (e.g. fMRI or multi-echo), select first temporal volume
            if len(shape) == 4:
                vol = vol[:, :, :, 0]
                shape = vol.shape

            if len(shape) == 2:
                slice_2d = vol
                selected_idx = 0
                total_slices = 1
            elif len(shape) == 3:
                total_slices = shape[2]
                if total_slices <= 0:
                    raise InvalidNiftiException(f"Zero slices in 3D NIfTI volume with shape {shape}")

                if slice_index is not None:
                    if not (0 <= slice_index < total_slices):
                        raise InvalidNiftiException(
                            f"Requested slice_index {slice_index} is out of bounds for volume with {total_slices} slices."
                        )
                    selected_idx = slice_index
                elif slice_strategy == "max_variance":
                    # Select slice along axial axis with maximal intensity variance
                    variances = [float(np.var(vol[:, :, s])) for s in range(total_slices)]
                    selected_idx = int(np.argmax(variances))
                else:
                    # Default: Central axial slice
                    selected_idx = total_slices // 2

                slice_2d = vol[:, :, selected_idx]
            else:
                raise InvalidNiftiException(f"Unsupported NIfTI dimensional rank: {len(shape)}D (shape: {shape})")

            # Min-Max normalize 2D slice to [0, 255]
            s_min, s_max = float(slice_2d.min()), float(slice_2d.max())
            if s_max > s_min:
                slice_norm = (slice_2d - s_min) / (s_max - s_min) * 255.0
            else:
                slice_norm = np.zeros_like(slice_2d)

            uint8_slice = np.clip(slice_norm, 0, 255).astype(np.uint8)

            # Re-orient standard axial view
            uint8_slice = np.rot90(uint8_slice)

            # Convert to 3-channel RGB [H, W, 3]
            img_rgb_np = np.stack([uint8_slice, uint8_slice, uint8_slice], axis=-1)

            metadata = {
                "source_format": "NIfTI",
                "volume_shape": list(shape),
                "total_slices": total_slices,
                "selected_slice": selected_idx,
                "slice_strategy": slice_strategy,
                "is_dicom": False,
                "is_nifti": True,
            }

            return img_rgb_np, metadata

        except Exception as e:
            if isinstance(e, InvalidNiftiException):
                raise e
            raise InvalidNiftiException(f"Failed to parse NIfTI volume: {str(e)}") from e
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
