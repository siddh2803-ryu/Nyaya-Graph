"""
NyayaGraph Case-State DAG Derived Status Engine

Calculates derived order statuses and case-level legal state dynamically per
DAG-04, DAG-05, and DAG-06 without updating database rows.
"""

from typing import Any, Dict, List, Optional, Set
from sqlalchemy import text
from app.dag.rules import DerivedStatus, StateEffect, STAY_CHAIN_EFFECTS


class OrderNode:
    def __init__(
        self,
        order_id: str,
        case_cnr: str,
        state_effect: StateEffect,
        issued_at: str,
        parent_order_ids: Optional[List[str]] = None,
        merkle_root: str = "",
        node_hash: str = "",
    ):
        self.order_id = order_id
        self.case_cnr = case_cnr
        self.state_effect = StateEffect(state_effect)
        self.issued_at = issued_at
        self.parent_order_ids = parent_order_ids or []
        self.merkle_root = merkle_root
        self.node_hash = node_hash


class DerivedOrderStatus:
    def __init__(
        self,
        order_id: str,
        status: DerivedStatus,
        affected_by_order_id: Optional[str] = None,
        status_reason: Optional[str] = None,
    ):
        self.order_id = order_id
        self.status = status
        self.affected_by_order_id = affected_by_order_id
        self.status_reason = status_reason

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self.order_id,
            "status": self.status.value,
            "affected_by_order_id": self.affected_by_order_id,
            "status_reason": self.status_reason,
        }


def compute_dag_statuses(orders: List[OrderNode]) -> Dict[str, DerivedOrderStatus]:
    """
    Compute derived status for all orders in a case DAG according to DAG-04 and DAG-05.
    Sorts by issued_at, then order_id (Section 11.4 edge case).
    """
    # Sort orders chronologically
    sorted_orders = sorted(orders, key=lambda o: (o.issued_at, o.order_id))
    order_map = {o.order_id: o for o in sorted_orders}

    # Initialize all orders as IN_FORCE
    status_map: Dict[str, DerivedOrderStatus] = {
        o.order_id: DerivedOrderStatus(
            order_id=o.order_id,
            status=DerivedStatus.IN_FORCE,
        )
        for o in sorted_orders
    }

    # Helper to traverse parents backward
    def get_ancestors(order_id: str) -> List[str]:
        ancestors = []
        queue = list(order_map[order_id].parent_order_ids)
        visited = set(queue)
        while queue:
            curr = queue.pop(0)
            ancestors.append(curr)
            if curr in order_map:
                for p in order_map[curr].parent_order_ids:
                    if p not in visited:
                        visited.add(p)
                        queue.append(p)
        return ancestors

    # Process forward in time
    for order in sorted_orders:
        effect = order.state_effect

        # Rule 1: STAY_VACATED makes the parent stay chain VACATED
        if effect == StateEffect.STAY_VACATED:
            for ancestor_id in get_ancestors(order.order_id):
                if ancestor_id in order_map:
                    ancestor = order_map[ancestor_id]
                    if ancestor.state_effect in STAY_CHAIN_EFFECTS:
                        status_map[ancestor_id] = DerivedOrderStatus(
                            order_id=ancestor_id,
                            status=DerivedStatus.VACATED,
                            affected_by_order_id=order.order_id,
                            status_reason=f"Vacated by Order {order.order_id}",
                        )

        # Rule 2: STAY_MODIFIED makes the parent stay MODIFIED
        elif effect == StateEffect.STAY_MODIFIED:
            for parent_id in order.parent_order_ids:
                if parent_id in order_map:
                    parent = order_map[parent_id]
                    if parent.state_effect in STAY_CHAIN_EFFECTS:
                        status_map[parent_id] = DerivedOrderStatus(
                            order_id=parent_id,
                            status=DerivedStatus.MODIFIED,
                            affected_by_order_id=order.order_id,
                            status_reason=f"Modified by Order {order.order_id}",
                        )

        # Rule 3: BAIL_CANCELLED makes parent bail VACATED
        elif effect == StateEffect.BAIL_CANCELLED:
            for ancestor_id in get_ancestors(order.order_id):
                if ancestor_id in order_map:
                    ancestor = order_map[ancestor_id]
                    if ancestor.state_effect == StateEffect.BAIL_GRANTED:
                        status_map[ancestor_id] = DerivedOrderStatus(
                            order_id=ancestor_id,
                            status=DerivedStatus.VACATED,
                            affected_by_order_id=order.order_id,
                            status_reason=f"Bail cancelled by Order {order.order_id}",
                        )

        # Rule 4: DISPOSED makes every interim order in the case DISPOSED
        elif effect == StateEffect.DISPOSED:
            for prior_order in sorted_orders:
                if prior_order.order_id == order.order_id:
                    continue
                # All previous orders become DISPOSED unless already vacated
                if status_map[prior_order.order_id].status != DerivedStatus.VACATED:
                    status_map[prior_order.order_id] = DerivedOrderStatus(
                        order_id=prior_order.order_id,
                        status=DerivedStatus.DISPOSED,
                        affected_by_order_id=order.order_id,
                        status_reason=f"Case disposed by Order {order.order_id}",
                    )

        # Rule 5: NO_STATE_CHANGE affects nothing
        elif effect == StateEffect.NO_STATE_CHANGE:
            pass

    return status_map


def compute_case_state(orders: List[OrderNode]) -> Dict[str, Any]:
    """
    DAG-06: Case current_legal_state is the state effect of the latest enforceable head.
    Returns {"current_legal_state": ..., "head_order_id": ...}
    """
    if not orders:
        return {
            "current_legal_state": StateEffect.FILED.value,
            "head_order_id": None,
        }

    statuses = compute_dag_statuses(orders)
    sorted_orders = sorted(orders, key=lambda o: (o.issued_at, o.order_id))

    # Find candidate heads: orders that are IN_FORCE
    in_force_orders = [o for o in sorted_orders if statuses[o.order_id].status == DerivedStatus.IN_FORCE]

    if not in_force_orders:
        # If all disposed or vacated, latest order governs
        latest = sorted_orders[-1]
        return {
            "current_legal_state": latest.state_effect.value,
            "head_order_id": latest.order_id,
        }

    # Latest enforceable head
    head = in_force_orders[-1]
    return {
        "current_legal_state": head.state_effect.value,
        "head_order_id": head.order_id,
    }


def get_case_order_nodes(db, case_cnr: str) -> List[OrderNode]:
    """Load all orders for a case as OrderNodes with parents."""
    order_rows = db.execute(
        text("""
            SELECT order_id, case_cnr, bench_id, state_effect, merkle_root,
                   parent_node_hash, node_hash, issued_at, issued_by
            FROM orders WHERE case_cnr = :cnr
            ORDER BY issued_at ASC, order_id ASC
        """),
        {"cnr": case_cnr}
    ).mappings().all()

    parent_rows = db.execute(
        text("""
            SELECT op.order_id, op.parent_order_id 
            FROM order_parents op
            JOIN orders o ON o.order_id = op.order_id
            WHERE o.case_cnr = :cnr
        """),
        {"cnr": case_cnr}
    ).mappings().all()

    parents_map: Dict[str, List[str]] = {}
    for pr in parent_rows:
        parents_map.setdefault(pr["order_id"], []).append(pr["parent_order_id"])

    return [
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
