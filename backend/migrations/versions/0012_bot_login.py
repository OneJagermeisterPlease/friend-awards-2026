import sqlalchemy as sa
from alembic import op

revision = "0012_bot_login"
down_revision = "0011_welcome_bonus"


def upgrade():
    op.create_table(
        "telegram_login_codes",
        sa.Column("code_hash", sa.String(64), primary_key=True),
        sa.Column("browser_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("telegram_id", sa.String(160)),
        sa.Column("username", sa.String(32)),
        sa.Column("first_name", sa.String(120)),
        sa.Column("message_id", sa.BigInteger()),
        sa.Column("edit_pending", sa.Boolean(), nullable=False),
        sa.Column("invite_hash", sa.String(64)),
    )
    op.create_index("ix_telegram_login_codes_expires_at", "telegram_login_codes", ["expires_at"])
    op.execute("DELETE FROM bot_messages")
    op.execute("DELETE FROM bot_notices")
    op.execute("DELETE FROM login_attempts")
    op.execute("DELETE FROM telegram_receipts")


def downgrade():
    op.drop_table("telegram_login_codes")
