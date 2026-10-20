"""
Unit tests validating database schema, append-only rules, and derived views
strictly per Section 8.4, Non-Negotiable Rule 4, and GAP-02.
"""

import pytest
from sqlalchemy import text


def test_append_only_triggers_forbid_updates_and_deletes(db_session):
    """Rule 4 & Section 8.4: Orders and clauses cannot be updated or deleted."""
    session = db_session

    # Create a test case
    session.execute(text("""
        INSERT INTO cases (case_cnr, case_title, court_name, bench_id, parties, created_at)
        VALUES ('DLHC01-000001-2026', 'State vs Accused', 'High Court of Delhi', 'DLHC-DB-04', '{}', CURRENT_TIMESTAMP)
    """))

    # Create a test order
    session.execute(text("""
        INSERT INTO orders (
            order_id, case_cnr, bench_id, state_effect, merkle_root,
            parent_node_hash, node_hash, signature, signed_payload_version,
            issued_at, issued_by, created_at
        ) VALUES (
            'ORD-2026-TEST-01', 'DLHC01-000001-2026', 'DLHC-DB-04', 'INTERIM_STAY_GRANTED',
            '0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef',
            '0000000000000000000000000000000000000000000000000000000000000000',
            'fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210',
            'fake_sig_base64', 1, '2026-10-12T10:00:00Z', 'REGISTRAR', CURRENT_TIMESTAMP
        )
    """))
    session.commit()

    # Attempting UPDATE must fail
    with pytest.raises(Exception) as exc_upd:
        session.execute(text("""
            UPDATE orders SET state_effect = 'STAY_VACATED' WHERE order_id = 'ORD-2026-TEST-01'
        """))
        session.commit()
    session.rollback()
    assert "append-only" in str(exc_upd.value).lower() or "forbidden" in str(exc_upd.value).lower()

    # Attempting DELETE must fail
    with pytest.raises(Exception) as exc_del:
        session.execute(text("""
            DELETE FROM orders WHERE order_id = 'ORD-2026-TEST-01'
        """))
        session.commit()
    session.rollback()
    assert "append-only" in str(exc_del.value).lower() or "forbidden" in str(exc_del.value).lower()


def test_order_status_and_case_state_views(db_session):
    """GAP-02 & Section 8.4: Views derive status from subsequent orders without mutating old rows."""
    session = db_session

    # Case setup
    session.execute(text("""
        INSERT INTO cases (case_cnr, case_title, court_name, bench_id, parties, created_at)
        VALUES ('DLHC01-VIEW-2026', 'Test Case for Views', 'High Court of Delhi', 'DLHC-DB-04', '{}', CURRENT_TIMESTAMP)
    """))

    # Order 1: Stay granted
    session.execute(text("""
        INSERT INTO orders (
            order_id, case_cnr, bench_id, state_effect, merkle_root,
            parent_node_hash, node_hash, signature, signed_payload_version,
            issued_at, issued_by, created_at
        ) VALUES (
            'ORD-V-01', 'DLHC01-VIEW-2026', 'DLHC-DB-04', 'INTERIM_STAY_GRANTED',
            'root1', '0000000000000000000000000000000000000000000000000000000000000000', 'node1', 'sig1', 1, '2026-10-01T10:00:00Z', 'ISSUER', CURRENT_TIMESTAMP
        )
    """))
    session.commit()

    # Check view initially: IN_FORCE
    res = session.execute(text("SELECT status FROM order_status WHERE order_id = 'ORD-V-01'")).scalar()
    assert res == "IN_FORCE"

    # Order 2: Vacates Order 1
    session.execute(text("""
        INSERT INTO orders (
            order_id, case_cnr, bench_id, state_effect, merkle_root,
            parent_node_hash, node_hash, signature, signed_payload_version,
            issued_at, issued_by, created_at
        ) VALUES (
            'ORD-V-02', 'DLHC01-VIEW-2026', 'DLHC-DB-04', 'STAY_VACATED',
            'root2', 'node1', 'node2', 'sig2', 1, '2026-10-05T10:00:00Z', 'ISSUER', CURRENT_TIMESTAMP
        )
    """))
    session.execute(text("""
        INSERT INTO order_parents (order_id, parent_order_id, created_at)
        VALUES ('ORD-V-02', 'ORD-V-01', CURRENT_TIMESTAMP)
    """))
    session.commit()

    # Check order_status view: Order 1 is now VACATED, affected by ORD-V-02
    row = session.execute(text("""
        SELECT status, affected_by_order_id FROM order_status WHERE order_id = 'ORD-V-01'
    """)).mappings().first()
    assert row["status"] == "VACATED"
    assert row["affected_by_order_id"] == "ORD-V-02"

    # Check case_state view: head is ORD-V-02 with current_legal_state STAY_VACATED
    c_state = session.execute(text("""
        SELECT current_legal_state, head_order_id FROM case_state WHERE case_cnr = 'DLHC01-VIEW-2026'
    """)).mappings().first()
    assert c_state["current_legal_state"] == "STAY_VACATED"
    assert c_state["head_order_id"] == "ORD-V-02"
