"""
NyayaGraph PDF Stamping & Generation Engine

Strictly implements PDF-01, PDF-02, PDF-03, and PDF-04:
- Official PDF generation using PyMuPDF (fitz)
- Visible footer on every page (Order ID, CNR, Bench, Issued time, Root fingerprint, Verify URL)
- Signed QR code embedded on page 1 (min 3.5 cm square, Error Correction Level M)
- Embedded XMP metadata manifest (ng:manifest)
- Clause markers [C1], [C2], ... for resilient visual extraction
- Redaction support: replaces text with [REDACTED BY COUNSEL - LEAF 0x<first 8 hex>]
"""

import io
from typing import Any, Dict, List, Optional
import fitz  # PyMuPDF

from app.crypto.payload import encode_qr_string
from app.pdf.qr import generate_qr_image, qr_image_to_bytes
from app.pdf.xmp import build_xmp_manifest, inject_xmp_manifest

# Standard A4: 595.3 x 841.9 points
PAGE_WIDTH = 595.3
PAGE_HEIGHT = 841.9
MARGIN_LEFT = 54.0
MARGIN_RIGHT = 54.0
MARGIN_TOP = 54.0
MARGIN_BOTTOM = 60.0
CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT

# 3.5 cm in points: (3.5 / 2.54) * 72 ≈ 99.2 pt -> use 105 pt
QR_SIZE_POINTS = 105.0


def generate_stamped_order_pdf(
    case_cnr: str,
    case_title: str,
    court_name: str,
    bench_id: str,
    order_id: str,
    state_effect: str,
    issued_at_iso: str,
    merkle_root_hex: str,
    parent_node_hash_hex: str,
    signature_b64: str,
    clauses: List[Dict[str, Any]],  # Each item: {index, type, display_text, salt, leaf_hash, redacted?}
    is_redacted_export: bool = False,
    qr_image_bytes_override: Optional[bytes] = None,
) -> bytes:
    """
    Generate an official stamped PDF with embedded QR code and XMP manifest.
    """
    doc = fitz.open()

    # Prepare payload dictionary for QR and XMP
    payload = {
        "v": 1,
        "c14n": "c14n-v1",
        "case_cnr": case_cnr,
        "order_id": order_id,
        "bench_id": bench_id,
        "merkle_root": merkle_root_hex.lower(),
        "parent_node_hash": (parent_node_hash_hex or "0" * 64).lower(),
        "state_effect": state_effect,
        "issued_at": issued_at_iso,
    }

    # Find primary operative clause for QR if present
    operative_clause = None
    for c in clauses:
        if c.get("type") == "OPERATIVE_DIRECTIVE" and not c.get("redacted"):
            salt_raw = c["salt"] if isinstance(c["salt"], bytes) else bytes.fromhex(c["salt"])
            operative_clause = {
                "index": c["index"],
                "text": c["display_text"],
                "salt_hex": salt_raw.hex(),
            }
            break

    # Extract raw leaf hashes as bytes
    leaf_hashes_bytes = []
    for c in clauses:
        lh_bytes = bytes.fromhex(c["leaf_hash"]) if isinstance(c["leaf_hash"], str) else c["leaf_hash"]
        leaf_hashes_bytes.append(lh_bytes)

    # Encode QR string
    qr_string = encode_qr_string(
        payload=payload,
        signature_b64=signature_b64,
        leaf_hashes=leaf_hashes_bytes,
        operative_clause=operative_clause,
    )

    # Generate QR Image or use override
    if qr_image_bytes_override:
        qr_png_bytes = qr_image_bytes_override
    else:
        qr_img = generate_qr_image(qr_string)
        qr_png_bytes = qr_image_to_bytes(qr_img, format="PNG")

    # Start page 1
    page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    current_y = MARGIN_TOP

    # Header section
    header_rect = fitz.Rect(MARGIN_LEFT, current_y, PAGE_WIDTH - MARGIN_RIGHT - QR_SIZE_POINTS - 20, current_y + 110)
    header_text = (
        f"IN THE {court_name.upper()}\n"
        f"BENCH: {bench_id}\n\n"
        f"CASE CNR: {case_cnr}\n"
        f"{case_title}\n"
        f"ORDER ID: {order_id} | EFFECT: {state_effect}\n"
        f"DATE OF ORDER: {issued_at_iso[:10]}"
    )
    page.insert_textbox(
        header_rect,
        header_text,
        fontsize=9,
        fontname="helv",
        color=(0.1, 0.15, 0.25),
    )

    # Embed QR Code on Page 1 (Top right corner)
    qr_rect = fitz.Rect(
        PAGE_WIDTH - MARGIN_RIGHT - QR_SIZE_POINTS,
        MARGIN_TOP,
        PAGE_WIDTH - MARGIN_RIGHT,
        MARGIN_TOP + QR_SIZE_POINTS,
    )
    page.insert_image(qr_rect, stream=qr_png_bytes)

    current_y += 120

    # Draw divider line
    page.draw_line(
        fitz.Point(MARGIN_LEFT, current_y),
        fitz.Point(PAGE_WIDTH - MARGIN_RIGHT, current_y),
        color=(0.7, 0.75, 0.8),
        width=1,
    )
    current_y += 20

    # Render clauses
    for clause in clauses:
        c_idx = clause["index"]
        c_label = f"C{c_idx + 1}"
        c_type = clause.get("type", "OTHER")
        is_redacted = bool(clause.get("redacted", False))

        if is_redacted:
            leaf_prefix = clause["leaf_hash"][:8]
            clause_body = f"[{c_label} · {c_type}]\n[REDACTED BY COUNSEL - LEAF 0x{leaf_prefix}]"
        else:
            clause_body = f"[{c_label} · {c_type}]\n{clause['display_text']}"

        # Estimate text height
        est_lines = max(2, len(clause_body) // 70 + clause_body.count("\n") + 1)
        needed_height = est_lines * 14 + 16

        # Check if new page is needed
        if current_y + needed_height > PAGE_HEIGHT - MARGIN_BOTTOM - 20:
            page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
            current_y = MARGIN_TOP

        clause_rect = fitz.Rect(MARGIN_LEFT, current_y, PAGE_WIDTH - MARGIN_RIGHT, current_y + needed_height)
        page.insert_textbox(
            clause_rect,
            clause_body,
            fontsize=10,
            fontname="times-roman",
            color=(0.1, 0.1, 0.1) if not is_redacted else (0.5, 0.5, 0.5),
        )
        current_y += needed_height + 12

    # Add visible footer to every page (PDF-01)
    short_root = merkle_root_hex[:8]
    total_pages = doc.page_count
    for i, p in enumerate(doc):
        page_num = i + 1
        footer_text = (
            f"NyayaGraph | Order: {order_id} | CNR: {case_cnr} | Bench: {bench_id} | "
            f"Issued: {issued_at_iso} | Root: {short_root}... | Page {page_num} of {total_pages} | Verify at /verify"
        )
        footer_rect = fitz.Rect(MARGIN_LEFT, PAGE_HEIGHT - 35, PAGE_WIDTH - MARGIN_RIGHT, PAGE_HEIGHT - 10)
        p.insert_textbox(
            footer_rect,
            footer_text,
            fontsize=7,
            fontname="helv",
            color=(0.4, 0.45, 0.5),
            align=fitz.TEXT_ALIGN_CENTER,
        )

    # Embed XMP Manifest (PDF-03, PDF-04)
    manifest = build_xmp_manifest(
        payload=payload,
        signature_b64=signature_b64,
        clauses=clauses,
    )
    inject_xmp_manifest(doc, manifest)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
