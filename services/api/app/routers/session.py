"""
NyayaGraph Session, Actor and Health Router

Strictly implements SHL-01, SHL-02, SHL-03, Section 8.5, and 8.6:
- GET /api/actors: seeded demo profiles for one-click role switcher
- POST /api/session: sets signed session cookie (itsdangerous)
- DELETE /api/session: clears cookie
- GET /api/health: liveness, DB status, bench keys status
"""

import os
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db

# Root of the repo is 4 levels up from this file (app/routers/session.py)
REPO_ROOT = Path(__file__).resolve().parents[4]

router = APIRouter(tags=["session"])

SESSION_SECRET = os.getenv("SESSION_SECRET", "nyayagraph-dev-session-secret-change-me-in-production-min-32-chars")
COOKIE_NAME = "nyayagraph_session"
MAX_AGE_SECONDS = 8 * 3600  # 8 hours

serializer = URLSafeTimedSerializer(SESSION_SECRET)

# Seeded Demo Actors strictly per Section 2.1, 2.3, and 14.2
SEEDED_ACTORS = [
    {
        "id": "actor-issuer-dlhc-04",
        "role": "ISSUER",
        "display_name": "Registrar, Delhi High Court (DB-IV)",
        "bench_id": "DLHC-DB-04",
        "bar_id": None,
    },
    {
        "id": "actor-lawyer-9921",
        "role": "LAWYER",
        "display_name": "Adv. Vikram Malhotra",
        "bench_id": None,
        "bar_id": "ADV-DL-9921",
    },
    {
        "id": "actor-lawyer-4410",
        "role": "LAWYER",
        "display_name": "Adv. Priya Sharma",
        "bench_id": None,
        "bar_id": "ADV-DL-4410",
    },
    {
        "id": "actor-admin-01",
        "role": "ADMIN",
        "display_name": "Platform Administrator",
        "bench_id": None,
        "bar_id": None,
    },
]


class SessionRequest(BaseModel):
    actor_id: str


class SessionResponse(BaseModel):
    actor_id: str
    role: str
    display_name: str
    bench_id: Optional[str] = None
    bar_id: Optional[str] = None


def to_session_response(a: dict) -> SessionResponse:
    return SessionResponse(
        actor_id=a.get("id") or a.get("actor_id"),
        role=a["role"],
        display_name=a["display_name"],
        bench_id=a.get("bench_id"),
        bar_id=a.get("bar_id"),
    )


def get_current_actor(
    request: Request,
    db: Session = Depends(get_db),
) -> Optional[dict]:
    """
    Dependency to resolve authenticated actor from signed cookie or X-Actor-Id header.
    Returns None if public/unauthenticated.
    """
    # 1. Check development/test header
    dev_actor_id = request.headers.get("X-Actor-Id")
    if dev_actor_id:
        for a in SEEDED_ACTORS:
            if a["id"] == dev_actor_id:
                return a
        # Also check db
        row = db.execute(text("SELECT id, role, display_name, bench_id, bar_id FROM actors WHERE id = :id"), {"id": dev_actor_id}).mappings().first()
        if row:
            return dict(row)

    # 2. Check signed cookie
    cookie = request.cookies.get(COOKIE_NAME)
    if not cookie:
        return None

    try:
        data = serializer.loads(cookie, max_age=MAX_AGE_SECONDS)
        actor_id = data.get("actor_id")
        for a in SEEDED_ACTORS:
            if a["id"] == actor_id:
                return a
        row = db.execute(text("SELECT id, role, display_name, bench_id, bar_id FROM actors WHERE id = :id"), {"id": actor_id}).mappings().first()
        if row:
            return dict(row)
        return None
    except (BadSignature, SignatureExpired):
        return None


def require_role(*allowed_roles: str):
    """Enforce role authorization on protected routes."""
    def role_checker(actor: Optional[dict] = Depends(get_current_actor)):
        if not actor:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "UNAUTHORIZED", "message": "Authentication required", "details": {}},
            )
        if actor.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": f"Role '{actor.get('role')}' cannot access this resource", "details": {}},
            )
        return actor
    return role_checker


@router.get("/api/actors", response_model=List[SessionResponse])
def list_actors(db: Session = Depends(get_db)):
    """List seeded demo identities for the one-click role switcher."""
    return [to_session_response(a) for a in SEEDED_ACTORS]


@router.get("/api/session", response_model=Optional[SessionResponse])
def get_session(actor: Optional[dict] = Depends(get_current_actor)):
    """Get active session details."""
    if not actor:
        return None
    return to_session_response(actor)


@router.post("/api/session", response_model=SessionResponse)
def create_session(req: SessionRequest, response: Response, db: Session = Depends(get_db)):
    """Set signed session cookie for the given actor ID."""
    target_actor = None
    for a in SEEDED_ACTORS:
        if a["id"] == req.actor_id:
            target_actor = a
            break

    if not target_actor:
        row = db.execute(text("SELECT id, role, display_name, bench_id, bar_id FROM actors WHERE id = :id"), {"id": req.actor_id}).mappings().first()
        if row:
            target_actor = dict(row)

    if not target_actor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ACTOR_NOT_FOUND", "message": f"Actor with ID '{req.actor_id}' not found", "details": {}},
        )

    # Sign session token
    token = serializer.dumps({
        "actor_id": target_actor["id"],
        "role": target_actor["role"],
    })

    # Set httpOnly cookie
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=False,  # Local development / demo
    )

    return to_session_response(target_actor)


@router.delete("/api/session")
def clear_session(response: Response):
    """Clear session cookie."""
    response.delete_cookie(key=COOKIE_NAME)
    return {"message": "Session cleared"}


@router.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    """Liveness, DB connectivity and bench key status for preflight."""
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    private_keys_path = REPO_ROOT / "secrets" / "bench_keys_private.json"
    keys_ok = private_keys_path.exists()

    ai_enabled = os.getenv("AI_ENABLED", "true").lower() == "true"

    return {
        "status": "healthy" if db_ok and keys_ok else "degraded",
        "database": "connected" if db_ok else "unreachable",
        "bench_keys": "loaded" if keys_ok else "missing",
        "ai_enabled": ai_enabled,
    }
