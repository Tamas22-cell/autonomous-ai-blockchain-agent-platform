"""initial database schema

Revision ID: 5cfbef61ea5d
Revises:
Create Date: 2026-11-30 10:04:12.604076
"""

from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5cfbef61ea5d"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("address", sa.String(length=42), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("address"),
    )
    op.create_index(op.f("ix_agents_address"), "agents", ["address"], unique=False)

    op.create_table(
        "policies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("allowed", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("action"),
    )
    op.create_index(op.f("ix_policies_action"), "policies", ["action"], unique=False)

    op.create_table(
        "executions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("agent_address", sa.String(length=42), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("allowed", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("result", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_executions_action"), "executions", ["action"], unique=False)
    op.create_index(
        op.f("ix_executions_agent_address"),
        "executions",
        ["agent_address"],
        unique=False,
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("allowed", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("previous_hash", sa.String(length=64), nullable=False),
        sa.Column("entry_hash", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entry_hash"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index(op.f("ix_audit_events_action"), "audit_events", ["action"], unique=False)
    op.create_index(
        op.f("ix_audit_events_entry_hash"),
        "audit_events",
        ["entry_hash"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_event_id"),
        "audit_events",
        ["event_id"],
        unique=False,
    )

    now = datetime.now(timezone.utc)
    policies = sa.table(
        "policies",
        sa.column("action", sa.String),
        sa.column("allowed", sa.Boolean),
        sa.column("reason", sa.String),
        sa.column("active", sa.Boolean),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        policies,
        [
            {
                "action": "research",
                "allowed": True,
                "reason": "Policy checks passed",
                "active": True,
                "created_at": now,
            },
            {
                "action": "risk_analysis",
                "allowed": True,
                "reason": "Policy checks passed",
                "active": True,
                "created_at": now,
            },
            {
                "action": "read_blockchain",
                "allowed": True,
                "reason": "Policy checks passed",
                "active": True,
                "created_at": now,
            },
            {
                "action": "transfer",
                "allowed": False,
                "reason": "Financial execution blocked",
                "active": True,
                "created_at": now,
            },
            {
                "action": "swap",
                "allowed": False,
                "reason": "Financial execution blocked",
                "active": True,
                "created_at": now,
            },
            {
                "action": "sign_transaction",
                "allowed": False,
                "reason": "Financial execution blocked",
                "active": True,
                "created_at": now,
            },
            {
                "action": "deploy_contract",
                "allowed": False,
                "reason": "Financial execution blocked",
                "active": True,
                "created_at": now,
            },
            {
                "action": "withdraw",
                "allowed": False,
                "reason": "Financial execution blocked",
                "active": True,
                "created_at": now,
            },
        ],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_audit_events_event_id"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_entry_hash"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_action"), table_name="audit_events")
    op.drop_table("audit_events")

    op.drop_index(op.f("ix_executions_agent_address"), table_name="executions")
    op.drop_index(op.f("ix_executions_action"), table_name="executions")
    op.drop_table("executions")

    op.drop_index(op.f("ix_policies_action"), table_name="policies")
    op.drop_table("policies")

    op.drop_index(op.f("ix_agents_address"), table_name="agents")
    op.drop_table("agents")
