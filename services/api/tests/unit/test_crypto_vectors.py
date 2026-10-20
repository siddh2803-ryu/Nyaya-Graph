"""
Unit tests validating crypto implementation against frozen JSON test vectors
strictly according to Section 11.2 of PRD v3.
"""

import json
from pathlib import Path
import pytest

from app.crypto.canonical import canonicalise
from app.crypto.merkle import compute_leaf_hash, rfc6962_merkle_tree_hash
from app.crypto.payload import (
    decode_qr_string,
    encode_qr_string,
    to_canonical_json_bytes,
    verify_payload_signature,
)
from app.crypto.signing import signature_from_base64, verify_signature
from app.dag.integrity import compute_node_hash

VECTORS_DIR = Path(__file__).parent.parent / "vectors"


def test_vector_1_c14n():
    """Vector 1: Canonicalisation (c14n-v1) text normalisation."""
    with open(VECTORS_DIR / "vector_c14n.json", "r") as f:
        cases = json.load(f)

    for case in cases:
        result = canonicalise(case["input"])
        assert result == case["expected"]


def test_vector_2_leaf_hash():
    """Vector 2: Leaf hash for fixed order ID, index, salt and clause."""
    with open(VECTORS_DIR / "vector_leaf_hash.json", "r") as f:
        data = json.load(f)

    computed = compute_leaf_hash(
        order_id=data["order_id"],
        clause_index=data["clause_index"],
        salt=bytes.fromhex(data["salt_hex"]),
        clause_text=data["clause_text"],
    )
    assert computed.hex() == data["expected_leaf_hash_hex"]


def test_vector_3_merkle_roots():
    """Vector 3: Merkle roots for 1, 2, 3, 5, 8 leaves (RFC 6962 tree hash)."""
    with open(VECTORS_DIR / "vector_merkle_roots.json", "r") as f:
        cases = json.load(f)

    for case in cases:
        leaf_hashes = [bytes.fromhex(h) for h in case["leaf_hashes_hex"]]
        root = rfc6962_merkle_tree_hash(leaf_hashes)
        assert root.hex() == case["expected_root_hex"]


def test_vector_4_signed_payload():
    """Vector 4: Signed payload canonical JSON bytes and Ed25519 signature."""
    with open(VECTORS_DIR / "vector_signed_payload.json", "r") as f:
        data = json.load(f)

    canonical_bytes = to_canonical_json_bytes(data["payload"])
    assert canonical_bytes.decode("utf-8") == data["canonical_json_str"]

    # Verify signature against public key
    valid = verify_payload_signature(
        payload=data["payload"],
        sig_b64=data["expected_signature_b64"],
        public_key_hex=data["public_key_hex"],
    )
    assert valid is True

    # Tampered payload fails signature check
    tampered_payload = dict(data["payload"])
    tampered_payload["state_effect"] = "STAY_VACATED"
    tampered_valid = verify_payload_signature(
        payload=tampered_payload,
        sig_b64=data["expected_signature_b64"],
        public_key_hex=data["public_key_hex"],
    )
    assert tampered_valid is False


def test_vector_5_qr_roundtrip():
    """Vector 5: QR string encode/decode round trip under 1,200 bytes."""
    with open(VECTORS_DIR / "vector_qr_roundtrip.json", "r") as f:
        data = json.load(f)

    qr_str = data["qr_string"]
    assert qr_str.startswith("NG1:")
    assert len(qr_str.encode("ascii")) <= 1200

    decoded = decode_qr_string(qr_str)
    assert decoded["order_id"] == data["decoded_expected"]["order_id"]
    assert decoded["sig"] == data["decoded_expected"]["sig"]
    assert decoded["leaves"] == data["decoded_expected"]["leaves"]
    assert decoded["op"] == data["decoded_expected"]["op"]


def test_vector_6_node_hash():
    """Vector 6: Node hash for genesis and child orders."""
    with open(VECTORS_DIR / "vector_node_hash.json", "r") as f:
        data = json.load(f)

    # Genesis node hash
    genesis_computed = compute_node_hash(
        merkle_root_hex=data["genesis"]["merkle_root_hex"],
        parent_node_hash_hex=data["genesis"]["parent_node_hash_hex"],
        state_effect=data["genesis"]["state_effect"],
        issued_at_iso=data["genesis"]["issued_at_iso"],
    )
    assert genesis_computed == data["genesis"]["expected_node_hash_hex"]

    # Child node hash
    child_computed = compute_node_hash(
        merkle_root_hex=data["child"]["merkle_root_hex"],
        parent_node_hash_hex=data["child"]["parent_node_hash_hex"],
        state_effect=data["child"]["state_effect"],
        issued_at_iso=data["child"]["issued_at_iso"],
    )
    assert child_computed == data["child"]["expected_node_hash_hex"]
