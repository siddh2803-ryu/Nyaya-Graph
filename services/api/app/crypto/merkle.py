"""
NyayaGraph RFC 6962 Merkle Tree Implementation

Implements clause-level Merkle hashing strictly per Section 9.2 of PRD v3:
- leaf_i = SHA256( 0x00 || utf8(order_id) || 0x1F || uint32_be(i) || salt_i[16 bytes] || utf8(c14n(clause_i)) )
- node(l, r) = SHA256( 0x01 || l || r )
- tree = RFC 6962 Merkle Tree Hash over [leaf_0 .. leaf_n-1] (split at largest power of two < n)
"""

import hashlib
import struct
from typing import List, Union

from app.crypto.canonical import canonicalise


def compute_leaf_hash(
    order_id: str,
    clause_index: int,
    salt: bytes,
    clause_text: str,
    already_canonical: bool = False,
) -> bytes:
    """
    Compute 32-byte leaf hash for a given clause.
    Formula: SHA256( 0x00 || utf8(order_id) || 0x1F || uint32_be(i) || salt_i[16 bytes] || utf8(c14n(clause_i)) )
    """
    if len(salt) != 16:
        raise ValueError(f"Salt must be exactly 16 bytes, got {len(salt)}")

    c14n_text = clause_text if already_canonical else canonicalise(clause_text)

    hasher = hashlib.sha256()
    hasher.update(b"\x00")
    hasher.update(order_id.encode("utf-8"))
    hasher.update(b"\x1f")
    hasher.update(struct.pack(">I", clause_index))
    hasher.update(salt)
    hasher.update(c14n_text.encode("utf-8"))
    return hasher.digest()


def compute_internal_node(left_hash: bytes, right_hash: bytes) -> bytes:
    """
    Compute parent node hash from left and right child hashes.
    Formula: node(l, r) = SHA256( 0x01 || l || r )
    """
    if len(left_hash) != 32 or len(right_hash) != 32:
        raise ValueError("Child hashes must each be exactly 32 bytes")

    hasher = hashlib.sha256()
    hasher.update(b"\x01")
    hasher.update(left_hash)
    hasher.update(right_hash)
    return hasher.digest()


def largest_power_of_two_less_than(n: int) -> int:
    """Return the largest power of 2 strictly less than n (for n >= 2)."""
    if n < 2:
        raise ValueError("n must be >= 2")
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def rfc6962_merkle_tree_hash(leaf_hashes: List[bytes]) -> bytes:
    """
    RFC 6962 Merkle Tree Hash over a list of leaf hashes (each 32 bytes).
    - Empty: SHA256("")
    - 1 leaf: leaf_hashes[0]
    - n leaves: split at largest power of two k < n,
      node(MTH(leaf_hashes[0:k]), MTH(leaf_hashes[k:n]))
    """
    n = len(leaf_hashes)
    if n == 0:
        return hashlib.sha256(b"").digest()
    if n == 1:
        return leaf_hashes[0]

    k = largest_power_of_two_less_than(n)
    left_root = rfc6962_merkle_tree_hash(leaf_hashes[:k])
    right_root = rfc6962_merkle_tree_hash(leaf_hashes[k:])
    return compute_internal_node(left_root, right_root)


class MerkleTreeNode:
    def __init__(
        self,
        hash_hex: str,
        node_type: str,  # "root", "internal", "leaf"
        left=None,
        right=None,
        leaf_index: int = None,
        clause_type: str = None,
        is_redacted: bool = False,
    ):
        self.hash_hex = hash_hex
        self.node_type = node_type
        self.left = left
        self.right = right
        self.leaf_index = leaf_index
        self.clause_type = clause_type
        self.is_redacted = is_redacted

    def to_dict(self) -> dict:
        result = {
            "hash": self.hash_hex,
            "type": self.node_type,
        }
        if self.leaf_index is not None:
            result["leaf_index"] = self.leaf_index
        if self.clause_type is not None:
            result["clause_type"] = self.clause_type
        if self.is_redacted:
            result["is_redacted"] = self.is_redacted
        if self.left:
            result["left"] = self.left.to_dict()
        if self.right:
            result["right"] = self.right.to_dict()
        return result


def build_merkle_tree_hierarchy(
    leaf_hashes: List[bytes],
    clause_types: List[str] = None,
    redacted_indices: List[int] = None,
) -> MerkleTreeNode:
    """Build full visual hierarchy of the tree for MerkleInspector."""
    n = len(leaf_hashes)
    redacted_set = set(redacted_indices or [])

    def _build_subtree(sub_leaves: List[bytes], start_idx: int) -> MerkleTreeNode:
        m = len(sub_leaves)
        if m == 1:
            leaf_idx = start_idx
            c_type = clause_types[leaf_idx] if clause_types and leaf_idx < len(clause_types) else None
            return MerkleTreeNode(
                hash_hex=sub_leaves[0].hex(),
                node_type="leaf",
                leaf_index=leaf_idx,
                clause_type=c_type,
                is_redacted=(leaf_idx in redacted_set),
            )

        k = largest_power_of_two_less_than(m)
        left_node = _build_subtree(sub_leaves[:k], start_idx)
        right_node = _build_subtree(sub_leaves[k:], start_idx + k)
        node_hash = compute_internal_node(
            bytes.fromhex(left_node.hash_hex),
            bytes.fromhex(right_node.hash_hex),
        )
        return MerkleTreeNode(
            hash_hex=node_hash.hex(),
            node_type="internal",
            left=left_node,
            right=right_node,
        )

    if n == 0:
        return MerkleTreeNode(
            hash_hex=hashlib.sha256(b"").hexdigest(),
            node_type="root",
        )

    tree = _build_subtree(leaf_hashes, 0)
    tree.node_type = "root" if n == 1 else tree.node_type
    return tree
