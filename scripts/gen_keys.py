#!/usr/bin/env python3
"""
NyayaGraph Bench Keypair Generator CLI

Strictly satisfies ADM-01, ADM-02, Section 9.6:
- Generates Ed25519 keypair per seeded bench.
- Private keys written to local secrets file with strict permissions 0600.
- Secrets file excluded from git repository.
- Public keys formatted for bench_keys table registration.
"""

import json
import os
from pathlib import Path
import sys

# Ensure api directory is on path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "services" / "api"))

from app.crypto.signing import generate_keypair

SECRETS_DIR = REPO_ROOT / "secrets"
PRIVATE_KEY_FILE = SECRETS_DIR / "bench_keys_private.json"
PUBLIC_KEY_FILE = REPO_ROOT / "seed" / "bench_keys_public.json"

SEEDED_BENCHES = [
    {
        "bench_id": "DLHC-DB-04",
        "court_name": "High Court of Delhi, Division Bench IV",
        "valid_from": "2026-01-01T00:00:00Z",
    }
]


def generate_and_save_keys() -> None:
    SECRETS_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)

    # Check if keys already exist to avoid overwriting unless asked
    existing_private = {}
    if PRIVATE_KEY_FILE.exists():
        try:
            with open(PRIVATE_KEY_FILE, "r") as f:
                existing_private = json.load(f)
        except Exception:
            existing_private = {}

    private_records = dict(existing_private)
    public_records = []

    for bench in SEEDED_BENCHES:
        bench_id = bench["bench_id"]
        if bench_id in private_records:
            priv_hex = private_records[bench_id]["ed25519_private_key_hex"]
            pub_hex = private_records[bench_id]["ed25519_public_key_hex"]
        else:
            priv_hex, pub_hex = generate_keypair()
            private_records[bench_id] = {
                "bench_id": bench_id,
                "court_name": bench["court_name"],
                "ed25519_private_key_hex": priv_hex,
                "ed25519_public_key_hex": pub_hex,
            }

        public_records.append({
            "bench_id": bench_id,
            "court_name": bench["court_name"],
            "ed25519_public_key_hex": pub_hex,
            "key_status": "ACTIVE",
            "valid_from": bench["valid_from"],
            "valid_to": None,
            "revoked_at": None,
        })

    # Write private keys with permissions 0600
    with open(PRIVATE_KEY_FILE, "w") as f:
        json.dump(private_records, f, indent=2)

    os.chmod(PRIVATE_KEY_FILE, 0o600)

    # Write public registry seed file
    PUBLIC_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(PUBLIC_KEY_FILE, "w") as f:
        json.dump(public_records, f, indent=2)

    print(f"Generated/verified keys for {len(SEEDED_BENCHES)} benches.")
    print(f"Private keys secured at: {PRIVATE_KEY_FILE} (permissions: 0600)")
    print(f"Public keys saved at:    {PUBLIC_KEY_FILE}")


if __name__ == "__main__":
    generate_and_save_keys()
