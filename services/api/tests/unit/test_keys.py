"""
Unit tests verifying ADM-01 and key security rules:
- Permissions 0600 on secrets file
- Proper Ed25519 signing / verification
- Key file excluded by git
"""

import json
import os
from pathlib import Path
import subprocess
import pytest

from app.crypto.signing import sign_message, verify_signature

# File is at: <repo_root>/services/api/tests/unit/test_keys.py
REPO_ROOT = Path(__file__).resolve().parents[4]
PRIVATE_KEY_FILE = REPO_ROOT / "secrets" / "bench_keys_private.json"
PUBLIC_KEY_FILE = REPO_ROOT / "seed" / "bench_keys_public.json"


def test_private_key_permissions_and_contents():
    """ADM-01: Check permissions 0600 and key validity."""
    assert PRIVATE_KEY_FILE.exists(), "Private key file must exist"

    # Check file mode permissions: 0o600 (-rw-------)
    stat_mode = os.stat(PRIVATE_KEY_FILE).st_mode
    permissions = oct(stat_mode & 0o777)
    assert permissions == "0o600", f"Expected 0o600 permissions, got {permissions}"

    with open(PRIVATE_KEY_FILE, "r") as f:
        priv_data = json.load(f)

    assert "DLHC-DB-04" in priv_data
    bench = priv_data["DLHC-DB-04"]
    assert len(bench["ed25519_private_key_hex"]) == 64
    assert len(bench["ed25519_public_key_hex"]) == 64

    # Test signing and verifying a message
    msg = b"judicial order validity check"
    sig = sign_message(msg, bench["ed25519_private_key_hex"])
    assert verify_signature(sig, msg, bench["ed25519_public_key_hex"]) is True


def test_private_key_excluded_from_git():
    """ADM-01: Ensure private key file is ignored by git."""
    result = subprocess.run(
        ["git", "status", "--porcelain", str(PRIVATE_KEY_FILE)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.stdout.strip() == "", "Private key file must NOT be tracked or staged in git"
