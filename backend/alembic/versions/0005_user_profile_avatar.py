"""user profile avatar

Revision ID: 0005_user_profile_avatar
Revises: 0004_google_oauth_users
Create Date: 2026-12-14 13:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_user_profile_avatar"
down_revision: Union[str, None] = "0004_google_oauth_users"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_url", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "avatar_url")
