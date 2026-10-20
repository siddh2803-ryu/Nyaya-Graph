"""
NyayaGraph Integration Tests for Verification Fixtures (Section 11.3)

Tests all fixtures F1 to F12 strictly against Section 3.13 Verdict Rules:
First matching row wins.
Zero LLM calls in verification path.
"""

from pathlib import Path
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.verify.verifier import verify_pdf_document

REPO_ROOT = Path(__file__).resolve().parents[4]
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"


@pytest.fixture(scope="module")
def ensure_fixtures():
    """Ensure fixtures are generated before tests run."""
    f1_path = FIXTURES_DIR / "F01_in_force_untouched.pdf"
    if not f1_path.exists():
        from scripts.make_fixtures import generate_fixtures
        generate_fixtures()


@pytest.fixture
def client():
    return TestClient(app)


def test_fixture_f1_in_force_untouched(ensure_fixtures):
    """F1: Latest in-force order, untouched -> GREEN, VERIFIED_IN_FORCE"""
    pdf_bytes = (FIXTURES_DIR / "F01_in_force_untouched.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "GREEN"
        assert "VERIFIED_IN_FORCE" in res["reason_codes"]
        assert res["checks"]["signature"] == "pass"
        assert res["checks"]["integrity"] == "pass"
        assert res["checks"]["status"] == "pass"
        assert all(l["state"] == "intact" for l in res["leaves"])
    finally:
        db.close()


def test_fixture_f2_operative_clause_tampered(ensure_fixtures):
    """F2: Rs. 5,00,000 changed to Rs. 50,000 -> RED, TAMPERED with localized diff"""
    pdf_bytes = (FIXTURES_DIR / "F02_operative_clause_tampered.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        assert "TAMPERED" in res["reason_codes"]
        assert res["checks"]["signature"] == "pass"
        assert res["checks"]["integrity"] == "fail"

        # Tamper localized to operative clause (index 3)
        tampered_leaves = [l for l in res["leaves"] if l["state"] == "tampered"]
        assert len(tampered_leaves) == 1
        assert tampered_leaves[0]["index"] == 3
        assert tampered_leaves[0]["type"] == "OPERATIVE_DIRECTIVE"

        # Check word diff
        diff = tampered_leaves[0]["diff"]
        assert diff is not None
        removed = [t["text"] for t in diff["tokens"] if t["type"] == "removed"]
        added = [t["text"] for t in diff["tokens"] if t["type"] == "added"]
        assert any("5,00,000" in t for t in removed)
        assert any("50,000" in t for t in added)
    finally:
        db.close()


def test_fixture_f3_two_clauses_tampered(ensure_fixtures):
    """F3: Two clauses edited -> RED, TAMPERED (both listed)"""
    pdf_bytes = (FIXTURES_DIR / "F03_two_clauses_tampered.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        assert "TAMPERED" in res["reason_codes"]
        tampered_leaves = [l for l in res["leaves"] if l["state"] == "tampered"]
        assert len(tampered_leaves) == 2
        indices = [l["index"] for l in tampered_leaves]
        assert 1 in indices
        assert 3 in indices
    finally:
        db.close()


def test_fixture_f4_redacted_export_in_force(ensure_fixtures):
    """F4: Redacted export of in-force order -> GREEN, VERIFIED_IN_FORCE with grey leaves"""
    pdf_bytes = (FIXTURES_DIR / "F04_redacted_export.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "GREEN"
        assert "VERIFIED_IN_FORCE" in res["reason_codes"]
        assert res["checks"]["signature"] == "pass"
        assert res["checks"]["integrity"] == "pass"

        # Check that redacted leaves are reported with state 'redacted'
        redacted_leaves = [l for l in res["leaves"] if l["state"] == "redacted"]
        assert len(redacted_leaves) == 2
        assert [l["index"] for l in redacted_leaves] == [1, 2]
    finally:
        db.close()


def test_fixture_f5_redacted_tampered(ensure_fixtures):
    """F5: Redacted export with a visible clause edited -> RED, TAMPERED"""
    pdf_bytes = (FIXTURES_DIR / "F05_redacted_tampered.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        assert "TAMPERED" in res["reason_codes"]
        tampered_leaves = [l for l in res["leaves"] if l["state"] == "tampered"]
        assert len(tampered_leaves) >= 1
    finally:
        db.close()


def test_fixture_f6_superseded_vacated(ensure_fixtures):
    """F6: Untouched order after vacating order issued -> RED, SUPERSEDED"""
    pdf_bytes = (FIXTURES_DIR / "F06_superseded_vacated.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        assert "SUPERSEDED" in res["reason_codes"]
        assert res["checks"]["signature"] == "pass"
        assert res["checks"]["integrity"] == "pass"
        assert res["checks"]["status"] == "fail"
    finally:
        db.close()


def test_fixture_f7_modified_order(ensure_fixtures):
    """F7: Untouched order later modified -> AMBER, MODIFIED"""
    pdf_bytes = (FIXTURES_DIR / "F07_modified_order.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "AMBER"
        assert "MODIFIED" in res["reason_codes"]
        assert res["checks"]["signature"] == "pass"
        assert res["checks"]["integrity"] == "pass"
        assert res["status"]["derived_status"] == "MODIFIED"
    finally:
        db.close()


def test_fixture_f8_signature_invalid(ensure_fixtures):
    """F8: Order re-signed with key not in registry -> RED, SIGNATURE_INVALID"""
    pdf_bytes = (FIXTURES_DIR / "F08_signature_invalid.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        assert "SIGNATURE_INVALID" in res["reason_codes"]
        assert res["checks"]["signature"] == "fail"
    finally:
        db.close()


def test_fixture_f9_unrelated_pdf(ensure_fixtures):
    """F9: Unrelated PDF -> RED, NOT_NYAYAGRAPH_DOCUMENT"""
    pdf_bytes = (FIXTURES_DIR / "F09_unrelated_pdf.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        assert "NOT_NYAYAGRAPH_DOCUMENT" in res["reason_codes"]
        assert res["checks"]["signature"] == "fail"
    finally:
        db.close()


def test_fixture_f10_xmp_stripped(ensure_fixtures):
    """F10: F1 with XMP stripped -> GREEN, VERIFIED_IN_FORCE via QR + visible text extraction"""
    pdf_bytes = (FIXTURES_DIR / "F10_xmp_stripped.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "GREEN"
        assert "VERIFIED_IN_FORCE" in res["reason_codes"]
        assert res["checks"]["signature"] == "pass"
        assert res["checks"]["integrity"] == "pass"
    finally:
        db.close()


def test_fixture_f11_key_revoked(ensure_fixtures):
    """F11: Order signed after key was revoked -> RED, KEY_REVOKED"""
    pdf_bytes = (FIXTURES_DIR / "F11_key_revoked.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        assert "KEY_REVOKED" in res["reason_codes"]
        assert res["checks"]["signature"] == "fail"
    finally:
        db.close()


def test_fixture_f12_mismatched_qr(ensure_fixtures):
    """F12: Order A's QR placed on Order B's text -> RED, TAMPERED"""
    pdf_bytes = (FIXTURES_DIR / "F12_mismatched_qr.pdf").read_bytes()
    db = SessionLocal()
    try:
        res = verify_pdf_document(pdf_bytes, db=db)
        assert res["verdict"] == "RED"
        # Since QR root from Order A does not match Order B's clauses or manifest
        assert "TAMPERED" in res["reason_codes"] or "SIGNATURE_INVALID" in res["reason_codes"]
    finally:
        db.close()


def test_api_verify_multipart_endpoint(client, ensure_fixtures):
    """Test POST /api/verify via multipart file upload"""
    f1_path = FIXTURES_DIR / "F01_in_force_untouched.pdf"
    with open(f1_path, "rb") as f:
        resp = client.post(
            "/api/verify",
            files={"file": ("order.pdf", f, "application/pdf")},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["verdict"] == "GREEN"
    assert "VERIFIED_IN_FORCE" in data["reason_codes"]
    assert data["checks"]["signature"] == "pass"


def test_api_public_bench_keys_and_status(client, ensure_fixtures):
    """Test GET /api/public/bench-keys and GET /api/public/orders/{id}/status"""
    keys_resp = client.get("/api/public/bench-keys")
    assert keys_resp.status_code == 200
    assert len(keys_resp.json()) >= 1

    status_resp = client.get("/api/public/orders/ORD-FIX-01/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "IN_FORCE"
