"""001_initial_schema

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-10-20

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. actors
    op.create_table(
        "actors",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("bench_id", sa.String(length=64), nullable=True),
        sa.Column("bar_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 2. bench_keys
    op.create_table(
        "bench_keys",
        sa.Column("bench_id", sa.String(length=64), primary_key=True),
        sa.Column("court_name", sa.String(length=255), nullable=False),
        sa.Column("ed25519_public_key_hex", sa.String(length=64), nullable=False),
        sa.Column("key_status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
        sa.Column("valid_from", sa.String(length=64), nullable=False),
        sa.Column("valid_to", sa.String(length=64), nullable=True),
        sa.Column("revoked_at", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 3. cases
    op.create_table(
        "cases",
        sa.Column("case_cnr", sa.String(length=64), primary_key=True),
        sa.Column("case_title", sa.String(length=255), nullable=False),
        sa.Column("court_name", sa.String(length=255), nullable=False),
        sa.Column("bench_id", sa.String(length=64), nullable=False),
        sa.Column("parties", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 4. case_lawyers
    op.create_table(
        "case_lawyers",
        sa.Column("case_cnr", sa.String(length=64), sa.ForeignKey("cases.case_cnr"), nullable=False),
        sa.Column("actor_id", sa.String(length=64), sa.ForeignKey("actors.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("case_cnr", "actor_id"),
    )

    # 5. orders (append-only)
    op.create_table(
        "orders",
        sa.Column("order_id", sa.String(length=64), primary_key=True),
        sa.Column("case_cnr", sa.String(length=64), sa.ForeignKey("cases.case_cnr"), nullable=False),
        sa.Column("bench_id", sa.String(length=64), nullable=False),
        sa.Column("state_effect", sa.String(length=64), nullable=False),
        sa.Column("merkle_root", sa.String(length=64), nullable=False),
        sa.Column("parent_node_hash", sa.String(length=64), nullable=False),
        sa.Column("node_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("signature", sa.String(length=255), nullable=False),
        sa.Column("signed_payload_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("issued_at", sa.String(length=64), nullable=False),
        sa.Column("issued_by", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 6. order_parents (append-only)
    op.create_table(
        "order_parents",
        sa.Column("order_id", sa.String(length=64), sa.ForeignKey("orders.order_id"), nullable=False),
        sa.Column("parent_order_id", sa.String(length=64), sa.ForeignKey("orders.order_id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("order_id", "parent_order_id"),
    )

    # 7. clauses (append-only)
    op.create_table(
        "clauses",
        sa.Column("order_id", sa.String(length=64), sa.ForeignKey("orders.order_id"), nullable=False),
        sa.Column("clause_index", sa.Integer(), nullable=False),
        sa.Column("clause_type", sa.String(length=64), nullable=False),
        sa.Column("display_text", sa.Text(), nullable=False),
        sa.Column("canonical_text", sa.Text(), nullable=False),
        sa.Column("salt", sa.LargeBinary(), nullable=False),
        sa.Column("leaf_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("order_id", "clause_index"),
    )

    # 8. obligations
    op.create_table(
        "obligations",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("order_id", sa.String(length=64), sa.ForeignKey("orders.order_id"), nullable=False),
        sa.Column("obligation_title", sa.String(length=255), nullable=False),
        sa.Column("responsible_party", sa.String(length=255), nullable=True),
        sa.Column("due_date_iso", sa.String(length=64), nullable=True),
        sa.Column("statutory_section", sa.String(length=128), nullable=True),
        sa.Column("penalty_or_surety_amount", sa.Integer(), nullable=True),
        sa.Column("source_clause_index", sa.Integer(), nullable=False),
        sa.Column("evidence_quote", sa.Text(), nullable=False),
        sa.Column("relative_deadline", sa.JSON(), nullable=True),
        sa.Column("extractor", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 9. events (append-only)
    op.create_table(
        "events",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("type", sa.String(length=64), nullable=False),
        sa.Column("ref_id", sa.String(length=64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 10. redaction_exports
    op.create_table(
        "redaction_exports",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("order_id", sa.String(length=64), sa.ForeignKey("orders.order_id"), nullable=False),
        sa.Column("actor_id", sa.String(length=64), sa.ForeignKey("actors.id"), nullable=False),
        sa.Column("hidden_indices", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 11. verification_logs
    op.create_table(
        "verification_logs",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("order_id", sa.String(length=64), nullable=True),
        sa.Column("verdict", sa.String(length=32), nullable=False),
        sa.Column("reason_codes", sa.JSON(), nullable=False),
        sa.Column("input_kind", sa.String(length=32), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 12. webhook_deliveries
    op.create_table(
        "webhook_deliveries",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("event_id", sa.String(length=64), sa.ForeignKey("events.id"), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 13. Derived Views: order_status and case_state
    op.execute("""
    CREATE VIEW order_status AS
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
        SELECT aff.order_id FROM orders aff
        JOIN order_parents op_aff ON op_aff.order_id = aff.order_id
        WHERE op_aff.parent_order_id = o.order_id AND aff.state_effect IN ('STAY_VACATED', 'STAY_MODIFIED', 'BAIL_CANCELLED')
        LIMIT 1
      ) AS affected_by_order_id,
      'Derived from DAG supersession rules' AS status_reason
    FROM orders o;
    """)

    op.execute("""
    CREATE VIEW case_state AS
    SELECT
      c.case_cnr,
      COALESCE(
        (SELECT o.state_effect FROM orders o WHERE o.case_cnr = c.case_cnr ORDER BY o.issued_at DESC, o.order_id DESC LIMIT 1),
        'FILED'
      ) AS current_legal_state,
      (SELECT o.order_id FROM orders o WHERE o.case_cnr = c.case_cnr ORDER BY o.issued_at DESC, o.order_id DESC LIMIT 1) AS head_order_id
    FROM cases c;
    """)

    # 14. Append-Only Triggers for SQLite
    conn = op.get_bind()
    dialect = conn.dialect.name
    if dialect == "sqlite":
        for tbl in ["orders", "clauses", "order_parents", "events"]:
            op.execute(f"""
            CREATE TRIGGER trg_append_only_update_{tbl}
            BEFORE UPDATE ON {tbl}
            BEGIN
                SELECT RAISE(FAIL, 'Table {tbl} is append-only: UPDATE is forbidden');
            END;
            """)
            op.execute(f"""
            CREATE TRIGGER trg_append_only_delete_{tbl}
            BEFORE DELETE ON {tbl}
            BEGIN
                SELECT RAISE(FAIL, 'Table {tbl} is append-only: DELETE is forbidden');
            END;
            """)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS case_state")
    op.execute("DROP VIEW IF EXISTS order_status")
    op.drop_table("webhook_deliveries")
    op.drop_table("verification_logs")
    op.drop_table("redaction_exports")
    op.drop_table("events")
    op.drop_table("obligations")
    op.drop_table("clauses")
    op.drop_table("order_parents")
    op.drop_table("orders")
    op.drop_table("case_lawyers")
    op.drop_table("cases")
    op.drop_table("bench_keys")
    op.drop_table("actors")
