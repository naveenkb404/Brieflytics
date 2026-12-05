"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-04 14:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. users
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # 2. projects
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("project_name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"], unique=False)
    op.create_index("ix_projects_status", "projects", ["status"], unique=False)

    # 3. content_submissions
    op.create_table(
        "content_submissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("original_request", sa.Text(), nullable=False),
        sa.Column("character_count", sa.Integer(), nullable=False),
        sa.Column("analysis_status", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("character_count >= 0", name="ck_submissions_char_count_non_negative"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_content_submissions_project_id", "content_submissions", ["project_id"], unique=False)
    op.create_index("ix_content_submissions_analysis_status", "content_submissions", ["analysis_status"], unique=False)

    # 4. analysis_results
    op.create_table(
        "analysis_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("submission_id", sa.Uuid(), nullable=False),
        sa.Column("total_requirements", sa.Integer(), nullable=False),
        sa.Column("confirmed_count", sa.Integer(), nullable=False),
        sa.Column("unclear_count", sa.Integer(), nullable=False),
        sa.Column("missing_count", sa.Integer(), nullable=False),
        sa.Column("analysis_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("total_requirements >= 0", name="ck_analysis_total_non_negative"),
        sa.CheckConstraint("confirmed_count >= 0", name="ck_analysis_confirmed_non_negative"),
        sa.CheckConstraint("unclear_count >= 0", name="ck_analysis_unclear_non_negative"),
        sa.CheckConstraint("missing_count >= 0", name="ck_analysis_missing_non_negative"),
        sa.ForeignKeyConstraint(["submission_id"], ["content_submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_analysis_results_submission_id", "analysis_results", ["submission_id"], unique=True)

    # 5. requirements
    op.create_table(
        "requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column(
            "classification",
            sa.Enum("CONFIRMED", "UNCLEAR", "MISSING", name="requirement_classification"),
            nullable=False,
        ),
        sa.Column("source_excerpt", sa.Text(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(length=30), nullable=False),
        sa.Column("is_resolved", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "classification != 'MISSING' OR source_excerpt IS NULL",
            name="ck_requirements_missing_no_excerpt",
        ),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_requirements_analysis_id", "requirements", ["analysis_id"], unique=False)
    op.create_index("ix_requirements_category", "requirements", ["category"], unique=False)
    op.create_index("ix_requirements_classification", "requirements", ["classification"], unique=False)

    # 6. project_briefs
    op.create_table(
        "project_briefs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=True),
        sa.Column("project_overview", sa.Text(), nullable=True),
        sa.Column("objectives", sa.Text(), nullable=True),
        sa.Column("deliverables", sa.Text(), nullable=True),
        sa.Column("technical_constraints", sa.Text(), nullable=True),
        sa.Column("responsibilities", sa.Text(), nullable=True),
        sa.Column("timeline", sa.Text(), nullable=True),
        sa.Column("scope_boundaries", sa.Text(), nullable=True),
        sa.Column("definition_of_done", sa.Text(), nullable=True),
        sa.Column("unresolved_decisions", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_project_briefs_project_id", "project_briefs", ["project_id"], unique=False)
    op.create_index("ix_project_briefs_analysis_id", "project_briefs", ["analysis_id"], unique=False)

    # 7. checklist_items
    op.create_table(
        "checklist_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("brief_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.Column("is_confirmed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["brief_id"], ["project_briefs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_checklist_items_brief_id", "checklist_items", ["brief_id"], unique=False)

    # 8. client_questions
    op.create_table(
        "client_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(length=30), nullable=False),
        sa.Column("related_requirement_id", sa.Uuid(), nullable=True),
        sa.Column("is_resolved", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["related_requirement_id"], ["requirements.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_client_questions_analysis_id", "client_questions", ["analysis_id"], unique=False)
    op.create_index("ix_client_questions_priority", "client_questions", ["priority"], unique=False)
    op.create_index("ix_client_questions_related_requirement_id", "client_questions", ["related_requirement_id"], unique=False)

    # 9. client_alignments
    op.create_table(
        "client_alignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("brief_id", sa.Uuid(), nullable=False),
        sa.Column("share_token_hash", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("version_number >= 1", name="ck_alignment_version_positive"),
        sa.ForeignKeyConstraint(["brief_id"], ["project_briefs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_client_alignments_project_id", "client_alignments", ["project_id"], unique=False)
    op.create_index("ix_client_alignments_brief_id", "client_alignments", ["brief_id"], unique=False)
    op.create_index("ix_client_alignments_share_token_hash", "client_alignments", ["share_token_hash"], unique=True)
    op.create_index("ix_client_alignments_status", "client_alignments", ["status"], unique=False)

    # 10. client_responses
    op.create_table(
        "client_responses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("alignment_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=True),
        sa.Column("question_id", sa.Uuid(), nullable=True),
        sa.Column("response_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["alignment_id"], ["client_alignments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["client_questions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["requirement_id"], ["requirements.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_client_responses_alignment_id", "client_responses", ["alignment_id"], unique=False)
    op.create_index("ix_client_responses_requirement_id", "client_responses", ["requirement_id"], unique=False)
    op.create_index("ix_client_responses_question_id", "client_responses", ["question_id"], unique=False)

    # 11. scope_versions
    op.create_table(
        "scope_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("brief_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column(
            "version_snapshot",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("version_number >= 1", name="ck_scope_version_positive"),
        sa.ForeignKeyConstraint(["brief_id"], ["project_briefs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scope_versions_project_id", "scope_versions", ["project_id"], unique=False)
    op.create_index("ix_scope_versions_brief_id", "scope_versions", ["brief_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_scope_versions_brief_id", table_name="scope_versions")
    op.drop_index("ix_scope_versions_project_id", table_name="scope_versions")
    op.drop_table("scope_versions")

    op.drop_index("ix_client_responses_question_id", table_name="client_responses")
    op.drop_index("ix_client_responses_requirement_id", table_name="client_responses")
    op.drop_index("ix_client_responses_alignment_id", table_name="client_responses")
    op.drop_table("client_responses")

    op.drop_index("ix_client_alignments_status", table_name="client_alignments")
    op.drop_index("ix_client_alignments_share_token_hash", table_name="client_alignments")
    op.drop_index("ix_client_alignments_brief_id", table_name="client_alignments")
    op.drop_index("ix_client_alignments_project_id", table_name="client_alignments")
    op.drop_table("client_alignments")

    op.drop_index("ix_client_questions_related_requirement_id", table_name="client_questions")
    op.drop_index("ix_client_questions_priority", table_name="client_questions")
    op.drop_index("ix_client_questions_analysis_id", table_name="client_questions")
    op.drop_table("client_questions")

    op.drop_index("ix_checklist_items_brief_id", table_name="checklist_items")
    op.drop_table("checklist_items")

    op.drop_index("ix_project_briefs_analysis_id", table_name="project_briefs")
    op.drop_index("ix_project_briefs_project_id", table_name="project_briefs")
    op.drop_table("project_briefs")

    op.drop_index("ix_requirements_classification", table_name="requirements")
    op.drop_index("ix_requirements_category", table_name="requirements")
    op.drop_index("ix_requirements_analysis_id", table_name="requirements")
    op.drop_table("requirements")
    sa.Enum(name="requirement_classification").drop(op.get_bind(), checkfirst=True)

    op.drop_index("ix_analysis_results_submission_id", table_name="analysis_results")
    op.drop_table("analysis_results")

    op.drop_index("ix_content_submissions_analysis_status", table_name="content_submissions")
    op.drop_index("ix_content_submissions_project_id", table_name="content_submissions")
    op.drop_table("content_submissions")

    op.drop_index("ix_projects_status", table_name="projects")
    op.drop_index("ix_projects_owner_id", table_name="projects")
    op.drop_table("projects")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
