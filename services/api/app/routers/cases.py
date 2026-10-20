"""
NyayaGraph Cases Management & DAG Inspection Router

Implements CAS-01 to CAS-04, DAG-05, DAG-06, and DAG-07 strictly per PRD v3:
- GET /api/cases: filtered by bench (Issuer) or assignment (Lawyer)
- POST /api/cases: create case with validated CNR format
- GET /api/cases/{cnr}: case detail + case_state
- GET /api/cases/{cnr}/dag: React Flow nodes & edges with derived statuses
- GET /api/cases/{cnr}/integrity: audit node hashes across the case DAG
"""

import json
import re
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.routers.session import get_current_actor, require_role
from app.dag.rules import StateEffect, DerivedStatus
from app.dag.status import OrderNode, compute_dag_statuses, compute_case_state
from app.dag.integrity import verify_case_chain_integrity

router = APIRouter(tags=["cases"])

# CAS-02: Pattern [A-Z]{4}\d{2}-\d{6}-\d{4} (e.g. DLHC01-048291-2026)
CNR_REGEX = re.compile(r"^[A-Z]{4}\d{2}-\d{6}-\d{4}$")


class CaseCreateRequest(BaseModel):
    case_cnr: str = Field(..., json_schema_extra={"example": "DLHC01-048291-2026"})
    case_title: str = Field(..., json_schema_extra={"example": "Ramesh Kumar vs. MCD & Ors."})
    court_name: str = Field(..., json_schema_extra={"example": "High Court of Delhi"})
    bench_id: str = Field(..., json_schema_extra={"example": "DLHC-DB-04"})
    parties: Dict[str, Any] = Field(default_factory=dict)
    assigned_lawyer_ids: List[str] = Field(default_factory=list)


class CaseResponse(BaseModel):
    case_cnr: str
    case_title: str
    court_name: str
    bench_id: str
    parties: Dict[str, Any]
    current_legal_state: str
    head_order_id: Optional[str] = None
    assigned_lawyers: List[str] = []
    order_count: int = 0


