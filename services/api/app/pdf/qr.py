"""
NyayaGraph QR Code Generation and Extraction Engine

Implements PDF-02 and QR decode strictly according to PRD v3:
- Error correction level M
- String prefix NG1:
- Decode using pyzbar on rendered PDF page (200 DPI)
"""

import io
from typing import Optional
import numpy as np
from PIL import Image
import qrcode

from app.crypto.payload import decode_qr_string, QR_PREFIX

# Try pyzbar first (PRD 6.4 / PDF-02)
try:
    from pyzbar.pyzbar import decode as pyzbar_decode
    PYZBAR_AVAILABLE = True
except (ImportError, Exception):
    PYZBAR_AVAILABLE = False

# OpenCV fallback (PRD 3.14 SCN-01 / 6.4)
try:
    import cv2
    OPENCV_AVAILABLE = True
except (ImportError, Exception):
    OPENCV_AVAILABLE = False


def generate_qr_image(qr_string: str) -> Image.Image:
    """
    Generate QR code image with Error Correction Level M (PDF-02).
    """
    qr = qrcode.QRCode(
        version=None,  # Auto-select minimum version that fits data
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_string)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def qr_image_to_bytes(img: Image.Image, format: str = "PNG") -> bytes:
    """Convert PIL image to bytes."""
    buf = io.BytesIO()
    img.save(buf, format=format)
    return buf.getvalue()


def decode_qr_from_image(img: Image.Image) -> Optional[dict]:
    """
    Extract and decode NyayaGraph QR payload from a PIL image.
    Uses pyzbar when available; falls back to OpenCV QRCodeDetectorAruco / QRCodeDetector.
    """
    # 1. Try pyzbar first (PRD 6.4 / PDF-02)
    if PYZBAR_AVAILABLE:
        try:
            decoded_objects = pyzbar_decode(img)
            for obj in decoded_objects:
                text = obj.data.decode("utf-8", errors="ignore")
                if text.startswith(QR_PREFIX):
                    try:
                        return decode_qr_string(text)
                    except Exception:
                        continue
        except Exception:
            pass

    # 2. Try OpenCV (Aruco detector + legacy detector with multiple image representations)
    if OPENCV_AVAILABLE:
        detectors = []
        if hasattr(cv2, "QRCodeDetectorAruco"):
            detectors.append(cv2.QRCodeDetectorAruco())
        detectors.append(cv2.QRCodeDetector())

        np_img = np.array(img.convert("RGB"))
        gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
        
        # Candidate images: RGB, grayscale, padded grayscale
        candidates = [np_img, gray]
        h, w = np_img.shape[:2]
        if w > 400 and h > 400:
            # If large page raster, also test top-right quadrant
            candidates.append(np_img[0:int(h * 0.45), int(w * 0.45):w])
            candidates.append(gray[0:int(h * 0.45), int(w * 0.45):w])

        for candidate in candidates:
            for detector in detectors:
                try:
                    text, points, _ = detector.detectAndDecode(candidate)
                    if text and text.startswith(QR_PREFIX):
                        return decode_qr_string(text)
                except Exception:
                    continue

    return None
