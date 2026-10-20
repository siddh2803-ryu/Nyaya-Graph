"""
NyayaGraph PDF Extraction & Paragraph Splitter Engine

Implements:
- QR code extraction from rendered PDF raster (200 DPI) per Section 6.4
- XMP manifest extraction
- Visible clause fallback extraction via [C1], [C2], ... regex markers
- Pre-fill paragraph splitting for structured editor (ISS-02)
"""

import io
import re
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image
import fitz  # PyMuPDF

from app.pdf.qr import decode_qr_from_image
from app.pdf.xmp import extract_xmp_manifest


def extract_qr_from_pdf(pdf_bytes: bytes) -> Optional[Dict[str, Any]]:
    """
    Extract and decode the signed NyayaGraph QR payload from a PDF.
    First checks embedded images on page 1; falls back to 200 DPI (and 300 DPI) page rasterization.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    if doc.page_count < 1:
        doc.close()
        return None

    # 1. First check embedded image objects on page 1 (fastest & byte-perfect)
    page = doc[0]
    for img_info in page.get_images():
        xref = img_info[0]
        try:
            base_img = doc.extract_image(xref)
            img = Image.open(io.BytesIO(base_img["image"]))
            decoded = decode_qr_from_image(img)
            if decoded:
                doc.close()
                return decoded
        except Exception:
            continue

    # 2. Fall back to rasterizing page 1 at 200 DPI (PRD 6.4)
    zoom_200 = 200 / 72
    mat_200 = fitz.Matrix(zoom_200, zoom_200)
    pix_200 = page.get_pixmap(matrix=mat_200)
    img_data_200 = pix_200.tobytes("png")
    img_200 = Image.open(io.BytesIO(img_data_200))
    decoded_200 = decode_qr_from_image(img_200)
    if decoded_200:
        doc.close()
        return decoded_200

    # 3. Fall back to 300 DPI high-resolution raster
    zoom_300 = 300 / 72
    mat_300 = fitz.Matrix(zoom_300, zoom_300)
    pix_300 = page.get_pixmap(matrix=mat_300)
    img_data_300 = pix_300.tobytes("png")
    doc.close()
    img_300 = Image.open(io.BytesIO(img_data_300))
    return decode_qr_from_image(img_300)


def extract_manifest_from_pdf(pdf_bytes: bytes) -> Optional[Dict[str, Any]]:
    """Extract embedded ng:manifest from PDF XMP metadata packet."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    manifest = extract_xmp_manifest(doc)
    doc.close()
    return manifest


def extract_visible_clauses_from_pdf(pdf_bytes: bytes) -> List[Dict[str, Any]]:
    """
    Extract clauses from visible PDF text when XMP manifest is stripped (fixture F10).
    Matches markers like '[C1 · HEADER_META]' or '[C1]'.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    full_text = ""
    for page in doc:
        full_text += page.get_text() + "\n"
    doc.close()

    # Pattern matching clause header: [C(\d+)(?: · ([A-Z_]+))?]
    pattern = re.compile(r"\[C(\d+)(?:\s*·\s*([A-Z_]+))?\]\s*\n(.*?)(?=\[C\d+|\nNyayaGraph\s*\|\s*Order:|$)", re.DOTALL)
    matches = pattern.findall(full_text)

    clauses = []
    for match in matches:
        c_num = int(match[0])
        c_type = match[1] or "OTHER"
        c_text = match[2].strip()

        # Check if clause was marked redacted
        is_redacted = False
        redacted_match = re.search(r"\[REDACTED BY COUNSEL - LEAF 0x([a-f0-9]{8})\]", c_text)
        if redacted_match:
            is_redacted = True

        clauses.append({
            "index": c_num - 1,
            "type": c_type,
            "display_text": c_text,
            "redacted": is_redacted,
            "redacted_leaf_prefix": redacted_match.group(1) if redacted_match else None,
        })

    return clauses


def split_text_or_pdf_to_clauses(content_bytes: bytes, filename: str) -> List[Dict[str, Any]]:
    """
    ISS-02: Pre-fill clauses by splitting paragraphs from an uploaded PDF or raw text file.
    Issuer confirms/edits boundaries before signing.
    """
    raw_text = ""
    if filename.lower().endswith(".pdf"):
        doc = fitz.open(stream=content_bytes, filetype="pdf")
        for page in doc:
            raw_text += page.get_text() + "\n"
        doc.close()
    else:
        raw_text = content_bytes.decode("utf-8", errors="ignore")

    # Split by double newlines or sequential numbered paragraphs
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", raw_text) if p.strip()]

    # Filter out page footers or headers if any
    filtered = []
    for p in paragraphs:
        if p.startswith("NyayaGraph |") or p.startswith("Page ") and " of " in p:
            continue
        filtered.append(p)

    if not filtered:
        filtered = [raw_text.strip()] if raw_text.strip() else [""]

    clauses = []
    for idx, text in enumerate(filtered):
        # Infer initial clause type heuristics
        if idx == 0:
            c_type = "HEADER_META"
        elif any(w in text.lower() for w in ["hereby ordered", "bail is granted", "stay is granted", "interim stay", "stands vacated", "directed to deposit"]):
            c_type = "OPERATIVE_DIRECTIVE"
        elif any(w in text.lower() for w in ["facts", "case of the petitioner", "prosecution story"]):
            c_type = "FACTS"
        elif any(w in text.lower() for w in ["submitted", "contended", "argued"]):
            c_type = "SUBMISSIONS"
        elif any(w in text.lower() for w in ["finds", "opinion", "reasons"]):
            c_type = "FINDINGS"
        else:
            c_type = "OTHER"

        clauses.append({
            "index": idx,
            "type": c_type,
            "text": text,
        })

    # Ensure at least one OPERATIVE_DIRECTIVE exists
    has_operative = any(c["type"] == "OPERATIVE_DIRECTIVE" for c in clauses)
    if not has_operative and len(clauses) > 1:
        clauses[-1]["type"] = "OPERATIVE_DIRECTIVE"

    return clauses
