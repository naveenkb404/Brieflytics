"""smart clarification workflow

Revision ID: 0002_smart_clarification_workflow
Revises: 0001_initial_schema
Create Date: 2026-12-10 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_smart_clarify"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

clarification_form_status_enum = sa.Enum(
    "DRAFT", "PUBLISHED", "CLOSED", name="clarification_form_status"
)
clarification_field_type_enum = sa.Enum(
    "SHORT_TEXT",
    "LONG_TEXT",
    "SINGLE_CHOICE",
    "DATE",
    "BUDGET",
    name="clarification_field_type",
)
clarification_submission_status_enum = sa.Enum(
    "PENDING_REVIEW",
    "PARTIALLY_REVIEWED",
    "REVIEWED",
    name="clarification_submission_status",
)
client_response_review_status_enum = sa.Enum(
    "PENDING_REVIEW",
    "APPROVED",
    "REJECTED",
    "NEEDS_CLARIFICATION",
    name="client_response_review_status",
)
clarification_audit_action_enum = sa.Enum(
    "APPROVED",
    "REJECTED",
    "REQUESTED_CLARIFICATION",
    name="clarification_audit_action",
)


def _col_enum(enum_type: sa.Enum, dialect_name: str) -> sa.types.TypeEngine:
    if dialect_name == "postgresql":
        return postgresql.ENUM(*enum_type.enums, name=enum_type.name, create_type=False)
    return enum_type


def upgrade() -> None:
    bind = op.get_bind()
    dialect_name = bind.dialect.name
    clarification_form_status_enum.create(bind, checkfirst=True)
    clarification_field_type_enum.create(bind, checkfirst=True)
    clarification_submission_status_enum.create(bind, checkfirst=True)
    client_response_review_status_enum.create(bind, checkfirst=True)
    clarification_audit_action_enum.create(bind, checkfirst=True)

    # 1. clarification_forms
    op.create_table(
        "clarification_forms",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("brief_id", sa.Uuid(), nullable=True),
        sa.Column("alignment_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "status",
            _col_enum(clarification_form_status_enum, dialect_name),
            server_default="DRAFT",
            nullable=False,
        ),
        sa.Column(
            "allow_multiple_submissions",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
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
        sa.ForeignKeyConstraint(["alignment_id"], ["client_alignments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["brief_id"], ["project_briefs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_clarification_forms_project_id", "clarification_forms", ["project_id"], unique=False)
    op.create_index("ix_clarification_forms_brief_id", "clarification_forms", ["brief_id"], unique=False)
    op.create_index("ix_clarification_forms_alignment_id", "clarification_forms", ["alignment_id"], unique=True)
    op.create_index("ix_clarification_forms_created_by_id", "clarification_forms", ["created_by_id"], unique=False)
    op.create_index("ix_clarification_forms_status", "clarification_forms", ["status"], unique=False)

    # 2. clarification_form_items
    op.create_table(
        "clarification_form_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("form_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=True),
        sa.Column("requirement_id", sa.Uuid(), nullable=True),
        sa.Column("prompt_text", sa.Text(), nullable=False),
        sa.Column("helper_text", sa.Text(), nullable=True),
        sa.Column(
            "field_type",
            _col_enum(clarification_field_type_enum, dialect_name),
            server_default="LONG_TEXT",
            nullable=False,
        ),
        sa.Column(
            "options_json",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
        sa.Column(
            "is_required",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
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
        sa.CheckConstraint("display_order >= 0", name="ck_clarification_item_order_non_negative"),
        sa.CheckConstraint(
            "field_type != 'SINGLE_CHOICE' OR options_json IS NOT NULL",
            name="ck_clarification_item_single_choice_options",
        ),
        sa.ForeignKeyConstraint(["form_id"], ["clarification_forms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["client_questions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["requirement_id"], ["requirements.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_clarification_form_items_form_id", "clarification_form_items", ["form_id"], unique=False)
    op.create_index("ix_clarification_form_items_question_id", "clarification_form_items", ["question_id"], unique=False)
    op.create_index("ix_clarification_form_items_requirement_id", "clarification_form_items", ["requirement_id"], unique=False)

    # 3. clarification_submissions
    op.create_table(
        "clarification_submissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("form_id", sa.Uuid(), nullable=False),
        sa.Column("alignment_id", sa.Uuid(), nullable=False),
        sa.Column("respondent_name", sa.String(length=120), nullable=True),
        sa.Column("respondent_email", sa.String(length=255), nullable=True),
        sa.Column("submission_hash", sa.String(length=128), nullable=False),
        sa.Column(
            "status",
            _col_enum(clarification_submission_status_enum, dialect_name),
            server_default="PENDING_REVIEW",
            nullable=False,
        ),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["alignment_id"], ["client_alignments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["form_id"], ["clarification_forms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("form_id", "submission_hash", name="uq_clarification_submission_form_hash"),
    )
    op.create_index("ix_clarification_submissions_form_id", "clarification_submissions", ["form_id"], unique=False)
    op.create_index("ix_clarification_submissions_alignment_id", "clarification_submissions", ["alignment_id"], unique=False)
    op.create_index("ix_clarification_submissions_submission_hash", "clarification_submissions", ["submission_hash"], unique=False)
    op.create_index("ix_clarification_submissions_status", "clarification_submissions", ["status"], unique=False)

    # 4. Extend client_responses (backward compatible with existing rows)
    op.add_column("client_responses", sa.Column("submission_id", sa.Uuid(), nullable=True))
    op.add_column("client_responses", sa.Column("form_item_id", sa.Uuid(), nullable=True))
    op.add_column(
        "client_responses",
        sa.Column(
            "review_status",
            _col_enum(client_response_review_status_enum, dialect_name),
            server_default="PENDING_REVIEW",
            nullable=False,
        ),
    )
    op.add_column("client_responses", sa.Column("reviewed_by_id", sa.Uuid(), nullable=True))
    op.add_column("client_responses", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("client_responses", sa.Column("reviewer_notes", sa.Text(), nullable=True))

    op.create_foreign_key(
        "fk_client_responses_submission_id",
        "client_responses",
        "clarification_submissions",
        ["submission_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_client_responses_form_item_id",
        "client_responses",
        "clarification_form_items",
        ["form_item_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_client_responses_reviewed_by_id",
        "client_responses",
        "users",
        ["reviewed_by_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_client_responses_submission_id", "client_responses", ["submission_id"], unique=False)
    op.create_index("ix_client_responses_form_item_id", "client_responses", ["form_item_id"], unique=False)
    op.create_index("ix_client_responses_review_status", "client_responses", ["review_status"], unique=False)
    op.create_index("ix_client_responses_reviewed_by_id", "client_responses", ["reviewed_by_id"], unique=False)

    # 5. clarification_audit_logs
    op.create_table(
        "clarification_audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("response_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("action", _col_enum(clarification_audit_action_enum, dialect_name), nullable=False),
        sa.Column(
            "previous_state",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column(
            "new_state",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["response_id"], ["client_responses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_clarification_audit_logs_project_id", "clarification_audit_logs", ["project_id"], unique=False)
    op.create_index("ix_clarification_audit_logs_response_id", "clarification_audit_logs", ["response_id"], unique=False)
    op.create_index("ix_clarification_audit_logs_actor_id", "clarification_audit_logs", ["actor_id"], unique=False)
    op.create_index("ix_clarification_audit_logs_action", "clarification_audit_logs", ["action"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_clarification_audit_logs_action", table_name="clarification_audit_logs")
    op.drop_index("ix_clarification_audit_logs_actor_id", table_name="clarification_audit_logs")
    op.drop_index("ix_clarification_audit_logs_response_id", table_name="clarification_audit_logs")
    op.drop_index("ix_clarification_audit_logs_project_id", table_name="clarification_audit_logs")
    op.drop_table("clarification_audit_logs")

    op.drop_index("ix_client_responses_reviewed_by_id", table_name="client_responses")
    op.drop_index("ix_client_responses_review_status", table_name="client_responses")
    op.drop_index("ix_client_responses_form_item_id", table_name="client_responses")
    op.drop_index("ix_client_responses_submission_id", table_name="client_responses")
    op.drop_constraint("fk_client_responses_reviewed_by_id", "client_responses", type_="foreignkey")
    op.drop_constraint("fk_client_responses_form_item_id", "client_responses", type_="foreignkey")
    op.drop_constraint("fk_client_responses_submission_id", "client_responses", type_="foreignkey")
    op.drop_column("client_responses", "reviewer_notes")
    op.drop_column("client_responses", "reviewed_at")
    op.drop_column("client_responses", "reviewed_by_id")
    op.drop_column("client_responses", "review_status")
    op.drop_column("client_responses", "form_item_id")
    op.drop_column("client_responses", "submission_id")

    op.drop_index("ix_clarification_submissions_status", table_name="clarification_submissions")
    op.drop_index("ix_clarification_submissions_submission_hash", table_name="clarification_submissions")
    op.drop_index("ix_clarification_submissions_alignment_id", table_name="clarification_submissions")
    op.drop_index("ix_clarification_submissions_form_id", table_name="clarification_submissions")
    op.drop_table("clarification_submissions")

    op.drop_index("ix_clarification_form_items_requirement_id", table_name="clarification_form_items")
    op.drop_index("ix_clarification_form_items_question_id", table_name="clarification_form_items")
    op.drop_index("ix_clarification_form_items_form_id", table_name="clarification_form_items")
    op.drop_table("clarification_form_items")

    op.drop_index("ix_clarification_forms_status", table_name="clarification_forms")
    op.drop_index("ix_clarification_forms_created_by_id", table_name="clarification_forms")
    op.drop_index("ix_clarification_forms_alignment_id", table_name="clarification_forms")
    op.drop_index("ix_clarification_forms_brief_id", table_name="clarification_forms")
    op.drop_index("ix_clarification_forms_project_id", table_name="clarification_forms")
    op.drop_table("clarification_forms")

    bind = op.get_bind()
    clarification_audit_action_enum.drop(bind, checkfirst=True)
    client_response_review_status_enum.drop(bind, checkfirst=True)
    clarification_submission_status_enum.drop(bind, checkfirst=True)
    clarification_field_type_enum.drop(bind, checkfirst=True)
    clarification_form_status_enum.drop(bind, checkfirst=True)
