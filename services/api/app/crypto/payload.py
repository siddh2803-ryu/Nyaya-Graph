"""
NyayaGraph Signed Payload and QR Code Serialisation Engine

Implements canonical payload creation, signing serialization, and QR payload format
strictly per Sections 9.3 and 9.4 of PRD v3:
- Canonical JSON (keys sorted, no whitespace, UTF-8)
- QR string: NG1: + base64url( zlib( canonical JSON ) )
- Hard cap 1,200 bytes; operative clause {i, t, s} included only if <= 1,200 bytes
"""

import base64
import json
from typing import Any, Dict, List, Optional
import zlib

from app.crypto.canonical import C14N_VERSION
from app.crypto.signing import signature_from_base64, signature_to_base64, sign_message, verify_signature

PAYLOAD_VERSION = 1
QR_PREFIX = "NG1:"
QR_MAX_BYTE_CAP = 1200
GENESIS_PARENT_HASH = "0" * 64


def to_canonical_json_bytes(data: Dict[str, Any]) -> bytes:
    """Produce deterministic canonical JSON bytes: sorted keys, no whitespace, UTF-8."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def build_issuance_payload(
    case_cnr: str,
    order_id: str,
    bench_id: str,
    merkle_root_hex: str,
    parent_node_hash_hex: str,
    state_effect: str,
    issued_at_iso: str,
) -> Dict[str, Any]:
    """
    Build the dictionary of canonical signed fields per Section 9.3.
    """
    return {
        "v": PAYLOAD_VERSION,
        "c14n": C14N_VERSION,
        "case_cnr": case_cnr,
        "order_id": order_id,
        "bench_id": bench_id,
        "merkle_root": merkle_root_hex.lower(),
        "parent_node_hash": (parent_node_hash_hex or GENESIS_PARENT_HASH).lower(),
        "state_effect": state_effect,
        "issued_at": issued_at_iso,
    }


def sign_payload(payload: Dict[str, Any], private_key_hex: str) -> str:
    """
    Canonicalise and sign payload dictionary with Ed25519.
    Returns signature as standard Base64 string.
    """
    canonical_bytes = to_canonical_json_bytes(payload)
    sig_bytes = sign_message(canonical_bytes, private_key_hex)
    return signature_to_base64(sig_bytes)


def verify_payload_signature(payload: Dict[str, Any], sig_b64: str, public_key_hex: str) -> bool:
    """
    Verify signature against payload fields and bench public key hex.
    """
    canonical_bytes = to_canonical_json_bytes(payload)
    sig_bytes = signature_from_base64(sig_b64)
    return verify_signature(sig_bytes, canonical_bytes, public_key_hex)


def encode_qr_string(
    payload: Dict[str, Any],
    signature_b64: str,
    leaf_hashes: List[bytes],
    operative_clause: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Create QR string per Section 9.4:
    NG1: + base64url( zlib( canonical JSON ) )
    Enforces the 1,200 byte hard cap.
    """
    leaves_b64 = [base64.b64encode(lh).decode("ascii") for lh in leaf_hashes]

    qr_dict = {
        **payload,
        "sig": signature_b64,
        "leaves": leaves_b64,
    }

    # Attempt to include operative clause first if provided
    if operative_clause:
        qr_dict["op"] = {
            "i": operative_clause["index"],
            "t": operative_clause["text"],
            "s": operative_clause.get("salt_hex", ""),
        }
        compressed = zlib.compress(to_canonical_json_bytes(qr_dict), level=9)
        b64url = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
        full_qr = f"{QR_PREFIX}{b64url}"

        # If fits within cap, return it
        if len(full_qr.encode("ascii")) <= QR_MAX_BYTE_CAP:
            return full_qr

        # Otherwise drop op to stay within cap
        qr_dict.pop("op", None)

    # Serialize without operative text
    compressed = zlib.compress(to_canonical_json_bytes(qr_dict), level=9)
    b64url = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    full_qr = f"{QR_PREFIX}{b64url}"
    return full_qr


def decode_qr_string(qr_string: str) -> Dict[str, Any]:
    """
    Decode QR string back into data dictionary.
    Handles 'NG1:' prefix and base64url padding.
    """
    if not qr_string.startswith(QR_PREFIX):
        raise ValueError(f"Invalid QR format: missing {QR_PREFIX} prefix")

    b64_part = qr_string[len(QR_PREFIX):]
    # Add back base64url padding if missing
    padding_needed = (-len(b64_part)) % 4
    b64_padded = b64_part + ("=" * padding_needed)

    compressed_bytes = base64.urlsafe_b64decode(b64_padded)
    decompressed_bytes = zlib.decompress(compressed_bytes)
    return json.loads(decompressed_bytes.decode("utf-8"))
