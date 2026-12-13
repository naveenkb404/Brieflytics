import hashlib
import io
from contextlib import redirect_stdout

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.database.base import Base
from app.models import (
    AnalysisResult,
    ClarificationAuditAction,
    ClarificationAuditLog,
    ClarificationFieldType,
    ClarificationForm,
    ClarificationFormItem,
    ClarificationFormStatus,
    ClarificationSubmission,
    ClarificationSubmissionStatus,
    ClientAlignment,
    ClientQuestion,
    ClientResponse,
    ClientResponseReviewStatus,
    ContentSubmission,
    Project,
    ProjectBrief,
    Requirement,
    RequirementClassification,
    User,
)


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_fks(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def _seed_base_graph(db: Session):
    user = User(name="Dev Lead", email="dev@brieflytics.io", hashed_password="hash")
    db.add(user)
    db.flush()
    project = Project(owner_id=user.id, project_name="Clarification Project")
    db.add(project)
    db.flush()
    sub = ContentSubmission(project_id=project.id, original_request="Need a website.", character_count=15)
    db.add(sub)
    db.flush()
    analysis = AnalysisResult(submission_id=sub.id, total_requirements=1, unclear_count=1)
    db.add(analysis)
    db.flush()
    req = Requirement(
        analysis_id=analysis.id,
        title="Target launch date",
        category="Timeline",
        classification=RequirementClassification.MISSING,
        source_excerpt=None,
    )
    brief = ProjectBrief(project_id=project.id, analysis_id=analysis.id, project_overview="Site")
    db.add_all([req, brief])
    db.flush()
    question = ClientQuestion(
        analysis_id=analysis.id,
        question="What is the target launch date?",
        priority="HIGH",
        related_requirement_id=req.id,
    )
    alignment = ClientAlignment(
        project_id=project.id,
        brief_id=brief.id,
        share_token_hash=hashlib.sha256(b"secure-token").hexdigest(),
        status="awaiting_clarification",
        version_number=1,
    )
    db.add_all([question, alignment])
    db.flush()
    return user, project, req, brief, question, alignment


def test_clarification_tables_registered_on_metadata() -> None:
    expected = {
        "clarification_forms",
        "clarification_form_items",
        "clarification_submissions",
        "clarification_audit_logs",
        "client_responses",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))


def test_clarification_workflow_relationships_and_constraints(db_session: Session) -> None:
    user, project, req, brief, question, alignment = _seed_base_graph(db_session)

    form = ClarificationForm(
        project_id=project.id,
        brief_id=brief.id,
        alignment_id=alignment.id,
        created_by_id=user.id,
        title="Launch & Scope Clarification",
        status=ClarificationFormStatus.PUBLISHED,
    )
    db_session.add(form)
    db_session.flush()

    item1 = ClarificationFormItem(
        form_id=form.id,
        question_id=question.id,
        requirement_id=req.id,
        prompt_text="When do you want to launch?",
        field_type=ClarificationFieldType.DATE,
        is_required=True,
        display_order=0,
    )
    item2 = ClarificationFormItem(
        form_id=form.id,
        prompt_text="Preferred hosting tier?",
        field_type=ClarificationFieldType.SINGLE_CHOICE,
        options_json=["Managed Cloud", "Client Self-Hosted"],
        is_required=True,
        display_order=1,
    )
    db_session.add_all([item1, item2])
    db_session.flush()

    submission = ClarificationSubmission(
        form_id=form.id,
        alignment_id=alignment.id,
        respondent_name="Studio Owner",
        respondent_email="client@studio.io",
        submission_hash=hashlib.sha256(b"payload-1").hexdigest(),
        status=ClarificationSubmissionStatus.PENDING_REVIEW,
    )
    db_session.add(submission)
    db_session.flush()

    resp = ClientResponse(
        alignment_id=alignment.id,
        submission_id=submission.id,
        form_item_id=item1.id,
        requirement_id=req.id,
        question_id=question.id,
        response_text="June 30, 2027",
    )
    db_session.add(resp)
    db_session.flush()
    assert resp.review_status == ClientResponseReviewStatus.PENDING_REVIEW

    audit = ClarificationAuditLog(
        project_id=project.id,
        response_id=resp.id,
        actor_id=user.id,
        action=ClarificationAuditAction.APPROVED,
        previous_state={"review_status": "PENDING_REVIEW"},
        new_state={"review_status": "APPROVED"},
        notes="Confirmed target date with client.",
    )
    db_session.add(audit)
    db_session.commit()

    assert len(form.items) == 2
    assert len(submission.responses) == 1
    assert len(resp.audit_logs) == 1
    assert alignment.clarification_form.id == form.id

    # Backward compatibility: legacy ClientResponse without submission_id/form_item_id
    legacy_resp = ClientResponse(
        alignment_id=alignment.id,
        question_id=question.id,
        response_text="Legacy response",
    )
    db_session.add(legacy_resp)
    db_session.commit()
    assert legacy_resp.review_status == ClientResponseReviewStatus.PENDING_REVIEW

    # Duplicate submission hash on same form raises IntegrityError
    dup_sub = ClarificationSubmission(
        form_id=form.id,
        alignment_id=alignment.id,
        submission_hash=submission.submission_hash,
    )
    db_session.add(dup_sub)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # SINGLE_CHOICE without options_json violates CheckConstraint
    invalid_choice = ClarificationFormItem(
        form_id=form.id,
        prompt_text="Pick one",
        field_type=ClarificationFieldType.SINGLE_CHOICE,
        options_json=None,
        display_order=2,
    )
    db_session.add(invalid_choice)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_alembic_0002_postgresql_sql_upgrade_and_downgrade() -> None:
    cfg = Config("backend/alembic.ini")
    cfg.set_main_option("script_location", "backend/alembic")

    up_buf = io.StringIO()
    with redirect_stdout(up_buf):
        command.upgrade(cfg, "0002_smart_clarify", sql=True)
    up_sql = up_buf.getvalue()
    assert "CREATE TABLE clarification_forms" in up_sql
    assert "CREATE TABLE clarification_form_items" in up_sql
    assert "CREATE TABLE clarification_submissions" in up_sql
    assert "CREATE TABLE clarification_audit_logs" in up_sql
    assert "ALTER TABLE client_responses" in up_sql
    assert "JSONB" in up_sql

    down_buf = io.StringIO()
    with redirect_stdout(down_buf):
        command.downgrade(
            cfg,
            "0002_smart_clarify:0001_initial_schema",
            sql=True,
        )
    down_sql = down_buf.getvalue()
    assert "DROP TABLE clarification_audit_logs" in down_sql
    assert "DROP TABLE clarification_submissions" in down_sql
    assert "DROP TABLE clarification_form_items" in down_sql
    assert "DROP TABLE clarification_forms" in down_sql