@router.get("/api/cases", response_model=List[CaseResponse])
def list_cases(
    actor: dict = Depends(require_role("ISSUER", "LAWYER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """
    CAS-04: Case list filters by bench (Issuer) or assignment (Lawyer).
    """
    role = actor.get("role")
    actor_id = actor.get("id") or actor.get("actor_id")
    bench_id = actor.get("bench_id")

    query = "SELECT case_cnr, case_title, court_name, bench_id, parties FROM cases"
    params: Dict[str, Any] = {}

    if role == "ISSUER" and bench_id:
        query += " WHERE bench_id = :bench_id"
        params["bench_id"] = bench_id
    elif role == "LAWYER":
        query += """
            WHERE case_cnr IN (
                SELECT case_cnr FROM case_lawyers WHERE actor_id = :actor_id
            )
        """
        params["actor_id"] = actor_id

    cases_rows = db.execute(text(query), params).mappings().all()
    results = []

    for c in cases_rows:
        cnr = c["case_cnr"]
        # Fetch case orders to derive current legal state
        order_rows = db.execute(
            text("SELECT order_id, case_cnr, state_effect, issued_at, merkle_root, node_hash FROM orders WHERE case_cnr = :cnr"),
            {"cnr": cnr}
        ).mappings().all()

        parent_rows = db.execute(
            text("""
                SELECT op.order_id, op.parent_order_id 
                FROM order_parents op
                JOIN orders o ON o.order_id = op.order_id
                WHERE o.case_cnr = :cnr
            """),
            {"cnr": cnr}
        ).mappings().all()

        parents_map: Dict[str, List[str]] = {}
        for pr in parent_rows:
            parents_map.setdefault(pr["order_id"], []).append(pr["parent_order_id"])

        order_nodes = [
            OrderNode(
                order_id=r["order_id"],
                case_cnr=r["case_cnr"],
                state_effect=r["state_effect"],
                issued_at=r["issued_at"],
                parent_order_ids=parents_map.get(r["order_id"], []),
                merkle_root=r["merkle_root"],
                node_hash=r["node_hash"],
            )
            for r in order_rows
        ]

        state_meta = compute_case_state(order_nodes)

        # Assigned lawyers
        lawyer_rows = db.execute(
            text("SELECT actor_id FROM case_lawyers WHERE case_cnr = :cnr"),
            {"cnr": cnr}
        ).scalars().all()

        parties_data = c["parties"]
        if isinstance(parties_data, str):
            try:
                parties_data = json.loads(parties_data)
            except Exception:
                parties_data = {}

        results.append(
            CaseResponse(
                case_cnr=cnr,
                case_title=c["case_title"],
                court_name=c["court_name"],
                bench_id=c["bench_id"],
                parties=parties_data or {},
                current_legal_state=state_meta["current_legal_state"],
                head_order_id=state_meta["head_order_id"],
                assigned_lawyers=list(lawyer_rows),
                order_count=len(order_nodes),
            )
        )

    return results


@router.post("/api/cases", response_model=CaseResponse)
def create_case(
    req: CaseCreateRequest,
    actor: dict = Depends(require_role("ISSUER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """
    CAS-01, CAS-02, CAS-03: Court Issuer can create a case and assign lawyers.
    """
    # CAS-02: Validate CNR pattern
    if not CNR_REGEX.match(req.case_cnr):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_CNR",
                "message": f"CNR '{req.case_cnr}' does not match required format [A-Z]{{4}}\\d{{2}}-\\d{{6}}-\\d{{4}}",
                "details": {},
            },
        )

    # Check uniqueness
    existing = db.execute(
        text("SELECT case_cnr FROM cases WHERE case_cnr = :cnr"),
        {"cnr": req.case_cnr}
    ).scalar()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "CNR_EXISTS",
                "message": f"Case with CNR '{req.case_cnr}' already exists",
                "details": {},
            },
        )

    # Insert case record
    parties_serialized = json.dumps(req.parties) if isinstance(req.parties, dict) else req.parties
    db.execute(
        text("""
            INSERT INTO cases (case_cnr, case_title, court_name, bench_id, parties, created_at)
            VALUES (:cnr, :title, :court, :bench, :parties, CURRENT_TIMESTAMP)
        """),
        {
            "cnr": req.case_cnr,
            "title": req.case_title,
            "court": req.court_name,
            "bench": req.bench_id,
            "parties": parties_serialized,
        },
    )

    # Assign lawyers
    for lawyer_id in req.assigned_lawyer_ids:
        db.execute(
            text("""
                INSERT INTO case_lawyers (case_cnr, actor_id, created_at)
                VALUES (:cnr, :aid, CURRENT_TIMESTAMP)
            """),
            {"cnr": req.case_cnr, "aid": lawyer_id},
        )

    db.commit()

    return CaseResponse(
        case_cnr=req.case_cnr,
        case_title=req.case_title,
        court_name=req.court_name,
        bench_id=req.bench_id,
        parties=req.parties,
        current_legal_state=StateEffect.FILED.value,
        head_order_id=None,
        assigned_lawyers=req.assigned_lawyer_ids,
        order_count=0,
    )


@router.get("/api/cases/{cnr}", response_model=CaseResponse)
def get_case_detail(
    cnr: str,
    actor: dict = Depends(require_role("ISSUER", "LAWYER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """
    Get case detail + case_state. Enforces lawyer case assignment authorization.
    """
    case_row = db.execute(
        text("SELECT case_cnr, case_title, court_name, bench_id, parties FROM cases WHERE case_cnr = :cnr"),
        {"cnr": cnr}
    ).mappings().first()

    if not case_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Case '{cnr}' not found", "details": {}},
        )

    # Enforce lawyer assignment authorization (Section 11.4 edge case: 403 on unassigned case)
    role = actor.get("role")
    actor_id = actor.get("id") or actor.get("actor_id")
    if role == "LAWYER":
        is_assigned = db.execute(
            text("SELECT 1 FROM case_lawyers WHERE case_cnr = :cnr AND actor_id = :aid"),
            {"cnr": cnr, "aid": actor_id}
        ).scalar()
        if not is_assigned:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Advocate is not assigned to this case", "details": {}},
            )

    order_rows = db.execute(
        text("SELECT order_id, case_cnr, state_effect, issued_at, merkle_root, node_hash FROM orders WHERE case_cnr = :cnr"),
        {"cnr": cnr}
    ).mappings().all()

    parent_rows = db.execute(
        text("""
            SELECT op.order_id, op.parent_order_id 
            FROM order_parents op
            JOIN orders o ON o.order_id = op.order_id
            WHERE o.case_cnr = :cnr
        """),
        {"cnr": cnr}
    ).mappings().all()

    parents_map: Dict[str, List[str]] = {}
    for pr in parent_rows:
        parents_map.setdefault(pr["order_id"], []).append(pr["parent_order_id"])

    order_nodes = [
        OrderNode(
            order_id=r["order_id"],
            case_cnr=r["case_cnr"],
            state_effect=r["state_effect"],
            issued_at=r["issued_at"],
            parent_order_ids=parents_map.get(r["order_id"], []),
            merkle_root=r["merkle_root"],
            node_hash=r["node_hash"],
        )
        for r in order_rows
    ]

    state_meta = compute_case_state(order_nodes)
    lawyers = db.execute(
        text("SELECT actor_id FROM case_lawyers WHERE case_cnr = :cnr"),
        {"cnr": cnr}
    ).scalars().all()

    parties_data = case_row["parties"]
    if isinstance(parties_data, str):
        try:
            parties_data = json.loads(parties_data)
        except Exception:
            parties_data = {}

    return CaseResponse(
        case_cnr=cnr,
        case_title=case_row["case_title"],
        court_name=case_row["court_name"],
        bench_id=case_row["bench_id"],
        parties=parties_data or {},
        current_legal_state=state_meta["current_legal_state"],
        head_order_id=state_meta["head_order_id"],
        assigned_lawyers=list(lawyers),
        order_count=len(order_nodes),
    )


@router.get("/api/cases/{cnr}/dag")
def get_case_dag(
    cnr: str,
    actor: dict = Depends(require_role("ISSUER", "LAWYER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """
    DAG-05: Returns React Flow formatted nodes, edges and derived statuses for the case.
    """
    order_rows = db.execute(
        text("""
            SELECT order_id, case_cnr, bench_id, state_effect, merkle_root,
                   parent_node_hash, node_hash, issued_at, issued_by
            FROM orders WHERE case_cnr = :cnr
            ORDER BY issued_at ASC, order_id ASC
        """),
        {"cnr": cnr}
    ).mappings().all()

    parent_rows = db.execute(
        text("""
            SELECT op.order_id, op.parent_order_id 
            FROM order_parents op
            JOIN orders o ON o.order_id = op.order_id
            WHERE o.case_cnr = :cnr
        """),
        {"cnr": cnr}
    ).mappings().all()

    parents_map: Dict[str, List[str]] = {}
    edges = []
    for pr in parent_rows:
        parents_map.setdefault(pr["order_id"], []).append(pr["parent_order_id"])
        edges.append({
            "id": f"edge-{pr['parent_order_id']}-{pr['order_id']}",
            "source": pr["parent_order_id"],
            "target": pr["order_id"],
            "type": "smoothstep",
            "animated": True,
        })

    order_nodes = [
        OrderNode(
            order_id=r["order_id"],
            case_cnr=r["case_cnr"],
            state_effect=r["state_effect"],
            issued_at=r["issued_at"],
            parent_order_ids=parents_map.get(r["order_id"], []),
            merkle_root=r["merkle_root"],
            node_hash=r["node_hash"],
        )
        for r in order_rows
    ]

    status_map = compute_dag_statuses(order_nodes)
    case_state = compute_case_state(order_nodes)

    nodes = []
    for idx, r in enumerate(order_rows):
        oid = r["order_id"]
        derived = status_map[oid]
        nodes.append({
            "id": oid,
            "data": {
                "order_id": oid,
                "state_effect": r["state_effect"],
                "derived_status": derived.status.value,
                "affected_by_order_id": derived.affected_by_order_id,
                "status_reason": derived.status_reason,
                "issued_at": r["issued_at"],
                "merkle_root": r["merkle_root"],
                "node_hash": r["node_hash"],
            },
            "position": {"x": 100 + (idx * 240), "y": 150},
        })

    return {
        "case_cnr": cnr,
        "current_legal_state": case_state["current_legal_state"],
        "head_order_id": case_state["head_order_id"],
        "nodes": nodes,
        "edges": edges,
        "derived_statuses": {k: v.to_dict() for k, v in status_map.items()},
    }


@router.get("/api/cases/{cnr}/integrity")
def check_case_integrity(
    cnr: str,
    actor: dict = Depends(require_role("ISSUER", "ADMIN")),
    db: Session = Depends(get_db),
):
    """
    DAG-07: Recompute all node hashes in the case to verify tamper resistance.
    """
    order_rows = db.execute(
        text("""
            SELECT order_id, case_cnr, merkle_root, parent_node_hash, node_hash, state_effect, issued_at
            FROM orders WHERE case_cnr = :cnr
            ORDER BY issued_at ASC, order_id ASC
        """),
        {"cnr": cnr}
    ).mappings().all()

    orders_data = [dict(r) for r in order_rows]
    is_valid, per_node = verify_case_chain_integrity(orders_data)

    return {
        "case_cnr": cnr,
        "is_chain_intact": is_valid,
        "total_nodes": len(orders_data),
        "nodes": per_node,
    }
