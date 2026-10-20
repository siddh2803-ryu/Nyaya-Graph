"""
NyayaGraph Temporal Case-State DAG Rules and State Transitions

Implements DAG-03, DAG-04, DAG-05 and transition validation rules strictly
according to Section 3.5 and Section 9.5 of PRD v3.
"""

from enum import Enum
from typing import Dict, List, Optional, Set, Tuple


class StateEffect(str, Enum):
    FILED = "FILED"
    INTERIM_STAY_GRANTED = "INTERIM_STAY_GRANTED"
    EX_PARTE_STAY_GRANTED = "EX_PARTE_STAY_GRANTED"
    STAY_MODIFIED = "STAY_MODIFIED"
    STAY_VACATED = "STAY_VACATED"
    BAIL_GRANTED = "BAIL_GRANTED"
    BAIL_CANCELLED = "BAIL_CANCELLED"
    DISPOSED = "DISPOSED"
    NO_STATE_CHANGE = "NO_STATE_CHANGE"


class DerivedStatus(str, Enum):
    IN_FORCE = "IN_FORCE"
    MODIFIED = "MODIFIED"
    VACATED = "VACATED"
    DISPOSED = "DISPOSED"


STAY_INITIAL_EFFECTS = {
    StateEffect.INTERIM_STAY_GRANTED,
    StateEffect.EX_PARTE_STAY_GRANTED,
}

STAY_CHAIN_EFFECTS = {
    StateEffect.INTERIM_STAY_GRANTED,
    StateEffect.EX_PARTE_STAY_GRANTED,
    StateEffect.STAY_MODIFIED,
}


class DAGValidationError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


def validate_state_transition(
    new_effect: StateEffect,
    parent_orders: List[Dict[str, str]],  # Each item: {"order_id": ..., "state_effect": ...}
    case_ancestor_effects: Set[StateEffect],
) -> None:
    """
    Validate whether new order's state effect is legally permissible
    given parent and case history per Section 9.5.
    """
    # Rule 1: First order has no parent, but non-first order must have a parent
    # (Checked at API level via INVALID_PARENT)

    # Rule 2: Nothing allowed after DISPOSED except NO_STATE_CHANGE
    if StateEffect.DISPOSED in case_ancestor_effects:
        if new_effect != StateEffect.NO_STATE_CHANGE:
            raise DAGValidationError(
                "INVALID_TRANSITION",
                f"Case is already DISPOSED. Only {StateEffect.NO_STATE_CHANGE.value} allowed."
            )

    # Rule 3: STAY_MODIFIED and STAY_VACATED require an existing stay ancestor
    if new_effect in {StateEffect.STAY_MODIFIED, StateEffect.STAY_VACATED}:
        has_stay = bool(case_ancestor_effects.intersection(STAY_CHAIN_EFFECTS))
        if not has_stay:
            raise DAGValidationError(
                "INVALID_TRANSITION",
                f"{new_effect.value} requires an active stay order in case history."
            )

    # Rule 4: BAIL_CANCELLED requires a BAIL_GRANTED ancestor
    if new_effect == StateEffect.BAIL_CANCELLED:
        if StateEffect.BAIL_GRANTED not in case_ancestor_effects:
            raise DAGValidationError(
                "INVALID_TRANSITION",
                "BAIL_CANCELLED requires a BAIL_GRANTED ancestor in case history."
            )
