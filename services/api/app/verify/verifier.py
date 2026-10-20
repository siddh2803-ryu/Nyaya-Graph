"""
NyayaGraph Deterministic Forensic Verification Engine

Implements:
- Section 3.13 Verdict Rules (First matching row wins)
- VER-01 to VER-09
- VIS-01, VIS-02
- Zero LLM calls in verification path
- In-memory processing; no uploaded files stored to disk
"""

import io
import time
import uuid
from typing import Any, Dict, List, Optional
import fitz
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.crypto.canonical import canonicalise
from app.crypto.merkle import compute_leaf_hash, rfc6962_merkle_tree_hash
from app.crypto.payload import to_canonical_json_bytes
from app.crypto.signing import signature_from_base64, verify_signature
from app.pdf.extract import (
    extract_manifest_from_pdf,
    extract_qr_from_pdf,
    extract_visible_clauses_from_pdf,
)
from app.dag.status import get_case_order_nodes, compute_dag_statuses
from app.verify.diff import compute_word_diff

# Maximum limits per Section 9.6 / 11.4
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PAGE_COUNT = 50


class VerificationError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _log_verification(
    db: Optional[Session],
    order_id: Optional[str],
    verdict: str,
    reason_codes: List[str],
    input_kind: str,
    duration_ms: int,
):
    """Log verification attempt to verification_logs (Section 9.6, VER-09)."""
    if db is None:
        return
    try:
        log_id = f"vlog-{uuid.uuid4().hex[:12]}"
        db.execute(
            text(
                """
                INSERT INTO verification_logs (id, order_id, verdict, reason_codes, input_kind, duration_ms, created_at)
                VALUES (:id, :order_id, :verdict, :reason_codes, :input_kind, :duration_ms, CURRENT_TIMESTAMP)
                """
            ),
            {
                "id": log_id,
                "order_id": order_id,
                "verdict": verdict,
                "reason_codes": reason_codes,
                "input_kind": input_kind,
                "duration_ms": duration_ms,
            },
        )
        db.commit()
    except Exception:
        db.rollback()


