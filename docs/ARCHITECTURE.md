# NyayaGraph Architecture & Cryptographic Specification

This document summarizes the implemented cryptographic primitives, temporal DAG model, PDF stamping pipeline, and service architecture in [`siddh2803-ryu/Nyaya-Graph`](https://github.com/siddh2803-ryu/Nyaya-Graph).

---

## 1. Clause Canonicalization & RFC 6962 Merkle Tree

Implemented in `services/api/app/crypto/canonical.py` and `services/api/app/crypto/merkle.py`:

- **Canonicalization (`c14n-v1`)**: Normalizes clause text with UTF-8 NFC normalization and deterministic whitespace handling before hashing.
- **Leaf Hash**:
  ```text
  leaf_i = SHA256( 0x00 || utf8(order_id) || 0x1F || uint32_be(i) || salt_i[16 bytes] || utf8(c14n(clause_i)) )
  ```
- **Internal Node Hash**:
  ```text
  node(l, r) = SHA256( 0x01 || l || r )
  ```
- **Tree Root (`rfc6962_merkle_tree_hash`)**: Splits at the largest power of two `k < n` per RFC 6962.
- **Selective-Disclosure Redaction**: Redacted leaves substitute their precomputed 32-byte `leaf_hash` directly into the tree so the Merkle root still verifies against the bench signature without revealing sensitive clause text.

---

## 2. Bench Key Custody & Ed25519 Signing

Implemented in `services/api/app/crypto/signing.py`, `services/api/app/crypto/payload.py`, and `scripts/gen_keys.py`:

- Issuing benches use **Ed25519 (RFC 8032)** keypairs.
- Private keys are stored locally in `secrets/bench_keys_private.json` (`0600` file permissions, ignored by git).
- Public keys and revocation status/timestamps are stored in `seed/bench_keys_public.json` and the `bench_keys` database table.
- Signatures cover the canonical JSON serialization (`to_canonical_json_bytes`) of:
  `v`, `c14n`, `case_cnr`, `order_id`, `bench_id`, `merkle_root`, `parent_node_hash`, `state_effect`, and `issued_at`.

---

## 3. Append-Only Case-State DAG

Implemented in `services/api/app/dag/integrity.py`, `services/api/app/dag/rules.py`, `services/api/app/dag/status.py`, and `services/api/app/db/models.py`:

- **Genesis Parent Hash**: `0` repeated 64 hex characters (`GENESIS_PARENT_HASH`).
- **Node Hash**:
  ```text
  node_hash = SHA256( merkle_root_bytes || 0x1F || parent_node_hash_bytes || 0x1F || utf8(state_effect) || 0x1F || utf8(issued_at_iso) )
  ```
- **Immutability Enforcement**: Database triggers prevent `UPDATE` or `DELETE` mutations on append-only order records, while `PUT`/`PATCH` routes on `/api/orders/{order_id}` are explicitly rejected.
- **Derived Status**: Legal standing (`IN_FORCE`, `MODIFIED`, `VACATED`, `DISPOSED`) is computed dynamically by traversing the case DAG rather than mutating historical rows.

---

## 4. Dual-Channel PDF Stamping & Extraction

Implemented in `services/api/app/pdf/`:

- `stamp.py`: Renders structured court orders with clause markers and verification stamps.
- `xmp.py`: Embeds the full signed manifest and clause salts/hashes in PDF XMP metadata.
- `qr.py`: Embeds a signed QR payload onto the document so verification works even if XMP metadata is stripped (`F10`).
- `extract.py`: Extracts XMP manifests, QR payloads, and visible clause text in memory without persisting uploaded PDFs to disk.

---

## 5. Frontend & Backend Stack

- **Web Client (`apps/web`)**: Next.js 15 App Router, React 19, TypeScript, Tailwind CSS, Lucide icons, and `@xyflow/react` for DAG timeline visualization (`/verify`, `/court`, `/vault`, `/privacy`, `/terms`).
- **API Service (`services/api`)**: FastAPI, SQLAlchemy, Alembic migrations, PyMuPDF (`fitz`), and `pytest` unit + integration test suites (`services/api/tests/`).
