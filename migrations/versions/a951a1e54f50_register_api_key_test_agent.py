"""Register the configured API key test agent."""

from alembic import op

revision = "a951a1e54f50"
down_revision = "5cfbef61ea5d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        INSERT INTO agents (address, name, active, created_at)
        VALUES ('0x0000000000000000000000000000000000001234',
                'Sepolia test agent', TRUE, CURRENT_TIMESTAMP)
        ON CONFLICT (address) DO NOTHING
        """
    )


def downgrade() -> None:
    # Preserve agent registrations and any associated execution history.
    pass
