"""
Unit tests for PDF stamping, QR embedding, XMP manifest, and extraction.
Strictly tests PDF-01, PDF-02, PDF-03, and PDF-04.
"""

import json
from pathlib import Path
import pytest
import fitz

from app.crypto.canonical import canonicalise
from app.crypto.merkle import compute_leaf_hash, rfc6962_merkle_tree_hash
from app.crypto.signing import generate_keypair, sign_message, signature_to_base64
from app.crypto.payload import to_canonical_json_bytes
from app.pdf.stamp import generate_stamped_order_pdf
from app.pdf.extract import (
    extract_manifest_from_pdf,
    extract_qr_from_pdf,
    extract_visible_clauses_from_pdf,
    split_text_or_pdf_to_clauses,
)


@pytest.fixture
def sample_order_bundle():
    order_id = "ORD-2026-1012-01"
    case_cnr = "DLHC01-048291-2026"
    bench_id = "DLHC-DB-04"
    state_effect = "INTERIM_STAY_GRANTED"
    issued_at = "2026-10-12T10:30:00Z"

    raw_clauses = [
        {"type": "HEADER_META", "display_text": "HIGH COURT OF DELHI AT NEW DELHI"},
        {"type": "FACTS", "display_text": "The petitioner has challenged the demolition notice dated 01.10.2026."},
        {"type": "SUBMISSIONS", "display_text": "Learned counsel argues property has valid title since 1998."},
        {"type": "OPERATIVE_DIRECTIVE", "display_text": "Interim stay on demolition granted subject to deposit of Rs. 5,00,000 within 7 days."},
        {"type": "OTHER", "display_text": "List the matter for further hearing on 15.11.2026."},
    ]

    clauses = []
    leaf_hashes = []
    for idx, c in enumerate(raw_clauses):
        salt = bytes([idx + 1] * 16)
        c14n_text = canonicalise(c["display_text"])
        lh = compute_leaf_hash(order_id, idx, salt, c14n_text, already_canonical=True)
        leaf_hashes.append(lh)
        clauses.append({
            "index": idx,
            "type": c["type"],
            "display_text": c["display_text"],
            "salt": salt,
            "leaf_hash": lh.hex(),
        })

    root = rfc6962_merkle_tree_hash(leaf_hashes)

    priv_hex, pub_hex = generate_keypair()
    payload = {
        "v": 1,
        "c14n": "c14n-v1",
        "case_cnr": case_cnr,
        "order_id": order_id,
        "bench_id": bench_id,
        "merkle_root": root.hex(),
        "parent_node_hash": "0" * 64,
        "state_effect": state_effect,
        "issued_at": issued_at,
    }
    sig_bytes = sign_message(to_canonical_json_bytes(payload), priv_hex)
    sig_b64 = signature_to_base64(sig_bytes)

    return {
        "case_cnr": case_cnr,
        "case_title": "Ramesh Kumar vs. MCD & Ors.",
        "court_name": "High Court of Delhi",
        "bench_id": bench_id,
        "order_id": order_id,
        "state_effect": state_effect,
        "issued_at_iso": issued_at,
        "merkle_root_hex": root.hex(),
        "parent_node_hash_hex": "0" * 64,
        "signature_b64": sig_b64,
        "public_key_hex": pub_hex,
        "clauses": clauses,
    }


