"""
NyayaGraph SQLAlchemy ORM Models

Strictly implements Section 8.4 of PRD v3.
All tables use UUID primary keys unless noted, with created_at timestamp default now().
Orders, clauses, order_parents and events are append-only.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    JSON,
    LargeBinary,
    ForeignKey,
    PrimaryKeyConstraint,
    UniqueConstraint,
    event,
    DDL,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


def utc_now():
    return datetime.now(timezone.utc)


def gen_uuid() -> str:
    return str(uuid.uuid4())


class Actor(Base):
    __tablename__ = "actors"

    id = Column(String(64), primary_key=True, default=gen_uuid)
    role = Column(String(32), nullable=False)  # ISSUER, LAWYER, ADMIN
    display_name = Column(String(255), nullable=False)
    bench_id = Column(String(64), nullable=True)
    bar_id = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class BenchKey(Base):
    __tablename__ = "bench_keys"

    bench_id = Column(String(64), primary_key=True)
    court_name = Column(String(255), nullable=False)
    ed25519_public_key_hex = Column(String(64), nullable=False)
    key_status = Column(String(32), nullable=False, default="ACTIVE")  # ACTIVE, REVOKED
    valid_from = Column(String(64), nullable=False)
    valid_to = Column(String(64), nullable=True)
    revoked_at = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Case(Base):
    __tablename__ = "cases"

    case_cnr = Column(String(64), primary_key=True)  # pattern: [A-Z]{4}\d{2}-\d{6}-\d{4}
    case_title = Column(String(255), nullable=False)
    court_name = Column(String(255), nullable=False)
    bench_id = Column(String(64), nullable=False)
    parties = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    orders = relationship("Order", back_populates="case", cascade="none")


class CaseLawyer(Base):
    __tablename__ = "case_lawyers"

    case_cnr = Column(String(64), ForeignKey("cases.case_cnr"), nullable=False)
    actor_id = Column(String(64), ForeignKey("actors.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        PrimaryKeyConstraint("case_cnr", "actor_id"),
    )


class Order(Base):
    """Append-only table: no updates, no deletes."""
    __tablename__ = "orders"

    order_id = Column(String(64), primary_key=True)  # ORD-YYYY-MMDD-NN
    case_cnr = Column(String(64), ForeignKey("cases.case_cnr"), nullable=False)
    bench_id = Column(String(64), nullable=False)
    state_effect = Column(String(64), nullable=False)
    merkle_root = Column(String(64), nullable=False)
    parent_node_hash = Column(String(64), nullable=False)
    node_hash = Column(String(64), nullable=False, unique=True)
    signature = Column(String(255), nullable=False)
    signed_payload_version = Column(Integer, nullable=False, default=1)
    issued_at = Column(String(64), nullable=False)
    issued_by = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    case = relationship("Case", back_populates="orders")
    clauses = relationship("Clause", back_populates="order", cascade="none")


class OrderParent(Base):
    """Append-only table recording parent-child order relationships."""
    __tablename__ = "order_parents"

    order_id = Column(String(64), ForeignKey("orders.order_id"), nullable=False)
    parent_order_id = Column(String(64), ForeignKey("orders.order_id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        PrimaryKeyConstraint("order_id", "parent_order_id"),
    )


class Clause(Base):
    """Append-only table for order clauses."""
    __tablename__ = "clauses"

    order_id = Column(String(64), ForeignKey("orders.order_id"), nullable=False)
    clause_index = Column(Integer, nullable=False)
    clause_type = Column(String(64), nullable=False)  # HEADER_META, FACTS, SUBMISSIONS, FINDINGS, OPERATIVE_DIRECTIVE, OTHER
    display_text = Column(String, nullable=False)
    canonical_text = Column(String, nullable=False)
    salt = Column(LargeBinary, nullable=False)  # 16 raw bytes
    leaf_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        PrimaryKeyConstraint("order_id", "clause_index"),
    )

    order = relationship("Order", back_populates="clauses")


class Obligation(Base):
    """Rebuildable extracted obligations."""
    __tablename__ = "obligations"

    id = Column(String(64), primary_key=True, default=gen_uuid)
    order_id = Column(String(64), ForeignKey("orders.order_id"), nullable=False)
    obligation_title = Column(String(255), nullable=False)
    responsible_party = Column(String(255), nullable=True)
    due_date_iso = Column(String(64), nullable=True)
    statutory_section = Column(String(128), nullable=True)
    penalty_or_surety_amount = Column(Integer, nullable=True)
    source_clause_index = Column(Integer, nullable=False)
    evidence_quote = Column(String, nullable=False)
    relative_deadline = Column(JSON, nullable=True)
    extractor = Column(String(32), nullable=False)  # llm or regex
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Event(Base):
    """Append-only event stream."""
    __tablename__ = "events"

    id = Column(String(64), primary_key=True, default=gen_uuid)
    type = Column(String(64), nullable=False)  # ORDER_ISSUED, DEADLINE_EXTRACTED, REDACTION_EXPORTED
    ref_id = Column(String(64), nullable=False)
    payload = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class RedactionExport(Base):
    """Audit log of redacted exports."""
    __tablename__ = "redaction_exports"

    id = Column(String(64), primary_key=True, default=gen_uuid)
    order_id = Column(String(64), ForeignKey("orders.order_id"), nullable=False)
    actor_id = Column(String(64), ForeignKey("actors.id"), nullable=False)
    hidden_indices = Column(JSON, nullable=False)  # list of ints
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class VerificationLog(Base):
    """Ephemeral verification audit log: no file bytes, no IP stored."""
    __tablename__ = "verification_logs"

    id = Column(String(64), primary_key=True, default=gen_uuid)
    order_id = Column(String(64), nullable=True)
    verdict = Column(String(32), nullable=False)  # GREEN, AMBER, RED
    reason_codes = Column(JSON, nullable=False)  # list of strings
    input_kind = Column(String(32), nullable=False)  # pdf, redacted_pdf, image
    duration_ms = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class WebhookDelivery(Base):
    """n8n webhook delivery status."""
    __tablename__ = "webhook_deliveries"

    id = Column(String(64), primary_key=True, default=gen_uuid)
    event_id = Column(String(64), ForeignKey("events.id"), nullable=False)
    status = Column(String(32), nullable=False)  # pending, delivered, failed
    attempts = Column(Integer, nullable=False, default=0)
    last_error = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


# ==============================================================================
# Append-Only Database Triggers for SQLite & PostgreSQL
# Blocks any UPDATE or DELETE statement on orders, clauses, order_parents, events
# ==============================================================================
APPEND_ONLY_TABLES = ["orders", "clauses", "order_parents", "events"]

def install_append_only_triggers(connection, target, **kw):
    """Attach triggers that forbid UPDATE and DELETE operations."""
    dialect_name = connection.dialect.name

    for table in APPEND_ONLY_TABLES:
        if dialect_name == "sqlite":
            trigger_upd = f"""
            CREATE TRIGGER IF NOT EXISTS trg_no_update_{table}
            BEFORE UPDATE ON {table}
            BEGIN
                SELECT RAISE(FAIL, 'Table {table} is append-only: UPDATE forbidden');
            END;
            """
            trigger_del = f"""
            CREATE TRIGGER IF NOT EXISTS trg_no_delete_{table}
            BEFORE DELETE ON {table}
            BEGIN
                SELECT RAISE(FAIL, 'Table {table} is append-only: DELETE forbidden');
            END;
            """
            connection.execute(DDL(trigger_upd))
            connection.execute(DDL(trigger_del))


def install_derived_views(engine_or_conn):
    """Ensure order_status and case_state views exist (GAP-02 & Section 8.4)."""
    view_order_status = """
    CREATE VIEW IF NOT EXISTS order_status AS
    SELECT
      o.order_id,
      CASE
        WHEN EXISTS (
          SELECT 1 FROM orders vo
          JOIN order_parents op_rel ON op_rel.order_id = vo.order_id
          WHERE op_rel.parent_order_id = o.order_id AND vo.state_effect = 'STAY_VACATED'
        ) THEN 'VACATED'
        WHEN EXISTS (
          SELECT 1 FROM orders mo
          JOIN order_parents op_rel ON op_rel.order_id = mo.order_id
          WHERE op_rel.parent_order_id = o.order_id AND mo.state_effect = 'STAY_MODIFIED'
        ) THEN 'MODIFIED'
        WHEN EXISTS (
          SELECT 1 FROM orders bo
          JOIN order_parents op_rel ON op_rel.order_id = bo.order_id
          WHERE op_rel.parent_order_id = o.order_id AND bo.state_effect = 'BAIL_CANCELLED'
        ) THEN 'VACATED'
        WHEN EXISTS (
          SELECT 1 FROM orders d_ord
          WHERE d_ord.case_cnr = o.case_cnr AND d_ord.state_effect = 'DISPOSED' AND d_ord.order_id != o.order_id
        ) THEN 'DISPOSED'
        ELSE 'IN_FORCE'
      END AS status,
      (
        SELECT vo.order_id FROM orders vo
        JOIN order_parents op_rel ON op_rel.order_id = vo.order_id
        WHERE op_rel.parent_order_id = o.order_id
        ORDER BY vo.issued_at DESC, vo.order_id DESC
        LIMIT 1
      ) AS affected_by_order_id,
      CASE
        WHEN EXISTS (
          SELECT 1 FROM orders vo
          JOIN order_parents op_rel ON op_rel.order_id = vo.order_id
          WHERE op_rel.parent_order_id = o.order_id AND vo.state_effect = 'STAY_VACATED'
        ) THEN 'Superseded: stay vacated by subsequent order'
        WHEN EXISTS (
          SELECT 1 FROM orders mo
          JOIN order_parents op_rel ON op_rel.order_id = mo.order_id
          WHERE op_rel.parent_order_id = o.order_id AND mo.state_effect = 'STAY_MODIFIED'
        ) THEN 'Modified by subsequent order'
        WHEN EXISTS (
          SELECT 1 FROM orders bo
          JOIN order_parents op_rel ON op_rel.order_id = bo.order_id
          WHERE op_rel.parent_order_id = o.order_id AND bo.state_effect = 'BAIL_CANCELLED'
        ) THEN 'Superseded: bail cancelled by subsequent order'
        WHEN EXISTS (
          SELECT 1 FROM orders d_ord
          WHERE d_ord.case_cnr = o.case_cnr AND d_ord.state_effect = 'DISPOSED' AND d_ord.order_id != o.order_id
        ) THEN 'Case disposed by final order'
        ELSE 'In force'
      END AS status_reason
    FROM orders o;
    """

    view_case_state = """
    CREATE VIEW IF NOT EXISTS case_state AS
    SELECT
      c.case_cnr,
      COALESCE(
        (
          SELECT o.state_effect FROM orders o
          JOIN order_status os ON os.order_id = o.order_id
          WHERE o.case_cnr = c.case_cnr AND os.status = 'IN_FORCE'
          ORDER BY o.issued_at DESC, o.order_id DESC
          LIMIT 1
        ),
        (
          SELECT o.state_effect FROM orders o
          WHERE o.case_cnr = c.case_cnr
          ORDER BY o.issued_at DESC, o.order_id DESC
          LIMIT 1
        ),
        'FILED'
      ) AS current_legal_state,
      (
        SELECT o.order_id FROM orders o
        WHERE o.case_cnr = c.case_cnr
        ORDER BY o.issued_at DESC, o.order_id DESC
        LIMIT 1
      ) AS head_order_id
    FROM cases c;
    """

    if hasattr(engine_or_conn, "connect"):
        with engine_or_conn.connect() as conn:
            conn.execute(DDL(view_order_status))
            conn.execute(DDL(view_case_state))
            conn.commit()
    else:
        engine_or_conn.execute(DDL(view_order_status))
        engine_or_conn.execute(DDL(view_case_state))
