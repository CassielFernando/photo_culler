"""
Image loader that handles both regular formats (JPEG, PNG…) and RAW files (ARW, NEF, CR2…).
Used by quality.py and similarity.py so RAW support is in one place.
"""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

RAW_EXTENSIONS = {".arw", ".nef", ".cr2", ".cr3", ".dng", ".orf", ".rw2", ".pef", ".srw", ".raf"}


def _is_raw(path: str) -> bool:
    return Path(path).suffix.lower() in RAW_EXTENSIONS


def _read_raw_rgb(path: str, half_size: bool = False) -> np.ndarray | None:
    try:
        import rawpy
        with rawpy.imread(str(path)) as raw:
            rgb = raw.postprocess(
                use_camera_wb=True,
                half_size=half_size,
                no_auto_bright=False,
                output_bps=8,
            )
        return rgb  # uint8 RGB
    except Exception:
        return None


def load_cv2(path: str) -> np.ndarray | None:
    """Load image as OpenCV BGR ndarray. Supports JPEG/PNG/TIFF and RAW formats."""
    if _is_raw(path):
        rgb = _read_raw_rgb(path, half_size=False)
        if rgb is None:
            return None
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    return cv2.imread(str(path))


def load_pil(path: str, fast: bool = False) -> Image.Image | None:
    """
    Load image as PIL Image. Supports JPEG/PNG/TIFF and RAW formats.
    fast=True uses half_size for RAW (quicker, lower-res — fine for hashing).
    """
    if _is_raw(path):
        rgb = _read_raw_rgb(path, half_size=fast)
        if rgb is None:
            return None
        return Image.fromarray(rgb)
    try:
        return Image.open(str(path)).convert("RGB")
    except Exception:
        return None
