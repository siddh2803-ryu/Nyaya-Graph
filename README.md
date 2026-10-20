# NyayaGraph (LexVault)

> **Judicial Document Integrity & Temporal Enforcement Platform**  
> *Single Source of Truth: PRD v3 (Reforged '26 BPIT Delhi — Team Eclipse)*

NyayaGraph enables anyone to verify, in **under 3 seconds**, whether an Indian court order is genuine down to the exact word and whether it remains legally in force.

---

## The Four Mandatory Pillars

1. **Clause-Level Merkle Tree**: Every court order is decomposed into canonicalized clauses (`c14n-v1`), structured as an RFC 6962 Merkle tree, and signed with the issuing bench's Ed25519 key. Tampering is localized to the exact clause and modified words (e.g. ₹5,00,000 altered to ₹50,000).
2. **Temporal Case-State DAG**: Anti-replay protection for vacated, stayed, or modified orders. Orders are append-only nodes in a hash-linked Directed Acyclic Graph (`node_hash = SHA256(merkle_root || parent_node_hash || state_effect || issued_at)`). Enforceability (`IN_FORCE`, `MODIFIED`, `VACATED`, `DISPOSED`) is dynamically derived, never updated in place.
3. **Merkle Selective-Disclosure Redaction**: Counsel can redact sensitive factual or witness clauses while the operative directive cryptographically verifies against the bench's public key.
4. **AI Legal Obligation Extractor**: Extracts compliance deadlines, surety amounts, and maps legacy statutes (IPC/CrPC) to new codes (BNS/BNSS) with strict regex grounding and 100% offline fallback.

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
   ├─► app/db:      models.py, session.py, migrations/ (Alembic)
   └─► PostgreSQL 16 (or SQLite local fallback)
```

---

## Quickstart

### Prerequisites
- Python 3.11+
- Node.js 20+
- (Optional) Docker & Docker Compose

### 1. Environment Setup
```bash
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
