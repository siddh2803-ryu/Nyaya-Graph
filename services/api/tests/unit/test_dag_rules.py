"""
Unit tests for Case-State DAG rules and status derivation (DAG-03, DAG-04, DAG-05, DAG-07).
"""

import pytest

from app.dag.rules import (
    DAGValidationError,
    DerivedStatus,
    StateEffect,
    validate_state_transition,
)
from app.dag.status import (
    DerivedOrderStatus,
    OrderNode,
    compute_case_state,
    compute_dag_statuses,
)
from app.dag.integrity import compute_node_hash, verify_case_chain_integrity


def test_dag_03_state_effects_enum():
    """DAG-03: Verify exact enum members required by PRD."""
    expected_effects = {
        "FILED",
        "INTERIM_STAY_GRANTED",
        "EX_PARTE_STAY_GRANTED",
        "STAY_MODIFIED",
        "STAY_VACATED",
        "BAIL_GRANTED",
        "BAIL_CANCELLED",
        "DISPOSED",
        "NO_STATE_CHANGE",
    }
    actual_effects = {e.value for e in StateEffect}
    assert actual_effects == expected_effects


def test_dag_04_stay_vacated_rule():
    """DAG-04 Rule 1: STAY_VACATED makes parent stay chain VACATED."""
    orders = [
        OrderNode(
            order_id="ORD-01",
            case_cnr="CNR01",
            state_effect=StateEffect.INTERIM_STAY_GRANTED,
            issued_at="2026-10-01T10:00:00Z",
            parent_order_ids=[],
        ),
        OrderNode(
            order_id="ORD-02",
            case_cnr="CNR01",
            state_effect=StateEffect.STAY_MODIFIED,
            issued_at="2026-10-05T10:00:00Z",
            parent_order_ids=["ORD-01"],
        ),
        OrderNode(
            order_id="ORD-03",
            case_cnr="CNR01",
            state_effect=StateEffect.STAY_VACATED,
            issued_at="2026-10-10T10:00:00Z",
            parent_order_ids=["ORD-02"],
        ),
    ]

    statuses = compute_dag_statuses(orders)
    # The original stay ORD-01 and modification ORD-02 should both be VACATED
    assert statuses["ORD-01"].status == DerivedStatus.VACATED
    assert statuses["ORD-01"].affected_by_order_id == "ORD-03"
    assert statuses["ORD-02"].status == DerivedStatus.VACATED
    assert statuses["ORD-02"].affected_by_order_id == "ORD-03"
    # ORD-03 itself is IN_FORCE as the active ruling
    assert statuses["ORD-03"].status == DerivedStatus.IN_FORCE


def test_dag_04_stay_modified_rule():
    """DAG-04 Rule 2: STAY_MODIFIED makes the parent stay MODIFIED."""
    orders = [
        OrderNode(
            order_id="ORD-01",
            case_cnr="CNR01",
            state_effect=StateEffect.INTERIM_STAY_GRANTED,
            issued_at="2026-10-01T10:00:00Z",
            parent_order_ids=[],
        ),
        OrderNode(
            order_id="ORD-02",
            case_cnr="CNR01",
            state_effect=StateEffect.STAY_MODIFIED,
            issued_at="2026-10-05T10:00:00Z",
            parent_order_ids=["ORD-01"],
        ),
    ]

    statuses = compute_dag_statuses(orders)
    assert statuses["ORD-01"].status == DerivedStatus.MODIFIED
    assert statuses["ORD-01"].affected_by_order_id == "ORD-02"
    assert statuses["ORD-02"].status == DerivedStatus.IN_FORCE


def test_dag_04_bail_cancelled_rule():
    """DAG-04 Rule 3: BAIL_CANCELLED makes parent bail VACATED."""
    orders = [
        OrderNode(
            order_id="ORD-01",
            case_cnr="CNR02",
            state_effect=StateEffect.BAIL_GRANTED,
            issued_at="2026-10-01T10:00:00Z",
            parent_order_ids=[],
        ),
        OrderNode(
            order_id="ORD-02",
            case_cnr="CNR02",
            state_effect=StateEffect.BAIL_CANCELLED,
            issued_at="2026-10-05T10:00:00Z",
            parent_order_ids=["ORD-01"],
        ),
    ]

    statuses = compute_dag_statuses(orders)
    assert statuses["ORD-01"].status == DerivedStatus.VACATED
    assert statuses["ORD-01"].affected_by_order_id == "ORD-02"
    assert statuses["ORD-02"].status == DerivedStatus.IN_FORCE


