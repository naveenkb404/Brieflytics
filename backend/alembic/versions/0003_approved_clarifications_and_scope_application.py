"""approved clarifications and scope application

Revision ID: 0003_approved_clarifications
Revises: 0002_smart_clarification_workflow
Create Date: 2026-12-10 18:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_approved_clarifications"
down_revision: Union[str, None] = "0002_smart_clarify"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

clarification_application_status_enum = sa.Enum(
    "PENDING_APPLICATION",
    "APPLIED",
    name="clarification_application_status",
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        with op.get_context().autocommit_block():
            op.execute(
                "ALTER TYPE clarification_audit_action ADD VALUE IF NOT EXISTS 'SCOPE_APPLIED'"
            )
            op.execute(
                "ALTER TYPE clarification_audit_action ADD VALUE IF NOT EXISTS 'SCOPE_APPLICATION_FAILED'"
            )
        clarification_application_status_enum.create(bind, checkfirst=True)

    with op.batch_alter_table("scope_versions") as batch_op:
        batch_op.add_column(
            sa.Column("previous_version_id", sa.Uuid(as_uuid=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("created_by_id", sa.Uuid(as_uuid=True), nullable=True)
        )
        batch_op.create_index(
            "ix_scope_versions_previous_version_id", ["previous_version_id"]
        )
        batch_op.create_index("ix_scope_versions_created_by_id", ["created_by_id"])
        batch_op.create_foreign_key(
            "fk_scope_versions_previous_version_id",
            "scope_versions",
            ["previous_version_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_scope_versions_created_by_id",
            "users",
            ["created_by_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_unique_constraint(
            "uq_scope_versions_project_version",
            ["project_id", "version_number"],
        )

    op.create_table(
        "approved_clarifications",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "brief_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("project_briefs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "response_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("client_responses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "requirement_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("requirements.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "question_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("client_questions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("original_source_excerpt", sa.Text(), nullable=True),
        sa.Column("approved_text", sa.Text(), nullable=False),
        sa.Column(
            "approved_by_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "application_status",
            postgresql.ENUM(
                "PENDING_APPLICATION",
                "APPLIED",
                name="clarification_application_status",
                create_type=False,
            )
            if bind.dialect.name == "postgresql"
            else sa.Enum(
                "PENDING_APPLICATION",
                "APPLIED",
                name="clarification_application_status",
            ),
            server_default="PENDING_APPLICATION",
            nullable=False,
        ),
        sa.Column(
            "applied_scope_version_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("scope_versions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "applied_by_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("target_section", sa.String(length=60), nullable=True),
        sa.Column(
            "is_scope_change",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "audit_metadata",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_approved_clarifications_project_id",
        "approved_clarifications",
        ["project_id"],
    )
    op.create_index(
        "ix_approved_clarifications_brief_id",
        "approved_clarifications",
        ["brief_id"],
    )
    op.create_index(
        "ix_approved_clarifications_response_id",
        "approved_clarifications",
        ["response_id"],
        unique=True,
    )
    op.create_index(
        "ix_approved_clarifications_requirement_id",
        "approved_clarifications",
        ["requirement_id"],
    )
    op.create_index(
        "ix_approved_clarifications_question_id",
        "approved_clarifications",
        ["question_id"],
    )
    op.create_index(
        "ix_approved_clarifications_approved_by_id",
        "approved_clarifications",
        ["approved_by_id"],
    )
    op.create_index(
        "ix_approved_clarifications_application_status",
        "approved_clarifications",
        ["application_status"],
    )
    op.create_index(
        "ix_approved_clarifications_applied_scope_version_id",
        "approved_clarifications",
        ["applied_scope_version_id"],
    )
    op.create_index(
        "ix_approved_clarifications_applied_by_id",
        "approved_clarifications",
        ["applied_by_id"],
    )


def downgrade() -> None:
    op.drop_table("approved_clarifications")

    with op.batch_alter_table("scope_versions") as batch_op:
        batch_op.drop_constraint("uq_scope_versions_project_version", type_="unique")
        batch_op.drop_constraint("fk_scope_versions_created_by_id", type_="foreignkey")
        batch_op.drop_constraint(
            "fk_scope_versions_previous_version_id", type_="foreignkey"
        )
        batch_op.drop_index("ix_scope_versions_created_by_id")
        batch_op.drop_index("ix_scope_versions_previous_version_id")
        batch_op.drop_column("created_by_id")
        batch_op.drop_column("previous_version_id")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        clarification_application_status_enum.drop(bind, checkfirst=True)
