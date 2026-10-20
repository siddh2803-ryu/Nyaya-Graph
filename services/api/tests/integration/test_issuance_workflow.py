"""
Integration test for Journey J1 and J2: Order Issuance, Signing, and Temporal Supersession.
Covers CAS-01 to CAS-04, ISS-01 to ISS-09, DAG-05, DAG-06, DAG-07, and Gate 1 exit criteria.
"""

import time
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.pdf.extract import extract_manifest_from_pdf, extract_qr_from_pdf


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_gate_1_issuance_and_supersession_workflow(client):
    """
    Gate 1 Exit Criteria: Issue an order in the API, download PDF, DAG shows it,
    then issue vacating order and verify DAG reflects supersession.
    """
    # Step 1: Switch session to Court Issuer for DLHC-DB-04
    login_resp = client.post("/api/session", json={"actor_id": "actor-issuer-dlhc-04"})
    assert login_resp.status_code == 200
    issuer_cookie = login_resp.cookies["nyayagraph_session"]

    # Step 2: Create a case with CNR validation
    # Malformed CNR rejected (CAS-02)
    bad_cnr_resp = client.post(
        "/api/cases",
        headers={"Cookie": f"nyayagraph_session={issuer_cookie}"},
        json={
            "case_cnr": "INVALID-CNR-FORMAT",
            "case_title": "Test Title",
            "court_name": "High Court of Delhi",
            "bench_id": "DLHC-DB-04",
        },
    )
    assert bad_cnr_resp.status_code == 400
    assert bad_cnr_resp.json()["code"] == "INVALID_CNR"

    # Valid CNR creation (CAS-01, CAS-03)
    case_cnr = f"DLHC01-{int(time.time() * 1000) % 900000 + 100000}-2026"
    case_resp = client.post(
        "/api/cases",
        headers={"Cookie": f"nyayagraph_session={issuer_cookie}"},
        json={
            "case_cnr": case_cnr,
            "case_title": "Ramesh Kumar vs. MCD & Ors.",
            "court_name": "High Court of Delhi",
            "bench_id": "DLHC-DB-04",
            "parties": {"petitioner": "Ramesh Kumar", "respondent": "MCD"},
            "assigned_lawyer_ids": ["actor-lawyer-9921"],
        },
    )
    assert case_resp.status_code == 200
    case_data = case_resp.json()
    assert case_data["case_cnr"] == case_cnr
    assert case_data["current_legal_state"] == "FILED"

    # Step 3: Issue Genesis Order #101 (ISS-01 to ISS-09)
    order_1_clauses = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI\nW.P.(C) 8821/2026"},
        {"type": "FACTS", "text": "The petitioner has challenged the demolition notice dated 01.10.2026 issued by MCD."},
        {"type": "SUBMISSIONS", "text": "Learned counsel submits petitioner has maintained possession for 25 years."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Ad-interim stay on demolition granted subject to deposit of Rs. 5,00,000 within 7 days."},
        {"type": "OTHER", "text": "List before the roster bench on 15.11.2026 for compliance report."},
    ]

    issue_resp_1 = client.post(
        f"/api/cases/{case_cnr}/orders",
        headers={"Cookie": f"nyayagraph_session={issuer_cookie}"},
        json={
            "state_effect": "INTERIM_STAY_GRANTED",
            "parent_order_id": None,
            "clauses": order_1_clauses,
        },
    )
    assert issue_resp_1.status_code == 200
    order_1 = issue_resp_1.json()
    order_1_id = order_1["order_id"]
    assert order_1_id.startswith("ORD-")
    assert order_1["state_effect"] == "INTERIM_STAY_GRANTED"
    assert order_1["clause_count"] == 5

    # Step 4: Download official stamped PDF (PDF-01 to PDF-03)
    pdf_resp = client.get(f"/api/orders/{order_1_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    pdf_bytes = pdf_resp.content

    # Verify embedded QR payload decodes accurately
    qr_data = extract_qr_from_pdf(pdf_bytes)
    assert qr_data is not None
    assert qr_data["order_id"] == order_1_id
    assert qr_data["merkle_root"] == order_1["merkle_root"]

    # Verify embedded XMP manifest
    xmp_data = extract_manifest_from_pdf(pdf_bytes)
    assert xmp_data is not None
    assert xmp_data["payload"]["order_id"] == order_1_id
    assert len(xmp_data["clauses"]) == 5

    # Step 5: Verify Order Detail and Merkle Tree via API
    detail_resp = client.get(
        f"/api/orders/{order_1_id}",
        headers={"Cookie": f"nyayagraph_session={issuer_cookie}"},
    )
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["status"]["status"] == "IN_FORCE"
    assert "merkle_tree" in detail

    # Step 6: Verify append-only rule: modifying signed order is rejected with 409 (ISS-06)
    put_resp = client.put(f"/api/orders/{order_1_id}")
    assert put_resp.status_code == 409
    assert put_resp.json()["code"] == "ORDER_APPEND_ONLY"

    # Step 7: Issue Order #102 vacating the stay (J2)
    order_2_clauses = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI\nW.P.(C) 8821/2026"},
        {"type": "FACTS", "text": "Application for vacation of stay filed by MCD on grounds of material suppression."},
        {"type": "FINDINGS", "text": "Court finds that petitioner failed to deposit Rs. 5,00,000 within the stipulated 7 days."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Ad-interim stay granted on 12.10.2026 is hereby VACATED with immediate effect."},
    ]

    issue_resp_2 = client.post(
        f"/api/cases/{case_cnr}/orders",
        headers={"Cookie": f"nyayagraph_session={issuer_cookie}"},
        json={
            "state_effect": "STAY_VACATED",
            "parent_order_id": order_1_id,
            "clauses": order_2_clauses,
        },
    )
    assert issue_resp_2.status_code == 200
    order_2 = issue_resp_2.json()
    order_2_id = order_2["order_id"]

    # Step 8: Verify DAG state and supersession
    dag_resp = client.get(
        f"/api/cases/{case_cnr}/dag",
        headers={"Cookie": f"nyayagraph_session={issuer_cookie}"},
    )
    assert dag_resp.status_code == 200
    dag_data = dag_resp.json()

    # Derived statuses: Order 1 is VACATED by Order 2; Order 2 is IN_FORCE
    derived_statuses = dag_data["derived_statuses"]
    assert derived_statuses[order_1_id]["status"] == "VACATED"
    assert derived_statuses[order_1_id]["affected_by_order_id"] == order_2_id
    assert derived_statuses[order_2_id]["status"] == "IN_FORCE"
    assert dag_data["current_legal_state"] == "STAY_VACATED"

    # Step 9: Verify Chain Integrity (DAG-07)
    integrity_resp = client.get(
        f"/api/cases/{case_cnr}/integrity",
        headers={"Cookie": f"nyayagraph_session={issuer_cookie}"},
    )
    assert integrity_resp.status_code == 200
    integrity = integrity_resp.json()
    assert integrity["is_chain_intact"] is True
    assert integrity["total_nodes"] == 2
