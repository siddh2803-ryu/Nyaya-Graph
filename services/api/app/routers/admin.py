"""
NyayaGraph Bench Keys Public & Admin Router

Provides public key discovery for clients and offline verifiers (Section 8.5).
"""

import json
from pathlib import Path
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db

REPO_ROOT = Path(__file__).resolve().parents[4]

router = APIRouter(tags=["admin"])
PUBLIC_KEYS_FILE = REPO_ROOT / "seed" / "bench_keys_public.json"


@router.get("/api/public/bench-keys")
def get_public_bench_keys(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    """
    Public registry of active bench public keys for caching and signature verification.
    """
    # 1. Try DB first
    try:
        rows = db.execute(text("""
            SELECT bench_id, court_name, ed25519_public_key_hex, key_status, valid_from, valid_to, revoked_at
            FROM bench_keys
        """)).mappings().all()
        if rows:
            return [dict(r) for r in rows]
    except Exception:
        pass

    # 2. Fall back to seeded public keys JSON file
    if PUBLIC_KEYS_FILE.exists():
        with open(PUBLIC_KEYS_FILE, "r") as f:
            return json.load(f)

    return []
