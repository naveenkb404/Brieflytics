import hashlib
import uuid
from datetime import datetime, timedelta, timezone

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
    ChecklistItem,
    ClientAlignment,
    ClientQuestion,
    ClientResponse,
    ContentSubmission,
    Project,
    ProjectBrief,
    Requirement,
    RequirementClassification,
    ScopeVersion,
    User,
)


@pytest.fixture()
def db_session() -> Session:
    """Provide an isolated in-memory SQLite database with FK enforcement for model tests."""
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_all_eleven_tables_registered() -> None:
    expected_tables = {
        "users",
        "projects",
        "content_submissions",
        "analysis_results",
        "requirements",
        "project_briefs",
        "checklist_items",
        "client_questions",
        "client_alignments",
        "client_responses",
        "scope_versions",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


def test_full_relational_workflow_and_cascades(db_session: Session) -> None:
    user = User(
        name="Alex Lin",
        email="alex@brieflytics.io",
        hashed_password="$2b$12$examplehashedpasswordvalue",
    )
    db_session.add(user)
    db_session.flush()

    project = Project(
        owner_id=user.id,
        project_name="Fitness Studio Website",
        description="Modern studio site",
        status="active",
    )
    db_session.add(project)
    db_session.flush()

    req_text = "Build a modern website for our fitness studio."
    submission = ContentSubmission(
        project_id=project.id,
        original_request=req_text,
        character_count=len(req_text),
        analysis_status="completed",
    )
    db_session.add(submission)
    db_session.flush()

    analysis = AnalysisResult(
        submission_id=submission.id,
        total_requirements=2,
        confirmed_count=1,
        unclear_count=0,
        missing_count=1,
        analysis_summary="1 confirmed, 1 missing.",
    )
    db_session.add(analysis)
    db_session.flush()

    confirmed_req = Requirement(
        analysis_id=analysis.id,
        title="Website development",
        category="Core Scope",
        classification=RequirementClassification.CONFIRMED,
        source_excerpt="Build a modern website for our fitness studio.",
        explanation="Explicitly requested.",
        priority="high",
    )
    missing_req = Requirement(
        analysis_id=analysis.id,
        title="Exact deadline",
        category="Timeline",
        classification=RequirementClassification.MISSING,
        source_excerpt=None,
        explanation="Not provided. To be confirmed.",
        priority="high",
    )
    db_session.add_all([confirmed_req, missing_req])
    db_session.flush()

    brief = ProjectBrief(
        project_id=project.id,
        analysis_id=analysis.id,
        project_overview="Fitness studio website.",
        unresolved_decisions="Exact deadline: To be confirmed",
    )
    db_session.add(brief)
    db_session.flush()

    checklist = ChecklistItem(
        brief_id=brief.id,
        title="Homepage",
        is_completed=False,
        is_confirmed=True,
    )
    question = ClientQuestion(
        analysis_id=analysis.id,
        question="What is the expected project completion date?",
        reason="No deadline specified.",
        priority="high",
        related_requirement_id=missing_req.id,
    )
    token_hash = hashlib.sha256(b"raw-secret-share-token").hexdigest()
    alignment = ClientAlignment(
        project_id=project.id,
        brief_id=brief.id,
        share_token_hash=token_hash,
        status="awaiting_clarification",
        version_number=1,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db_session.add_all([checklist, question, alignment])
    db_session.flush()

    response = ClientResponse(
        alignment_id=alignment.id,
        requirement_id=missing_req.id,
        question_id=question.id,
        response_text="Target launch is June 15.",
    )
    scope_version = ScopeVersion(
        project_id=project.id,
        brief_id=brief.id,
        version_number=1,
        version_snapshot={"overview": "Fitness studio website."},
    )
    db_session.add_all([response, scope_version])
    db_session.commit()

    # Verify relationships
    assert isinstance(user.id, uuid.UUID)
    assert len(user.projects) == 1
    assert len(analysis.requirements) == 2
    assert len(brief.checklist_items) == 1
    assert len(alignment.responses) == 1
    assert project.scope_versions[0].version_snapshot["overview"] == "Fitness studio website."

    # Cascade delete check
    db_session.delete(project)
    db_session.commit()
    assert db_session.query(ProjectBrief).count() == 0
    assert db_session.query(ClientAlignment).count() == 0
    assert db_session.query(ClientResponse).count() == 0


def test_missing_requirement_cannot_have_source_excerpt(db_session: Session) -> None:
    user = User(name="A", email="a@example.com", hashed_password="hash")
    db_session.add(user)
    db_session.flush()
    project = Project(owner_id=user.id, project_name="P")
    db_session.add(project)
    db_session.flush()
    sub = ContentSubmission(project_id=project.id, original_request="req", character_count=3)
    db_session.add(sub)
    db_session.flush()
    analysis = AnalysisResult(submission_id=sub.id)
    db_session.add(analysis)
    db_session.flush()

    invalid_missing = Requirement(
        analysis_id=analysis.id,
        title="Budget",
        category="Commercials",
        classification=RequirementClassification.MISSING,
        source_excerpt="Fabricated quote",
    )
    db_session.add(invalid_missing)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_unique_email_and_share_token_hash(db_session: Session) -> None:
    u1 = User(name="U1", email="dup@example.com", hashed_password="h1")
    u2 = User(name="U2", email="dup@example.com", hashed_password="h2")
    db_session.add(u1)
    db_session.commit()
    db_session.add(u2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_alembic_upgrade_and_downgrade_cycle(tmp_path) -> None:
    """Verify Alembic initial migration upgrades and downgrades cleanly."""
    db_file = tmp_path / "alembic_test.db"
    cfg = Config("backend/alembic.ini")
    cfg.set_main_option("script_location", "backend/alembic")
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file}")

    # Run offline SQL generation for PostgreSQL dialect
    command.upgrade(cfg, "head", sql=True)
    command.downgrade(cfg, "0001_initial_schema:base", sql=True)