def test_dag_04_disposed_rule():
    """DAG-04 Rule 4: DISPOSED makes every interim order in the case DISPOSED."""
    orders = [
        OrderNode(
            order_id="ORD-01",
            case_cnr="CNR03",
            state_effect=StateEffect.INTERIM_STAY_GRANTED,
            issued_at="2026-10-01T10:00:00Z",
            parent_order_ids=[],
        ),
        OrderNode(
            order_id="ORD-02",
            case_cnr="CNR03",
            state_effect=StateEffect.NO_STATE_CHANGE,
            issued_at="2026-10-03T10:00:00Z",
            parent_order_ids=["ORD-01"],
        ),
        OrderNode(
            order_id="ORD-03",
            case_cnr="CNR03",
            state_effect=StateEffect.DISPOSED,
            issued_at="2026-10-08T10:00:00Z",
            parent_order_ids=["ORD-02"],
        ),
    ]

    statuses = compute_dag_statuses(orders)
    assert statuses["ORD-01"].status == DerivedStatus.DISPOSED
    assert statuses["ORD-01"].affected_by_order_id == "ORD-03"
    assert statuses["ORD-02"].status == DerivedStatus.DISPOSED
    assert statuses["ORD-02"].affected_by_order_id == "ORD-03"
    assert statuses["ORD-03"].status == DerivedStatus.IN_FORCE


def test_dag_04_no_state_change():
    """DAG-04 Rule 5: NO_STATE_CHANGE affects nothing."""
    orders = [
        OrderNode(
            order_id="ORD-01",
            case_cnr="CNR04",
            state_effect=StateEffect.INTERIM_STAY_GRANTED,
            issued_at="2026-10-01T10:00:00Z",
            parent_order_ids=[],
        ),
        OrderNode(
            order_id="ORD-02",
            case_cnr="CNR04",
            state_effect=StateEffect.NO_STATE_CHANGE,
            issued_at="2026-10-05T10:00:00Z",
            parent_order_ids=["ORD-01"],
        ),
    ]

    statuses = compute_dag_statuses(orders)
    assert statuses["ORD-01"].status == DerivedStatus.IN_FORCE
    assert statuses["ORD-02"].status == DerivedStatus.IN_FORCE


def test_dag_06_case_current_legal_state():
    """DAG-06: Case current_legal_state is the state effect of the latest enforceable head."""
    orders = [
        OrderNode(
            order_id="ORD-01",
            case_cnr="CNR05",
            state_effect=StateEffect.INTERIM_STAY_GRANTED,
            issued_at="2026-10-01T10:00:00Z",
            parent_order_ids=[],
        ),
        OrderNode(
            order_id="ORD-02",
            case_cnr="CNR05",
            state_effect=StateEffect.STAY_VACATED,
            issued_at="2026-10-05T10:00:00Z",
            parent_order_ids=["ORD-01"],
        ),
    ]
    case_state = compute_case_state(orders)
    assert case_state["current_legal_state"] == StateEffect.STAY_VACATED.value
    assert case_state["head_order_id"] == "ORD-02"


def test_dag_transition_validation():
    """Section 9.5: Transition validation rules."""
    # Cannot modify stay without an existing stay
    with pytest.raises(DAGValidationError) as exc:
        validate_state_transition(
            StateEffect.STAY_MODIFIED,
            parent_orders=[{"order_id": "ORD-01", "state_effect": "FILED"}],
            case_ancestor_effects={StateEffect.FILED},
        )
    assert exc.value.code == "INVALID_TRANSITION"

    # Cannot cancel bail without prior bail granted
    with pytest.raises(DAGValidationError) as exc:
        validate_state_transition(
            StateEffect.BAIL_CANCELLED,
            parent_orders=[{"order_id": "ORD-01", "state_effect": "FILED"}],
            case_ancestor_effects={StateEffect.FILED},
        )
    assert exc.value.code == "INVALID_TRANSITION"

    # Nothing after DISPOSED except NO_STATE_CHANGE
    with pytest.raises(DAGValidationError) as exc:
        validate_state_transition(
            StateEffect.INTERIM_STAY_GRANTED,
            parent_orders=[{"order_id": "ORD-01", "state_effect": "DISPOSED"}],
            case_ancestor_effects={StateEffect.DISPOSED},
        )
    assert exc.value.code == "INVALID_TRANSITION"


def test_dag_07_chain_integrity():
    """DAG-07: Recompute node hashes and detect any tampering."""
    root1 = "a" * 64
    root2 = "b" * 64

    node1 = compute_node_hash(root1, None, "INTERIM_STAY_GRANTED", "2026-10-01T10:00:00Z")
    node2 = compute_node_hash(root2, node1, "STAY_VACATED", "2026-10-05T10:00:00Z")

    orders = [
        {
            "order_id": "ORD-01",
            "merkle_root": root1,
            "parent_node_hash": None,
            "state_effect": "INTERIM_STAY_GRANTED",
            "issued_at": "2026-10-01T10:00:00Z",
            "node_hash": node1,
        },
        {
            "order_id": "ORD-02",
            "merkle_root": root2,
            "parent_node_hash": node1,
            "state_effect": "STAY_VACATED",
            "issued_at": "2026-10-05T10:00:00Z",
            "node_hash": node2,
        },
    ]

    valid, results = verify_case_chain_integrity(orders)
    assert valid is True
    assert len(results) == 2
    assert all(r["is_valid"] for r in results)

    # Simulate tampering with order 1's state effect
    tampered_orders = [dict(orders[0]), dict(orders[1])]
    tampered_orders[0]["state_effect"] = "BAIL_GRANTED"

    valid_tampered, results_tampered = verify_case_chain_integrity(tampered_orders)
    assert valid_tampered is False
    assert results_tampered[0]["is_valid"] is False
    assert results_tampered[1]["is_valid"] is True
