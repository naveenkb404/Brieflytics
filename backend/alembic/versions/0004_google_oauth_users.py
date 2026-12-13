"""google oauth users

Revision ID: 0004_google_oauth_users
Revises: 0003_approved_clarifications
Create Date: 2026-12-13 17:30:00.000000

"""
from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

revision: str = "0004_google_oauth_users"
down_revision: Union[str, None] = "0003_approved_clarifications"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(length=255),
            nullable=True,
        )
        batch_op.add_column(
            sa.Column(
                "auth_provider",
                sa.String(length=30),
                server_default="local",
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column("google_sub", sa.String(length=255), nullable=True)
        )
        batch_op.create_index("ix_users_google_sub", ["google_sub"], unique=True)


def downgrade() -> None:
    """Revert Google OAuth user columns.

    Refuses to proceed online if Google-only accounts (hashed_password IS NULL)
    still exist so existing user data is never silently deleted.
    """
    if not context.is_offline_mode():
        conn = op.get_bind()
        null_pw_count = conn.execute(
            sa.text("SELECT COUNT(*) FROM users WHERE hashed_password IS NULL")
        ).scalar_one()
        if null_pw_count:
            raise RuntimeError(
                "Cannot downgrade 0004_google_oauth_users while Google-only users "
                "(hashed_password IS NULL) exist. Migrate or remove those accounts first."
            )

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_google_sub")
        batch_op.drop_column("google_sub")
        batch_op.drop_column("auth_provider")
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(length=255),
            nullable=False,
        )
