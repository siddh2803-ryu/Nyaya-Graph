"""
NyayaGraph Public Verification Router

Implements:
- POST /api/verify (VER-01 to VER-09, in-memory processing, no file storage)
- GET /api/public/orders/{id}/status (Minimal order status)
- GET /api/public/bench-keys (Public bench key registry for client verification)
"""

import base64
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.dag.status import get_case_order_nodes, compute_dag_statuses
from app.db.session import get_db
from app.verify.verifier import VerificationError, verify_pdf_document

router = APIRouter(tags=["Verify"])


class VerifyJsonRequest(BaseModel):
    pdf_base64: Optional[str] = None
    order_id: Optional[str] = None


@router.post("/api/verify")
async def verify_order(
    request: Request,
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    """
    Public verification endpoint (VER-01).
    Processes PDF in memory without storing to disk (VER-09).
    """
    pdf_bytes: Optional[bytes] = None

    if file is not None:
        # File upload via multipart/form-data
        pdf_bytes = await file.read()
    else:
        # Fall back to checking JSON body
        try:
            body = await request.json()
            if "pdf_base64" in body and body["pdf_base64"]:
                pdf_bytes = base64.b64decode(body["pdf_base64"])
            elif "order_id" in body and body["order_id"]:
                # Lookup generated PDF for order ID
                from pathlib import Path
                repo_root = Path(__file__).resolve().parents[4]
                order_path = repo_root / "data" / "orders" / f"{body['order_id']}.pdf"
                if order_path.exists():
                    pdf_bytes = order_path.read_bytes()
        except Exception:
            pass

    if not pdf_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "UNSUPPORTED_FILE", "message": "No PDF file or valid base64 payload provided"},
        )

    try:
        result = verify_pdf_document(pdf_bytes, db=db)
        return result
    except VerificationError as ve:
        raise HTTPException(
            status_code=ve.status_code,
            detail={"code": ve.code, "message": ve.message},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": f"Verification pipeline error: {str(e)}"},
        )


@router.get("/api/public/orders/{id}/status")
def get_public_order_status(id: str, db: Session = Depends(get_db)):
    """
    Minimal status for an order ID (PRD Page 34, used by stretch offline client).
    """
    ord_row = db.execute(
        text("SELECT order_id, case_cnr FROM orders WHERE order_id = :oid"),
        {"oid": id},
    ).mappings().first()

    if not ord_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ORDER_NOT_FOUND", "message": f"Order {id} not found"},
        )

    case_cnr = ord_row["case_cnr"]
    case_nodes = get_case_order_nodes(db, case_cnr)
    dag_statuses = compute_dag_statuses(case_nodes)
    ord_s = dag_statuses.get(id)

    return {
        "order_id": id,
        "case_cnr": case_cnr,
        "status": ord_s.status.value if ord_s else "IN_FORCE",
        "affected_by_order_id": ord_s.affected_by_order_id if ord_s else None,
        "status_reason": ord_s.status_reason if ord_s else "Order is in full legal force and effect",
    }
