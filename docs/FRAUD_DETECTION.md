# Online Fraud Detection & Fixture Verification Guide

NyayaGraph (`https://github.com/siddh2803-ryu/Nyaya-Graph`) verifies court order PDFs deterministically in volatile memory (`services/api/app/verify/verifier.py`) with zero LLM calls in the verification path and zero uploaded document retention.

---

## Real-World Online Fraud Scenarios

### 1. Fake Court Orders & "Digital Arrest" Scams
Fraudsters commonly circulate fabricated PDFs over WhatsApp, Telegram, or email impersonating High Courts or law enforcement to intimidate victims into transferring money.
- **How NyayaGraph catches it**: Step 0 checks for a NyayaGraph XMP manifest (`extract_manifest_from_pdf`) and signed QR payload (`extract_qr_from_pdf`). If neither is present, verification returns `RED` with `NOT_NYAYAGRAPH_DOCUMENT`. If present but signed with an unrecognized or forged key, it returns `RED` with `SIGNATURE_INVALID`.

### 2. Monetary & Directive Tampering
Scammers take a legitimate PDF and edit a single number or directive (for example, changing `₹5,00,000` to `₹50,000` or altering a compliance deadline).
- **How NyayaGraph catches it**: Each clause is normalized with `c14n-v1` (UTF-8 NFC + whitespace canonicalization), combined with its 16-byte salt, and hashed into an RFC 6962 Merkle tree. Any mismatch between the recomputed Merkle root and the signed root triggers `RED` (`TAMPERED`) and runs `compute_word_diff` to pinpoint the modified clause and words.

### 3. Vacated / Disposed Order Replay Fraud
An adversary presents an older, genuinely signed interim stay or bail order even after the court later vacated or disposed of it.
- **How NyayaGraph catches it**: Step 3 traverses the append-only Case-State DAG (`get_case_order_nodes`, `compute_dag_statuses`). If a subsequent order vacated or disposed of the presented order, the verdict is `RED` (`SUPERSEDED`). If modified, the verdict is `AMBER` (`MODIFIED`).

### 4. QR-Swap Attacks
An attacker copies a legitimate signed QR stamp from Order A onto fraudulent text in Order B.
- **How NyayaGraph catches it**: Before signature verification, `verifier.py` cross-checks `order_id` and `merkle_root` between the XMP manifest and the QR payload. Any mismatch immediately fails with `RED` (`TAMPERED`).

### 5. Compromised / Revoked Bench Keys
If a bench's signing key is rotated or revoked, orders claiming an `issued_at` timestamp at or after `revoked_at` are rejected with `RED` (`KEY_REVOKED`).

---

## Adversarial Test Fixture Matrix (`F01`–`F12`)

Run `make fixtures` (or inspect `scripts/make_fixtures.py`) to generate all 12 verification test fixtures in `data/fixtures/`:

| Fixture | File | Scenario Simulated | Verdict | Reason Code |
| :--- | :--- | :--- | :--- | :--- |
| **F1** | `F01_in_force_untouched.pdf` | Latest authentic `IN_FORCE` order, untouched | `GREEN` | `VERIFIED_IN_FORCE` |
| **F2** | `F02_operative_clause_tampered.pdf` | Operative clause altered (`Rs. 5,00,000` → `Rs. 50,000`) | `RED` | `TAMPERED` |
| **F3** | `F03_two_clauses_tampered.pdf` | Two separate clauses modified | `RED` | `TAMPERED` |
| **F4** | `F04_redacted_export.pdf` | Selective-disclosure redacted export of an in-force order | `GREEN` | `VERIFIED_IN_FORCE` |
| **F5** | `F05_redacted_tampered.pdf` | Redacted export with a visible clause altered | `RED` | `TAMPERED` |
| **F6** | `F06_superseded_vacated.pdf` | Untouched earlier order after a vacating order was issued | `RED` | `SUPERSEDED` |
| **F7** | `F07_modified_order.pdf` | Untouched earlier order later modified (not vacated) | `AMBER` | `MODIFIED` |
| **F8** | `F08_signature_invalid.pdf` | Order signed with a key absent from `bench_keys` registry | `RED` | `SIGNATURE_INVALID` |
| **F9** | `F09_unrelated_pdf.pdf` | Arbitrary non-NyayaGraph PDF document | `RED` | `NOT_NYAYAGRAPH_DOCUMENT` |
| **F10** | `F10_xmp_stripped.pdf` | Authentic order re-saved with XMP metadata stripped | `GREEN` | `VERIFIED_IN_FORCE` |
| **F11** | `F11_key_revoked.pdf` | Order signed after the bench key's `revoked_at` timestamp | `RED` | `KEY_REVOKED` |
| **F12** | `F12_mismatched_qr.pdf` | Order A's QR stamp pasted onto Order B's text | `RED` | `TAMPERED` |

You can validate the entire fixture pipeline automatically via:
```bash
pytest services/api/tests/integration/test_verify_fixtures.py -v
```
