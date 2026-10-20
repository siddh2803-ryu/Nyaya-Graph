"""
NyayaGraph Case-State DAG Cryptographic Node Hash & Integrity Engine

Implements DAG-01 and DAG-07 strictly per Section 3.5 of PRD v3:
- node_hash = SHA256(merkle_root || parent_node_hash || state_effect || issued_at)
- Genesis parent hash is 32 zero bytes (64 hex '0')
- Chain integrity verification detects any field tampering
"""

import hashlib
from typing import Any, Dict, List, Optional, Tuple

GENESIS_PARENT_HASH = "0" * 64


def compute_node_hash(
    merkle_root_hex: str,
    parent_node_hash_hex: Optional[str],
    state_effect: str,
    issued_at_iso: str,
) -> str:
    """
    Compute 32-byte node hash (returned as 64 hex characters) strictly per DAG-01:
    SHA256(merkle_root || parent_node_hash || state_effect || issued_at)
    Uses 32 raw bytes for the hashes with 0x1F unit separators.
    """
    parent_hex = (parent_node_hash_hex or GENESIS_PARENT_HASH).lower()
    root_hex = merkle_root_hex.lower()

    hasher = hashlib.sha256()
    hasher.update(bytes.fromhex(root_hex))
    hasher.update(b"\x1f")
    hasher.update(bytes.fromhex(parent_hex))
    hasher.update(b"\x1f")
    hasher.update(state_effect.encode("utf-8"))
    hasher.update(b"\x1f")
    hasher.update(issued_at_iso.encode("utf-8"))
    return hasher.hexdigest()


def verify_case_chain_integrity(
    orders: List[Dict[str, Any]],
) -> Tuple[bool, List[Dict[str, Any]]]:
    """
    DAG-07: Chain integrity check endpoint recomputes all node hashes for a case.
    Returns:
        (is_valid, per_node_results)
    """
    sorted_orders = sorted(orders, key=lambda o: (o["issued_at"], o["order_id"]))
    results = []
    all_valid = True

    for order in sorted_orders:
        expected_hash = compute_node_hash(
            merkle_root_hex=order["merkle_root"],
            parent_node_hash_hex=order.get("parent_node_hash"),
            state_effect=order["state_effect"],
            issued_at_iso=order["issued_at"],
        )
        stored_hash = (order.get("node_hash") or "").lower()
        node_valid = (expected_hash.lower() == stored_hash)

        if not node_valid:
            all_valid = False

        results.append({
            "order_id": order["order_id"],
            "stored_node_hash": stored_hash,
            "recomputed_node_hash": expected_hash,
            "is_valid": node_valid,
        })

    return all_valid, results