def test_pdf_01_and_pdf_02_and_pdf_03_generation(sample_order_bundle):
    """Test generating stamped PDF, verifying footers, QR decode and XMP extraction."""
    b = sample_order_bundle
    pdf_bytes = generate_stamped_order_pdf(
        case_cnr=b["case_cnr"],
        case_title=b["case_title"],
        court_name=b["court_name"],
        bench_id=b["bench_id"],
        order_id=b["order_id"],
        state_effect=b["state_effect"],
        issued_at_iso=b["issued_at_iso"],
        merkle_root_hex=b["merkle_root_hex"],
        parent_node_hash_hex=b["parent_node_hash_hex"],
        signature_b64=b["signature_b64"],
        clauses=b["clauses"],
    )
    assert len(pdf_bytes) > 1000

    # 1. PDF-01: Check visible footer on all pages
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    assert doc.page_count >= 1
    for page in doc:
        text = page.get_text()
        assert "Verify at /verify" in text
        assert b["order_id"] in text
        assert b["merkle_root_hex"][:8] in text
    doc.close()

    # 2. PDF-02: QR decodes from rasterized PDF page at 200 DPI
    qr_data = extract_qr_from_pdf(pdf_bytes)
    assert qr_data is not None
    assert qr_data["order_id"] == b["order_id"]
    assert qr_data["case_cnr"] == b["case_cnr"]
    assert qr_data["merkle_root"] == b["merkle_root_hex"]
    assert len(qr_data["leaves"]) == 5

    # 3. PDF-03: XMP manifest contains all clauses with salts and text
    manifest = extract_manifest_from_pdf(pdf_bytes)
    assert manifest is not None
    assert manifest["payload"]["order_id"] == b["order_id"]
    assert len(manifest["clauses"]) == 5
    assert manifest["clauses"][0]["display_text"] == "HIGH COURT OF DELHI AT NEW DELHI"
    assert "salt" in manifest["clauses"][0]


def test_pdf_04_redacted_export(sample_order_bundle):
    """PDF-04: Redacted export drops text and salt, prints redacted placeholder."""
    b = sample_order_bundle

    # Mark clause index 1 (FACTS) as redacted
    redacted_clauses = [dict(c) for c in b["clauses"]]
    redacted_clauses[1]["redacted"] = True

    pdf_bytes = generate_stamped_order_pdf(
        case_cnr=b["case_cnr"],
        case_title=b["case_title"],
        court_name=b["court_name"],
        bench_id=b["bench_id"],
        order_id=b["order_id"],
        state_effect=b["state_effect"],
        issued_at_iso=b["issued_at_iso"],
        merkle_root_hex=b["merkle_root_hex"],
        parent_node_hash_hex=b["parent_node_hash_hex"],
        signature_b64=b["signature_b64"],
        clauses=redacted_clauses,
        is_redacted_export=True,
    )

    # 1. Secret text and salt must be absent from raw file bytes
    secret_text = "The petitioner has challenged the demolition notice"
    assert secret_text.encode("utf-8") not in pdf_bytes
    assert redacted_clauses[1]["salt"] not in pdf_bytes

    # 2. XMP manifest drops display_text and salt for clause 1, sets redacted=True
    manifest = extract_manifest_from_pdf(pdf_bytes)
    assert manifest is not None
    c1_meta = manifest["clauses"][1]
    assert c1_meta.get("redacted") is True
    assert "display_text" not in c1_meta
    assert "salt" not in c1_meta

    # 3. Text in PDF contains redacted marker
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_text = doc[0].get_text()
    assert "[REDACTED BY COUNSEL - LEAF 0x" in page_text
    doc.close()


def test_prefill_paragraph_splitter():
    """ISS-02: Splitting plain text or PDF into structured clauses."""
    sample_text = (
        "IN THE HIGH COURT OF DELHI AT NEW DELHI\n\n"
        "The applicant has filed for regular bail in FIR 123/2026.\n\n"
        "Arguments were heard from counsel for the petitioner and state.\n\n"
        "It is hereby ordered that bail is granted subject to surety of Rs. 50,000.\n\n"
        "Next date of compliance is fixed for 25.10.2026."
    )
    clauses = split_text_or_pdf_to_clauses(sample_text.encode("utf-8"), "draft_order.txt")
    assert len(clauses) == 5
    assert clauses[0]["type"] == "HEADER_META"
    assert any(c["type"] == "OPERATIVE_DIRECTIVE" for c in clauses)
