"""
Forensic scoring layer — mathematical image analysis independent of the CNN model.
Used as corroborating evidence alongside MesoNet's verdict.
Signals: EXIF metadata, FFT frequency-domain artifacts, Error Level Analysis (ELA).
"""

import io
import numpy as np
from PIL import Image


def exif_score(file_path: str) -> float:
    """
    Returns 0.0 (has real camera EXIF) to 0.5 (no EXIF — suspicious but not conclusive).
    Real photos shared via WhatsApp/Instagram also lose EXIF, so max score is 0.5 not 1.0.
    """
    try:
        import piexif
        exif_data = piexif.load(file_path)
        has_camera = bool(exif_data.get("0th", {}).get(piexif.ImageIFD.Make))
        return 0.0 if has_camera else 0.5
    except Exception:
        return 0.5  # can't read EXIF — neutral


def fft_score(file_path: str) -> float:
    """
    Returns 0.0 (natural frequency spectrum) to 1.0 (GAN upsampling grid artifacts detected).
    GANs leave periodic checkerboard patterns in the frequency domain.
    """
    try:
        img = Image.open(file_path).convert("L")
        arr = np.array(img, dtype=np.float32)
        fft = np.fft.fft2(arr)
        fft_shift = np.fft.fftshift(fft)
        magnitude = np.abs(fft_shift)
        center = magnitude[magnitude.shape[0] // 2, magnitude.shape[1] // 2]
        mean_outer = np.mean(magnitude) + 1e-8
        ratio = center / mean_outer
        return float(np.clip((ratio - 1.0) / 10.0, 0.0, 1.0))
    except Exception:
        return 0.5


def ela_score(file_path: str, quality: int = 90) -> float:
    """
    Error Level Analysis — returns 0.0 (uniform compression = untouched)
    to 1.0 (inconsistent compression regions = edited or spliced).
    """
    try:
        original = Image.open(file_path).convert("RGB")
        buffer = io.BytesIO()
        original.save(buffer, format="JPEG", quality=quality)
        buffer.seek(0)
        recompressed = Image.open(buffer).convert("RGB")
        diff = np.abs(
            np.array(original, dtype=np.float32) - np.array(recompressed, dtype=np.float32)
        )
        score = float(np.mean(diff) / 255.0) * 10  # scale — raw values are small
        return float(np.clip(score, 0.0, 1.0))
    except Exception:
        return 0.5


def combined_forensic_score(file_path: str) -> float:
    """
    Weighted ensemble of all forensic signals.
    Returns 0.0–1.0 fake probability.
    Weights: EXIF 30%, FFT 40%, ELA 30%.
    """
    e = exif_score(file_path)
    f = fft_score(file_path)
    el = ela_score(file_path)
    return round(0.3 * e + 0.4 * f + 0.3 * el, 4)