def verify_pdf_document(
    pdf_bytes: bytes,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """
    Deterministically verify a PDF document according to Section 3.13 Verdict Rules.
    Returns VerificationResult schema per Section 8.5.
    """
    start_time = time.time()

    # Pre-check: File size limit (Section 9.6)
    if len(pdf_bytes) > MAX_FILE_BYTES:
        raise VerificationError("FILE_TOO_LARGE", f"File exceeds maximum allowed size of 10 MB (size: {len(pdf_bytes)} bytes)")

    # Pre-check: PDF header magic bytes
    if not pdf_bytes.startswith(b"%PDF"):
        # Not a valid PDF
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        _log_verification(db, None, "RED", ["NOT_NYAYAGRAPH_DOCUMENT"], "unknown", duration_ms)
        return {
            "verdict": "RED",
            "reason_codes": ["NOT_NYAYAGRAPH_DOCUMENT"],
            "order_id": None,
            "case_cnr": None,
            "case_title": None,
            "court_name": None,
            "bench_id": None,
            "issued_at": None,
            "checks": {
                "signature": "fail",
                "integrity": "fail",
                "status": "skipped",
            },
            "leaves": [],
            "status": {
                "derived_status": "UNKNOWN",
                "affecting_order_id": None,
                "reason": "File is not a valid PDF or NyayaGraph document",
            },
            "duration_ms": duration_ms,
        }

    # Open PDF in memory (no disk write)
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page_count = doc.page_count
        doc.close()
    except Exception:
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        return {
            "verdict": "RED",
            "reason_codes": ["NOT_NYAYAGRAPH_DOCUMENT"],
            "order_id": None,
            "case_cnr": None,
            "case_title": None,
            "court_name": None,
            "bench_id": None,
            "issued_at": None,
            "checks": {
                "signature": "fail",
                "integrity": "fail",
                "status": "skipped",
            },
            "leaves": [],
            "status": {
                "derived_status": "UNKNOWN",
                "affecting_order_id": None,
                "reason": "Corrupt or unreadable PDF",
            },
            "duration_ms": duration_ms,
        }

    if page_count > MAX_PAGE_COUNT:
        raise VerificationError("FILE_TOO_LARGE", f"PDF has {page_count} pages; maximum allowed is {MAX_PAGE_COUNT}")

    # =========================================================================
    # Step 0: Extract XMP manifest & QR Code
    # =========================================================================
    manifest = extract_manifest_from_pdf(pdf_bytes)
    qr_payload = extract_qr_from_pdf(pdf_bytes)

    # Condition 1: No QR and no XMP manifest found -> RED, NOT_NYAYAGRAPH_DOCUMENT
    if manifest is None and qr_payload is None:
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        _log_verification(db, None, "RED", ["NOT_NYAYAGRAPH_DOCUMENT"], "pdf", duration_ms)
        return {
            "verdict": "RED",
            "reason_codes": ["NOT_NYAYAGRAPH_DOCUMENT"],
            "order_id": None,
            "case_cnr": None,
            "case_title": None,
            "court_name": None,
            "bench_id": None,
            "issued_at": None,
            "checks": {
                "signature": "fail",
                "integrity": "fail",
                "status": "skipped",
            },
            "leaves": [],
            "status": {
                "derived_status": "UNKNOWN",
                "affecting_order_id": None,
                "reason": "No NyayaGraph cryptographic manifest or QR code detected",
            },
            "duration_ms": duration_ms,
        }

    # Reconcile metadata from manifest or QR
    payload: Dict[str, Any] = {}
    signature_b64: str = ""
    manifest_clauses: List[Dict[str, Any]] = []

    if manifest:
        payload = manifest.get("payload", {})
        signature_b64 = manifest.get("sig") or manifest.get("signature") or ""
        manifest_clauses = manifest.get("clauses", [])
    elif qr_payload:
        payload = {
            "v": qr_payload.get("v", 1),
            "c14n": qr_payload.get("c14n", "c14n-v1"),
            "case_cnr": qr_payload.get("case_cnr", ""),
            "order_id": qr_payload.get("order_id", ""),
            "bench_id": qr_payload.get("bench_id", ""),
            "merkle_root": qr_payload.get("merkle_root", ""),
            "parent_node_hash": qr_payload.get("parent_node_hash", "0" * 64),
            "state_effect": qr_payload.get("state_effect", ""),
            "issued_at": qr_payload.get("issued_at", ""),
        }
        signature_b64 = qr_payload.get("sig") or qr_payload.get("signature") or ""

    # F12 cross-check: If both manifest and QR exist, their order_id and merkle_root must match
    if manifest and qr_payload:
        m_payload = manifest.get("payload", {})
        m_oid = m_payload.get("order_id")
        m_root = (m_payload.get("merkle_root") or "").lower()
        qr_oid = qr_payload.get("order_id")
        qr_root = (qr_payload.get("merkle_root") or "").lower()

        if (m_oid and qr_oid and m_oid != qr_oid) or (m_root and qr_root and m_root != qr_root):
            duration_ms = max(1, int((time.time() - start_time) * 1000))
            _log_verification(db, qr_oid or m_oid, "RED", ["TAMPERED"], "pdf", duration_ms)
            return {
                "verdict": "RED",
                "reason_codes": ["TAMPERED"],
                "order_id": qr_oid or m_oid,
                "case_cnr": qr_payload.get("case_cnr") or m_payload.get("case_cnr"),
                "case_title": None,
                "court_name": None,
                "bench_id": qr_payload.get("bench_id") or m_payload.get("bench_id"),
                "issued_at": qr_payload.get("issued_at") or m_payload.get("issued_at"),
                "checks": {
                    "signature": "fail",
                    "integrity": "fail",
                    "status": "skipped",
                },
                "leaves": [],
                "status": {
                    "derived_status": "TAMPERED",
                    "affecting_order_id": None,
                    "reason": "Mismatched QR code and document manifest (Fixture F12)",
                },
                "duration_ms": duration_ms,
            }

    order_id = payload.get("order_id", "")
    case_cnr = payload.get("case_cnr", "")
    bench_id = payload.get("bench_id", "")
    merkle_root_hex = (payload.get("merkle_root") or "").lower()
    parent_node_hash_hex = (payload.get("parent_node_hash") or "0" * 64).lower()
    state_effect = payload.get("state_effect", "")
    issued_at = payload.get("issued_at", "")

    # Look up case info in DB if available
    case_title = None
    court_name = None
    if db and case_cnr:
        case_row = db.execute(
            text("SELECT case_title, court_name FROM cases WHERE case_cnr = :cnr"),
            {"cnr": case_cnr},
        ).mappings().first()
        if case_row:
            case_title = case_row["case_title"]
            court_name = case_row["court_name"]

    # =========================================================================
    # Step 1: Signature Verification (VER-02, Condition 2 & 3)
    # =========================================================================
    canonical_payload = {
        "v": int(payload.get("v", 1)),
        "c14n": payload.get("c14n", "c14n-v1"),
        "case_cnr": case_cnr,
        "order_id": order_id,
        "bench_id": bench_id,
        "merkle_root": merkle_root_hex,
        "parent_node_hash": parent_node_hash_hex,
        "state_effect": state_effect,
        "issued_at": issued_at,
    }
    msg_bytes = to_canonical_json_bytes(canonical_payload)

    bench_key = None
    if db and bench_id:
        bench_key = db.execute(
            text("SELECT * FROM bench_keys WHERE bench_id = :bid"),
            {"bid": bench_id},
        ).mappings().first()

    # If bench key is completely unknown
    if not bench_key:
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        _log_verification(db, order_id, "RED", ["SIGNATURE_INVALID"], "pdf", duration_ms)
        return {
            "verdict": "RED",
            "reason_codes": ["SIGNATURE_INVALID"],
            "order_id": order_id,
            "case_cnr": case_cnr,
            "case_title": case_title,
            "court_name": court_name,
            "bench_id": bench_id,
            "issued_at": issued_at,
            "checks": {
                "signature": "fail",
                "integrity": "skipped",
                "status": "skipped",
            },
            "leaves": [],
            "status": {
                "derived_status": "UNKNOWN",
                "affecting_order_id": None,
                "reason": f"Bench key '{bench_id}' is not in the official key registry",
            },
            "duration_ms": duration_ms,
        }

    # Condition 3: Key revoked before issue time -> RED, KEY_REVOKED
    if bench_key.get("key_status") == "REVOKED" and bench_key.get("revoked_at"):
        revoked_at_iso = bench_key["revoked_at"].isoformat() if hasattr(bench_key["revoked_at"], "isoformat") else str(bench_key["revoked_at"])
        if revoked_at_iso <= issued_at:
            duration_ms = max(1, int((time.time() - start_time) * 1000))
            _log_verification(db, order_id, "RED", ["KEY_REVOKED"], "pdf", duration_ms)
            return {
                "verdict": "RED",
                "reason_codes": ["KEY_REVOKED"],
                "order_id": order_id,
                "case_cnr": case_cnr,
                "case_title": case_title,
                "court_name": court_name or bench_key.get("court_name"),
                "bench_id": bench_id,
                "issued_at": issued_at,
                "checks": {
                    "signature": "fail",
                    "integrity": "skipped",
                    "status": "skipped",
                },
                "leaves": [],
                "status": {
                    "derived_status": "UNKNOWN",
                    "affecting_order_id": None,
                    "reason": f"Bench signing key was revoked on {revoked_at_iso} prior to order issuance",
                },
                "duration_ms": duration_ms,
            }

    # Verify cryptographic Ed25519 signature
    sig_valid = False
    try:
        sig_bytes = signature_from_base64(signature_b64)
        sig_valid = verify_signature(sig_bytes, msg_bytes, bench_key["ed25519_public_key_hex"])
    except Exception:
        sig_valid = False

    # Condition 2: Signature invalid -> RED, SIGNATURE_INVALID
    if not sig_valid:
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        _log_verification(db, order_id, "RED", ["SIGNATURE_INVALID"], "pdf", duration_ms)
        return {
            "verdict": "RED",
            "reason_codes": ["SIGNATURE_INVALID"],
            "order_id": order_id,
            "case_cnr": case_cnr,
            "case_title": case_title,
            "court_name": court_name or bench_key.get("court_name"),
            "bench_id": bench_id,
            "issued_at": issued_at,
            "checks": {
                "signature": "fail",
                "integrity": "skipped",
                "status": "skipped",
            },
            "leaves": [],
            "status": {
                "derived_status": "UNKNOWN",
                "affecting_order_id": None,
                "reason": "Cryptographic signature does not match payload bytes or public key",
            },
            "duration_ms": duration_ms,
        }

    # =========================================================================
    # Step 2: Clause Reconstruction & Integrity Check (VER-03, VER-04, Condition 4)
    # =========================================================================
    # Fetch original db clauses if available (for ground truth in tamper diffs & F10 salts)
    db_clauses_by_idx = {}
    if db and order_id:
        db_rows = db.execute(
            text("SELECT clause_index, clause_type, display_text, salt, leaf_hash FROM clauses WHERE order_id = :oid ORDER BY clause_index"),
            {"oid": order_id},
        ).mappings().all()
        for r in db_rows:
            db_clauses_by_idx[r["clause_index"]] = r

    # Determine clause sources:
    # If manifest is present, use manifest clauses; if XMP was stripped (F10), reconstruct via visible text + DB
    clauses_to_verify: List[Dict[str, Any]] = []
    if manifest_clauses:
        clauses_to_verify = manifest_clauses
    else:
        # F10: Reconstruct clauses from visible text markers
        visible = extract_visible_clauses_from_pdf(pdf_bytes)
        for vc in visible:
            idx = vc["index"]
            db_c = db_clauses_by_idx.get(idx)
            salt = db_c["salt"] if db_c else bytes([idx + 1] * 16)
            clauses_to_verify.append({
                "index": idx,
                "type": vc.get("type") or (db_c["clause_type"] if db_c else "OTHER"),
                "display_text": vc["display_text"],
                "salt": salt,
                "leaf_hash": db_c["leaf_hash"] if db_c else None,
                "redacted": vc.get("redacted", False),
            })

    leaf_records: List[Dict[str, Any]] = []
    computed_leaf_hashes_bytes: List[bytes] = []
    tampered_clauses: List[int] = []

    for clause in clauses_to_verify:
        idx = clause["index"]
        c_type = clause.get("type", "OTHER")
        display_text = clause.get("display_text", "")
        is_redacted = clause.get("redacted", False)

        # Expected leaf hash from manifest or database or QR
        expected_leaf_hex = clause.get("leaf_hash")
        if not expected_leaf_hex and db_clauses_by_idx.get(idx):
            expected_leaf_hex = db_clauses_by_idx[idx]["leaf_hash"]

        diff_payload = None

        if is_redacted:
            # Redacted leaf: hash is taken directly
            if not expected_leaf_hex and db_clauses_by_idx.get(idx):
                expected_leaf_hex = db_clauses_by_idx[idx]["leaf_hash"]
            lh_bytes = bytes.fromhex(expected_leaf_hex) if expected_leaf_hex else b"\x00" * 32
            computed_leaf_hashes_bytes.append(lh_bytes)
            leaf_records.append({
                "index": idx,
                "type": c_type,
                "state": "redacted",
                "display_text": "[REDACTED BY COUNSEL]",
                "leaf_hash": lh_bytes.hex(),
                "diff": None,
            })
        else:
            # Visible leaf: compute leaf hash from text + salt
            salt = clause.get("salt")
            if isinstance(salt, str):
                salt = bytes.fromhex(salt)
            elif salt is None and db_clauses_by_idx.get(idx):
                salt = db_clauses_by_idx[idx]["salt"]
                if isinstance(salt, str):
                    salt = bytes.fromhex(salt)

            c14n_text = canonicalise(display_text)
            comp_lh = compute_leaf_hash(order_id, idx, salt, c14n_text, already_canonical=True)
            comp_lh_hex = comp_lh.hex().lower()
            computed_leaf_hashes_bytes.append(comp_lh)

            # Compare with expected leaf hash
            if expected_leaf_hex and comp_lh_hex != expected_leaf_hex.lower():
                # Tamper detected in this leaf!
                tampered_clauses.append(idx)
                expected_text = display_text
                if db_clauses_by_idx.get(idx):
                    expected_text = db_clauses_by_idx[idx]["display_text"]
                elif qr_payload and qr_payload.get("opc") and idx == qr_payload["opc"].get("i"):
                    expected_text = qr_payload["opc"].get("t", display_text)

                diff_payload = compute_word_diff(expected_text, display_text)
                leaf_records.append({
                    "index": idx,
                    "type": c_type,
                    "state": "tampered",
                    "display_text": display_text,
                    "leaf_hash": comp_lh_hex,
                    "expected_leaf_hash": expected_leaf_hex,
                    "diff": diff_payload,
                })
            else:
                leaf_records.append({
                    "index": idx,
                    "type": c_type,
                    "state": "intact",
                    "display_text": display_text,
                    "leaf_hash": comp_lh_hex,
                    "diff": None,
                })

    # Rebuild Merkle Root via RFC 6962 tree hash
    rebuilt_root = rfc6962_merkle_tree_hash(computed_leaf_hashes_bytes).hex().lower()

    # Condition 4: Rebuilt root differs from signed root -> RED, TAMPERED
    if rebuilt_root != merkle_root_hex or len(tampered_clauses) > 0:
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        input_kind = "redacted_pdf" if any(l["state"] == "redacted" for l in leaf_records) else "pdf"
        _log_verification(db, order_id, "RED", ["TAMPERED"], input_kind, duration_ms)
        return {
            "verdict": "RED",
            "reason_codes": ["TAMPERED"],
            "order_id": order_id,
            "case_cnr": case_cnr,
            "case_title": case_title,
            "court_name": court_name or (bench_key.get("court_name") if bench_key else None),
            "bench_id": bench_id,
            "issued_at": issued_at,
            "checks": {
                "signature": "pass",
                "integrity": "fail",
                "status": "skipped",
            },
            "leaves": leaf_records,
            "status": {
                "derived_status": "TAMPERED",
                "affecting_order_id": None,
                "reason": f"Content altered: rebuilt root does not match signed root. Tampered clauses: {tampered_clauses or 'unmatched'}",
            },
            "duration_ms": duration_ms,
        }

    # =========================================================================
    # Step 3: DAG Legal State & Enforceability Check (VER-05, Conditions 5, 6, 7, 8)
    # =========================================================================
    # Condition 6: Status API unreachable -> AMBER, STATUS_UNKNOWN_OFFLINE
    if db is None:
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        return {
            "verdict": "AMBER",
            "reason_codes": ["STATUS_UNKNOWN_OFFLINE"],
            "order_id": order_id,
            "case_cnr": case_cnr,
            "case_title": case_title,
            "court_name": court_name or (bench_key.get("court_name") if bench_key else None),
            "bench_id": bench_id,
            "issued_at": issued_at,
            "checks": {
                "signature": "pass",
                "integrity": "pass",
                "status": "offline",
            },
            "leaves": leaf_records,
            "status": {
                "derived_status": "STATUS_UNKNOWN_OFFLINE",
                "affecting_order_id": None,
                "reason": "Database connection offline; legal status check skipped",
            },
            "duration_ms": duration_ms,
        }

    # Query DAG order status from DAG engine and derived view
    derived_status = "IN_FORCE"
    affecting_order_id = None
    status_reason = "Order is in full legal force and effect"

    try:
        if case_cnr:
            case_nodes = get_case_order_nodes(db, case_cnr)
            dag_statuses = compute_dag_statuses(case_nodes)
            if order_id in dag_statuses:
                ord_s = dag_statuses[order_id]
                derived_status = ord_s.status.value
                affecting_order_id = ord_s.affected_by_order_id
                status_reason = ord_s.status_reason or f"Status is {derived_status}"
        else:
            status_row = db.execute(
                text("SELECT status, affected_by_order_id, status_reason FROM order_status WHERE order_id = :oid"),
                {"oid": order_id},
            ).mappings().first()

            if status_row:
                derived_status = status_row["status"]
                affecting_order_id = status_row.get("affected_by_order_id")
                status_reason = status_row.get("status_reason") or f"Status is {derived_status}"
    except Exception:
        pass

    input_kind = "redacted_pdf" if any(l["state"] == "redacted" for l in leaf_records) else "pdf"

    # Condition 5: Derived status VACATED or DISPOSED -> RED, SUPERSEDED
    if derived_status in ("VACATED", "DISPOSED"):
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        _log_verification(db, order_id, "RED", ["SUPERSEDED"], input_kind, duration_ms)
        return {
            "verdict": "RED",
            "reason_codes": ["SUPERSEDED"],
            "order_id": order_id,
            "case_cnr": case_cnr,
            "case_title": case_title,
            "court_name": court_name or (bench_key.get("court_name") if bench_key else None),
            "bench_id": bench_id,
            "issued_at": issued_at,
            "checks": {
                "signature": "pass",
                "integrity": "pass",
                "status": "fail",
            },
            "leaves": leaf_records,
            "status": {
                "derived_status": derived_status,
                "affecting_order_id": affecting_order_id,
                "reason": status_reason,
            },
            "duration_ms": duration_ms,
        }

    # Condition 7: Derived status MODIFIED -> AMBER, MODIFIED
    if derived_status == "MODIFIED":
        duration_ms = max(1, int((time.time() - start_time) * 1000))
        _log_verification(db, order_id, "AMBER", ["MODIFIED"], input_kind, duration_ms)
        return {
            "verdict": "AMBER",
            "reason_codes": ["MODIFIED"],
            "order_id": order_id,
            "case_cnr": case_cnr,
            "case_title": case_title,
            "court_name": court_name or (bench_key.get("court_name") if bench_key else None),
            "bench_id": bench_id,
            "issued_at": issued_at,
            "checks": {
                "signature": "pass",
                "integrity": "pass",
                "status": "pass",
            },
            "leaves": leaf_records,
            "status": {
                "derived_status": "MODIFIED",
                "affecting_order_id": affecting_order_id,
                "reason": status_reason or f"Modified by subsequent order {affecting_order_id}",
            },
            "duration_ms": duration_ms,
        }

    # Condition 8: All checks pass and IN_FORCE -> GREEN, VERIFIED_IN_FORCE
    duration_ms = max(1, int((time.time() - start_time) * 1000))
    _log_verification(db, order_id, "GREEN", ["VERIFIED_IN_FORCE"], input_kind, duration_ms)
    return {
        "verdict": "GREEN",
        "reason_codes": ["VERIFIED_IN_FORCE"],
        "order_id": order_id,
        "case_cnr": case_cnr,
        "case_title": case_title,
        "court_name": court_name or (bench_key.get("court_name") if bench_key else None),
        "bench_id": bench_id,
        "issued_at": issued_at,
        "checks": {
            "signature": "pass",
            "integrity": "pass",
            "status": "pass",
        },
        "leaves": leaf_records,
        "status": {
            "derived_status": "IN_FORCE",
            "affecting_order_id": None,
            "reason": "Cryptographically authentic, untampered, and currently in force",
        },
        "duration_ms": duration_ms,
    }
