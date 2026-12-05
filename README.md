# NyayaGraph

> **Anti-Fraud Judicial Document Verification & Temporal Enforcement Platform**  
> **Repository:** [https://github.com/siddh2803-ryu/Nyaya-Graph](https://github.com/siddh2803-ryu/Nyaya-Graph) · **Author:** [siddh2803-ryu](https://github.com/siddh2803-ryu)

NyayaGraph is an open-source cryptographic verification platform built to help citizens, advocates, financial institutions, and public registries **protect themselves from online legal and court-order fraud** in **under 3 seconds**.

---

## Why NyayaGraph? Fighting Online Fraud

Across India and globally, scammers increasingly weaponize **forged court orders, fabricated arrest or freeze notices ("digital arrest" scams), tampered PDFs with altered settlement or surety amounts, and outdated/vacated interim orders** sent over WhatsApp, email, and messaging platforms. Ordinary citizens and compliance teams often have no fast, reliable way to check whether a judicial PDF is authentic or still legally enforceable.

NyayaGraph closes this trust gap deterministically—without relying on guesswork or storing uploaded citizen documents:

- **Detects Forged & Fake Court Orders Instantly**: Any PDF lacking a valid bench-signed Ed25519 cryptographic manifest and QR payload is immediately flagged as `NOT_NYAYAGRAPH_DOCUMENT` or `SIGNATURE_INVALID`.
- **Pinpoints Word-Level Tampering**: Using clause-level RFC 6962 Merkle trees, if a fraudster alters even a single digit (e.g., changing `₹5,00,000` to `₹50,000` or editing a party name/deadline), NyayaGraph isolates the exact compromised clause and word diff.
- **Stops Stale & Vacated Order Replay Frauds**: An append-only **Case-State Directed Acyclic Graph (DAG)** tracks subsequent orders (`STAY`, `MODIFY`, `VACATE`, `DISPOSE`) so a fraudster cannot present an authentic-looking older order that has already been vacated or superseded.
- **Prevents QR-Swap & Revoked-Key Exploits**: Cross-checks embedded PDF XMP metadata against the printed QR code and verifies bench key status/revocation timestamps against the public key registry.
- **Privacy-First Zero-Retention Verification**: Uploaded PDFs are verified purely in volatile memory (`0 bytes persisted` to disk) for citizen safety and DPDP Act 2023 alignment.

---

## The Four Mandatory Pillars

1. **Clause-Level Merkle Tree**: Every court order is decomposed into canonicalized clauses (`c14n-v1`), structured as an RFC 6962 Merkle tree with 16-byte per-clause salts, and signed with the issuing bench's Ed25519 key. Tampering is localized to the exact clause and modified words (e.g., `₹5,00,000` altered to `₹50,000`).
2. **Temporal Case-State DAG**: Anti-replay protection for vacated, stayed, or modified orders. Orders are append-only nodes in a hash-linked Directed Acyclic Graph (`node_hash = SHA256(merkle_root || parent_node_hash || state_effect || issued_at)`). Enforceability (`IN_FORCE`, `MODIFIED`, `VACATED`, `DISPOSED`) is dynamically derived, never updated in place.
3. **Merkle Selective-Disclosure Redaction**: Counsel can redact sensitive factual or witness clauses while the operative directive cryptographically verifies against the bench's public key.
4. **Statutory & Obligation Extraction**: Extracts compliance deadlines, surety amounts, and maps legacy statutes (`IPC` / `CrPC`) to new codes (`BNS` / `BNSS`) using deterministic regex grounding and offline lookup tables (`data/statute_map.json`).

---

## Online Fraud Vectors Prevented

| Fraud Scenario | How Fraudsters Operate | How NyayaGraph Protects You |
| :--- | :--- | :--- |
| **Fake Court Order / "Digital Arrest" Notice** | Scammers send fabricated PDFs claiming arrest, asset freeze, or summons from a High Court | Rejects any PDF without a valid bench Ed25519 signature (`NOT_NYAYAGRAPH_DOCUMENT` / `SIGNATURE_INVALID`) |
| **Altered Amount or Directive** | A real order PDF is edited to change `₹5,00,000` to `₹50,000` or alter bail/stay conditions | Recomputes RFC 6962 leaf hashes (`c14n-v1`) and highlights the exact tampered clause and word diff (`TAMPERED`) |
| **Stale / Vacated Order Replay** | Presenting an authentic earlier stay/injunction order after it was later vacated or disposed | Evaluates the append-only Case-State DAG and flags the order as `RED` (`SUPERSEDED`) or `AMBER` (`MODIFIED`) |
| **QR-Swap Attack** | Copying a genuine QR stamp from Order A onto fraudulent text from Order B | Cross-validates QR `order_id` and `merkle_root` against the XMP manifest and clause leaves (`TAMPERED`) |
| **Compromised / Revoked Key** | Issuing orders using a bench signing key after its revocation timestamp | Checks `bench_keys` registry status and `revoked_at <= issued_at` (`KEY_REVOKED`) |
| **Metadata Stripping** | Re-saving a legitimate PDF to strip XMP metadata | Reconstructs visible clauses from the PDF text stream and validates against the signed QR root |

---

## Verification Verdicts & Reason Codes

The deterministic verification pipeline (`services/api/app/verify/verifier.py`) outputs one of three verdicts:

- `GREEN` — `VERIFIED_IN_FORCE`: Valid Ed25519 bench signature, intact RFC 6962 Merkle root (including valid redacted copies), and currently `IN_FORCE` in the Case-State DAG.
- `AMBER` — `MODIFIED` or `STATUS_UNKNOWN_OFFLINE`: Cryptographically authentic and untampered, but subsequently modified by a later order (or status registry offline).
- `RED` — `TAMPERED`, `SUPERSEDED`, `SIGNATURE_INVALID`, `KEY_REVOKED`, or `NOT_NYAYAGRAPH_DOCUMENT`: Forged, altered, signed by a revoked/unknown key, or legally vacated/disposed.

---

## Architecture Overview

```
Browser (Next.js 15 App Router, Tailwind, shadcn/ui, Lucide)
   │
   ├─► /api/* (Rewritten to FastAPI Backend)
   │
FastAPI Service (Python 3.11/3.12, Uvicorn, Pydantic v2)
   ├─► app/crypto:  canonical.py, merkle.py, signing.py, payload.py
   ├─► app/dag:     rules.py, status.py, integrity.py
   ├─► app/pdf:     stamp.py, xmp.py, qr.py, extract.py
   ├─► app/verify:  verifier.py, diff.py
   ├─► app/db:      models.py, session.py, migrations/ (Alembic)
   └─► PostgreSQL 16 (or SQLite local fallback)
```

---

## Quickstart

### Prerequisites
- Python 3.11+
- Node.js 20+
- (Optional) Docker & Docker Compose

### 1. Clone & Environment Setup
```bash
git clone https://github.com/siddh2803-ryu/Nyaya-Graph.git
cd Nyaya-Graph
cp .env.example .env
```

### 2. Generate Bench Keypair
Generates Ed25519 keypair for seeded benches. Private keys are saved to `secrets/bench_keys_private.json` with strict `0600` permissions (excluded by git), and public keys are stored in `seed/bench_keys_public.json`:
```bash
make keys
```

### 3. Run with Docker Compose
```bash
make up
# Access Web UI at http://localhost:3000
# Access API Docs at http://localhost:8000/docs
```

### 4. Running Natively (Without Docker)

#### Backend (Terminal 1)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r services/api/requirements.txt
cd services/api && alembic upgrade head && cd ../..
PYTHONPATH=services/api uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

#### Frontend (Terminal 2)
```bash
cd apps/web
npm install
npm run dev
# Open http://localhost:3000
```

---

## Testing & Preflight Verification

Run the full automated test suite:
```bash
make test
```

Run the preflight verification check:
```bash
make preflight
```

### Running Specific Test Suites
```bash
# RFC 6962 and Crypto test vectors
pytest services/api/tests/unit/test_crypto_vectors.py -v

# Case-State DAG supersession rules (DAG-03 to DAG-07)
pytest services/api/tests/unit/test_dag_rules.py -v

# Bench key permissions and security
pytest services/api/tests/unit/test_keys.py -v

# Append-only database triggers & views
pytest services/api/tests/unit/test_db_views.py -v

# Session and role switcher endpoints
pytest services/api/tests/unit/test_session.py -v
```

---

## Role Switcher & Seeded Personas

The persistent top bar provides instant, 1-click role switching without passwords:
* **Court Issuer**: Registrar, Delhi High Court (`DLHC-DB-04`) ➔ `/court`
* **Advocate**: Adv. Vikram Malhotra (`ADV-DL-9921`) ➔ `/vault`
* **Advocate**: Adv. Priya Sharma (`ADV-DL-4410`) ➔ `/vault`
* **Forensic Verifier**: Public surface (no login required) ➔ `/verify`
* **Platform Admin**: System Administrator ➔ `/admin`

---

## Seeding Demo Data & Fraud Test Fixtures

Populate the local database with realistic court cases, signed orders, and 12 adversarial fraud-detection PDF fixtures (`F01`–`F12` in `data/fixtures/`):

```bash
make seed       # Loads bench keys, actors, and demo cases into the DB
make fixtures   # Generates F01–F12 PDFs covering tampering, QR swap, revocation, and supersession
```

---

## Core API Endpoints

| Method & Path | Purpose |
| :--- | :--- |
| `POST /api/verify` | Verify an uploaded PDF in volatile memory (`GREEN` / `AMBER` / `RED` + clause diffs) |
| `GET /api/public/orders/{id}/status` | Query current derived enforceability status for an order |
| `GET /api/public/bench-keys` | Fetch registered bench Ed25519 public keys and revocation metadata |
| `GET /api/cases` / `POST /api/cases` | List or create judicial cases (CNR-indexed) |
| `GET /api/cases/{cnr}/dag` | Retrieve the append-only Case-State DAG for a case |
| `GET /api/cases/{cnr}/integrity` | Validate hash-chain integrity across all nodes in a case DAG |
| `POST /api/cases/{cnr}/orders` | Issue a new signed order node linked to its parent DAG hash |
| `GET /api/orders/{order_id}/pdf` | Download stamped PDF (supports selective-disclosure redaction) |
| `GET /api/health` | Service health check |

---

## Documentation

* [Online Fraud Detection & Fixture Guide](docs/FRAUD_DETECTION.md) — Detailed breakdown of the 12 fraud-verification fixtures (`F01`–`F12`) and deterministic verdict rules.
* [Cryptographic Architecture & API Spec](docs/ARCHITECTURE.md) — `c14n-v1` canonicalization, RFC 6962 Merkle proofs, Ed25519 signing, XMP/QR dual embedding, and DAG traversal.
* [Contributing Guidelines](CONTRIBUTING.md) — Development workflow, testing checks, and commit guidelines.
* [Security Policy](SECURITY.md) — Threat model, key custody boundaries, and responsible vulnerability disclosure.

---

## Roadmap

Planned enhancements for upcoming iterations on [`siddh2803-ryu/Nyaya-Graph`](https://github.com/siddh2803-ryu/Nyaya-Graph):

- [ ] **QR-Only Mobile Scan Flow**: Instant verification directly from scanned QR payloads (`POST /api/verify` QR mode) for citizens without the original PDF file.
- [ ] **Fraud Alert & Scam Pattern Classifier**: Heuristic flagging of common "digital arrest" and impersonation phrasing in non-NyayaGraph PDFs.
- [ ] **External Court Registry Sync**: Pluggable adapter interface for syncing public bench keys and revocation lists across multiple High Courts.
- [ ] **Batch Compliance Verification**: Bulk CSV/PDF verification endpoint and reporting dashboard for banks, registrars, and compliance teams.
- [ ] **Offline CLI Verifier**: Standalone Python CLI tool for verifying NyayaGraph PDFs in air-gapped environments against exported public bench keys.

---

## Author & License

Maintained by **[siddh2803-ryu](https://github.com/siddh2803-ryu)** at **[https://github.com/siddh2803-ryu/Nyaya-Graph](https://github.com/siddh2803-ryu/Nyaya-Graph)**.  
Licensed under the [MIT License](LICENSE).
