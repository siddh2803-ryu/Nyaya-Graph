"""
NyayaGraph Order Issuance, Signing and PDF Router

Strictly implements ISS-01 to ISS-09, Section 3.4, and Section 9.5:
- POST /api/cases/{cnr}/orders: Structured clause entry, Merkle tree calculation, Ed25519 signing & PDF stamping
- POST /api/orders/prefill: Upload draft PDF/text to pre-fill clauses (ISS-02)
- GET /api/orders/{id}: Order detail, clauses, Merkle hierarchy, derived status
- GET /api/orders/{id}/pdf: Official stamped PDF
- Rejects any update/delete with 409 Conflict (ISS-06)
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.routers.session import require_role
from app.crypto.canonical import canonicalise
from app.crypto.merkle import compute_leaf_hash, rfc6962_merkle_tree_hash, build_merkle_tree_hierarchy
from app.crypto.signing import sign_message, signature_to_base64
from app.crypto.payload import build_issuance_payload, to_canonical_json_bytes
from app.dag.rules import StateEffect, validate_state_transition, DAGValidationError
from app.dag.integrity import compute_node_hash, GENESIS_PARENT_HASH
from app.dag.status import OrderNode, compute_dag_statuses
from app.pdf.stamp import generate_stamped_order_pdf
from app.pdf.extract import split_text_or_pdf_to_clauses

# Root of repo is 4 levels up from this file (app/routers/orders.py)
REPO_ROOT = Path(__file__).resolve().parents[4]
router = APIRouter(tags=["orders"])
ORDERS_DIR = REPO_ROOT / "data" / "orders"
PRIVATE_KEYS_FILE = REPO_ROOT / "secrets" / "bench_keys_private.json"


class ClauseInput(BaseModel):
    type: str = Field(..., json_schema_extra={"example": "FACTS"})
    text: str = Field(..., json_schema_extra={"example": "The petitioner challenges demolition notice."})


class OrderIssueRequest(BaseModel):
    state_effect: StateEffect
    parent_order_id: Optional[str] = None
    clauses: List[ClauseInput]


@router.post("/api/orders/prefill")
async def prefill_clauses(
    file: UploadFile = File(...),
    actor: dict = Depends(require_role("ISSUER")),
):
    """
    ISS-02: Upload draft PDF or text to pre-fill clauses with paragraph splitting.
    Issuer reviews/confirms boundaries before signing.
    """
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "FILE_TOO_LARGE", "message": "File exceeds 10 MB limit", "details": {}},
        )

    suggested_clauses = split_text_or_pdf_to_clauses(content, file.filename or "draft.txt")
    return {"clauses": suggested_clauses}


@router.post("/api/cases/{cnr}/orders")
def issue_order(
    cnr: str,
    req: OrderIssueRequest,
    actor: dict = Depends(require_role("ISSUER")),
    db: Session = Depends(get_db),
):
    """
    ISS-01 to ISS-09: Complete order issuance, canonicalisation, Merkle hashing,
    Ed25519 signing, append-only database storage, and official PDF generation.
    """
    # 1. Verify case exists
    case_row = db.execute(
        text("SELECT case_cnr, case_title, court_name, bench_id FROM cases WHERE case_cnr = :cnr"),
        {"cnr": cnr}
    ).mappings().first()

    if not case_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Case '{cnr}' does not exist", "details": {}},
        )

    bench_id = case_row["bench_id"]

    # 2. Validate clauses per Section 9.5 and ISS-01
    clause_count = len(req.clauses)
    if clause_count < 2 or clause_count > 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_CLAUSES",
                "message": f"Order must contain between 2 and 50 clauses, got {clause_count}",
                "details": {},
            },
        )

    types = [c.type for c in req.clauses]
    header_count = types.count("HEADER_META")
    operative_count = types.count("OPERATIVE_DIRECTIVE")

    if header_count != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_CLAUSES",
                "message": f"Order must have exactly one HEADER_META clause, found {header_count}",
                "details": {},
            },
        )

    if operative_count < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_CLAUSES",
                "message": f"Order must have at least one OPERATIVE_DIRECTIVE clause, found {operative_count}",
                "details": {},
            },
        )

    for idx, c in enumerate(req.clauses):
        trimmed = c.text.strip()
        if len(trimmed) < 1 or len(trimmed) > 10000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "INVALID_CLAUSES",
                    "message": f"Clause {idx + 1} character length must be between 1 and 10,000",
                    "details": {},
                },
            )

    # 3. Check existing orders for case & validate parent/transition
    existing_orders = db.execute(
        text("SELECT order_id, case_cnr, state_effect, issued_at, node_hash FROM orders WHERE case_cnr = :cnr"),
        {"cnr": cnr}
    ).mappings().all()

    existing_order_ids = {o["order_id"] for o in existing_orders}
    existing_effects = {StateEffect(o["state_effect"]) for o in existing_orders}

    parent_node_hash = GENESIS_PARENT_HASH

    if len(existing_orders) == 0:
        # Genesis order: cannot have parent
        if req.parent_order_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_PARENT", "message": "First order of a case cannot have a parent", "details": {}},
            )
    else:
        # Later order: must specify valid parent in the same case (ISS-03)
        if not req.parent_order_id or req.parent_order_id not in existing_order_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "INVALID_PARENT",
                    "message": f"Parent order '{req.parent_order_id}' does not exist in case '{cnr}'",
                    "details": {},
                },
            )

        parent_row = next(o for o in existing_orders if o["order_id"] == req.parent_order_id)
        parent_node_hash = parent_row["node_hash"]

        # Validate legal transition (Section 9.5)
        try:
            validate_state_transition(
                new_effect=req.state_effect,
                parent_orders=[{"order_id": parent_row["order_id"], "state_effect": parent_row["state_effect"]}],
                case_ancestor_effects=existing_effects,
            )
        except DAGValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": e.code, "message": e.message, "details": {}},
            )

    # 4. Generate unique Order ID (ISS-07: ORD-YYYY-MMDD-NN)
    now_utc = datetime.now(timezone.utc)
    date_prefix = now_utc.strftime("%Y-%m%d")
    issued_at_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Determine sequence NN
    today_orders_count = db.execute(
        text("SELECT COUNT(*) FROM orders WHERE order_id LIKE :prefix"),
        {"prefix": f"ORD-{date_prefix}-%"}
    ).scalar() or 0
    order_id = f"ORD-{date_prefix}-{today_orders_count + 1:02d}"

    # 5. Canonicalise clauses, generate 16-byte random salts, compute leaf hashes (ISS-04)
    processed_clauses = []
    leaf_hashes_bytes = []

    for idx, c in enumerate(req.clauses):
        salt = os.urandom(16)
        c14n_text = canonicalise(c.text)
        leaf_hash = compute_leaf_hash(order_id, idx, salt, c14n_text, already_canonical=True)
        leaf_hashes_bytes.append(leaf_hash)

        processed_clauses.append({
            "index": idx,
            "type": c.type,
            "display_text": c.text,
            "canonical_text": c14n_text,
            "salt": salt,
            "leaf_hash": leaf_hash.hex(),
        })

    # Compute RFC 6962 Merkle Root
    merkle_root_bytes = rfc6962_merkle_tree_hash(leaf_hashes_bytes)
    merkle_root_hex = merkle_root_bytes.hex()

    # Compute DAG Node Hash (DAG-01)
    node_hash = compute_node_hash(
        merkle_root_hex=merkle_root_hex,
        parent_node_hash_hex=parent_node_hash,
        state_effect=req.state_effect.value,
        issued_at_iso=issued_at_iso,
    )

    # 6. Retrieve bench Ed25519 signing key and sign payload (ISS-05)
    if not PRIVATE_KEYS_FILE.exists():
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "SIGNING_KEY_UNAVAILABLE",
                "message": "Bench private key file missing. Run 'make keys' to generate keys.",
                "details": {},
            },
        )

    with open(PRIVATE_KEYS_FILE, "r") as f:
        priv_keys = json.load(f)

    if bench_id not in priv_keys:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "SIGNING_KEY_UNAVAILABLE",
                "message": f"No active signing key registered for bench '{bench_id}'",
                "details": {},
            },
        )

    bench_priv_hex = priv_keys[bench_id]["ed25519_private_key_hex"]

    payload = build_issuance_payload(
        case_cnr=cnr,
        order_id=order_id,
        bench_id=bench_id,
        merkle_root_hex=merkle_root_hex,
        parent_node_hash_hex=parent_node_hash,
        state_effect=req.state_effect.value,
        issued_at_iso=issued_at_iso,
    )

    canonical_payload_bytes = to_canonical_json_bytes(payload)
    sig_bytes = sign_message(canonical_payload_bytes, bench_priv_hex)
    signature_b64 = signature_to_base64(sig_bytes)

    # 7. Generate and stamp official PDF (PDF-01 to PDF-03)
    pdf_bytes = generate_stamped_order_pdf(
        case_cnr=cnr,
        case_title=case_row["case_title"],
        court_name=case_row["court_name"],
        bench_id=bench_id,
        order_id=order_id,
        state_effect=req.state_effect.value,
        issued_at_iso=issued_at_iso,
        merkle_root_hex=merkle_root_hex,
        parent_node_hash_hex=parent_node_hash,
        signature_b64=signature_b64,
        clauses=processed_clauses,
    )

    ORDERS_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = ORDERS_DIR / f"{order_id}.pdf"
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)

    # 8. Persist append-only records to database
    # Insert Order
    db.execute(
        text("""
            INSERT INTO orders (
                order_id, case_cnr, bench_id, state_effect, merkle_root,
                parent_node_hash, node_hash, signature, signed_payload_version,
                issued_at, issued_by, created_at
            ) VALUES (
                :order_id, :case_cnr, :bench_id, :state_effect, :merkle_root,
                :parent_node_hash, :node_hash, :signature, 1,
                :issued_at, :issued_by, CURRENT_TIMESTAMP
            )
        """),
        {
            "order_id": order_id,
            "case_cnr": cnr,
            "bench_id": bench_id,
            "state_effect": req.state_effect.value,
            "merkle_root": merkle_root_hex,
            "parent_node_hash": parent_node_hash,
            "node_hash": node_hash,
            "signature": signature_b64,
            "issued_at": issued_at_iso,
            "issued_by": actor.get("id") or actor.get("actor_id"),
        },
    )

    # Insert Order Parent if applicable
    if req.parent_order_id:
        db.execute(
            text("""
                INSERT INTO order_parents (order_id, parent_order_id, created_at)
                VALUES (:order_id, :parent_id, CURRENT_TIMESTAMP)
            """),
            {"order_id": order_id, "parent_id": req.parent_order_id},
        )

    # Insert Clauses
    for pc in processed_clauses:
        db.execute(
            text("""
                INSERT INTO clauses (
                    order_id, clause_index, clause_type, display_text,
                    canonical_text, salt, leaf_hash, created_at
                ) VALUES (
                    :order_id, :idx, :type, :text, :c14n, :salt, :leaf_hash, CURRENT_TIMESTAMP
                )
            """),
            {
                "order_id": order_id,
                "idx": pc["index"],
                "type": pc["type"],
                "text": pc["display_text"],
                "c14n": pc["canonical_text"],
                "salt": pc["salt"],
                "leaf_hash": pc["leaf_hash"],
            },
        )

    # Emit event ORDER_ISSUED (ISS-09)
    db.execute(
        text("""
            INSERT INTO events (id, type, ref_id, payload, created_at)
            VALUES (:id, 'ORDER_ISSUED', :ref_id, :payload, CURRENT_TIMESTAMP)
        """),
        {
            "id": os.urandom(16).hex(),
            "ref_id": order_id,
            "payload": json.dumps({"order_id": order_id, "case_cnr": cnr, "issued_at": issued_at_iso}),
        },
    )

    db.commit()

    return {
        "order_id": order_id,
        "case_cnr": cnr,
        "bench_id": bench_id,
        "state_effect": req.state_effect.value,
        "merkle_root": merkle_root_hex,
        "node_hash": node_hash,
        "signature": signature_b64,
        "clause_count": clause_count,
        "issued_at": issued_at_iso,
        "pdf_url": f"/api/orders/{order_id}/pdf",
    }


@router.get("/api/orders/{order_id}")
def get_order_detail(
    order_id: str,
    actor: dict = Depends(require_role("ISSUER", "LAWYER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """
    Get order details, clauses, Merkle tree hierarchy, and derived DAG status.
    """
    order = db.execute(
        text("""
            SELECT order_id, case_cnr, bench_id, state_effect, merkle_root,
                   parent_node_hash, node_hash, signature, issued_at, issued_by
            FROM orders WHERE order_id = :oid
        """),
        {"oid": order_id}
    ).mappings().first()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Order '{order_id}' not found", "details": {}},
        )

    # Lawyer permission check
    role = actor.get("role")
    actor_id = actor.get("id") or actor.get("actor_id")
    if role == "LAWYER":
        is_assigned = db.execute(
            text("SELECT 1 FROM case_lawyers WHERE case_cnr = :cnr AND actor_id = :aid"),
            {"cnr": order["case_cnr"], "aid": actor_id}
        ).scalar()
        if not is_assigned:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Advocate is not assigned to this case", "details": {}},
            )

    # Clauses
    clause_rows = db.execute(
        text("""
            SELECT clause_index, clause_type, display_text, leaf_hash
            FROM clauses WHERE order_id = :oid
            ORDER BY clause_index ASC
        """),
        {"oid": order_id}
    ).mappings().all()

    # Build Merkle Tree Hierarchy for visual inspector
    leaf_hashes_bytes = [bytes.fromhex(c["leaf_hash"]) for c in clause_rows]
    clause_types = [c["clause_type"] for c in clause_rows]
    merkle_tree = build_merkle_tree_hierarchy(leaf_hashes_bytes, clause_types=clause_types)

    # Derived Status from DAG
    all_case_orders = db.execute(
        text("SELECT order_id, case_cnr, state_effect, issued_at FROM orders WHERE case_cnr = :cnr"),
        {"cnr": order["case_cnr"]}
    ).mappings().all()

    parents_rows = db.execute(
        text("""
            SELECT op.order_id, op.parent_order_id
            FROM order_parents op
            JOIN orders o ON o.order_id = op.order_id
            WHERE o.case_cnr = :cnr
        """),
        {"cnr": order["case_cnr"]}
    ).mappings().all()

    parents_map: Dict[str, List[str]] = {}
    for pr in parents_rows:
        parents_map.setdefault(pr["order_id"], []).append(pr["parent_order_id"])

    order_nodes = [
        OrderNode(
            order_id=r["order_id"],
            case_cnr=r["case_cnr"],
            state_effect=r["state_effect"],
            issued_at=r["issued_at"],
            parent_order_ids=parents_map.get(r["order_id"], []),
        )
        for r in all_case_orders
    ]
    status_map = compute_dag_statuses(order_nodes)
    derived = status_map.get(order_id)

    return {
        "order": dict(order),
        "status": derived.to_dict() if derived else None,
        "clauses": [dict(c) for c in clause_rows],
        "merkle_tree": merkle_tree.to_dict(),
        "pdf_url": f"/api/orders/{order_id}/pdf",
    }


@router.get("/api/orders/{order_id}/pdf")
def get_order_pdf(
    order_id: str,
    db: Session = Depends(get_db),
):
    """
    Download official stamped PDF.
    """
    pdf_path = ORDERS_DIR / f"{order_id}.pdf"
    if pdf_path.exists():
        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()
        return Response(content=pdf_bytes, media_type="application/pdf")

    # If file on disk not found, regenerate from DB records
    order = db.execute(
        text("""
            SELECT o.order_id, o.case_cnr, o.bench_id, o.state_effect, o.merkle_root,
                   o.parent_node_hash, o.signature, o.issued_at,
                   c.case_title, c.court_name
            FROM orders o
            JOIN cases c ON c.case_cnr = o.case_cnr
            WHERE o.order_id = :oid
        """),
        {"oid": order_id}
    ).mappings().first()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Order '{order_id}' not found", "details": {}},
        )

    clause_rows = db.execute(
        text("""
            SELECT clause_index, clause_type, display_text, salt, leaf_hash
            FROM clauses WHERE order_id = :oid
            ORDER BY clause_index ASC
        """),
        {"oid": order_id}
    ).mappings().all()

    clauses = [
        {
            "index": c["clause_index"],
            "type": c["clause_type"],
            "display_text": c["display_text"],
            "salt": c["salt"],
            "leaf_hash": c["leaf_hash"],
        }
        for c in clause_rows
    ]

    pdf_bytes = generate_stamped_order_pdf(
        case_cnr=order["case_cnr"],
        case_title=order["case_title"],
        court_name=order["court_name"],
        bench_id=order["bench_id"],
        order_id=order["order_id"],
        state_effect=order["state_effect"],
        issued_at_iso=order["issued_at"],
        merkle_root_hex=order["merkle_root"],
        parent_node_hash_hex=order["parent_node_hash"],
        signature_b64=order["signature"],
        clauses=clauses,
    )

    ORDERS_DIR.mkdir(parents=True, exist_ok=True)
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)

    return Response(content=pdf_bytes, media_type="application/pdf")


# ISS-06: Order is append-only after signing. API rejects any update with 409
@router.put("/api/orders/{order_id}")
@router.patch("/api/orders/{order_id}")
def update_order_rejected(order_id: str):
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={
            "code": "ORDER_APPEND_ONLY",
            "message": "Signed judicial orders are append-only and cannot be updated. Corrections must be issued as a new order.",
            "details": {},
        },
    )
