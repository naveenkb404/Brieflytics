import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.clarification import _public_clarify_limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.alignment import ClientAlignment, ScopeVersion
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.clarification import (
    ClarificationAuditAction,
    ClarificationFieldType,
    ClarificationFormStatus,
    ClarificationSubmissionStatus,
    ClientResponseReviewStatus,
)
from app.models.project import Project
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.models.user import User


@pytest.fixture()
def clarify_env(tmp_path):
    db_path = tmp_path / "clarify_workflow.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_fks(dbapi_conn, _conn_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    session_factory = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False
    )

    async def _init() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init())

    async def _override_db():
        async with session_factory() as s:
            yield s

    app.dependency_overrides[get_db] = _override_db
    _public_clarify_limiter.reset()

    yield session_factory

    app.dependency_overrides.clear()
    _public_clarify_limiter.reset()
    asyncio.run(engine.dispose())


async def _register_and_login(
    client: httpx.AsyncClient, name: str, email: str, password: str = "StrongPass123!"
) -> tuple[str, uuid.UUID]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert reg.status_code == 201, reg.text
    client.cookies.clear()
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    client.cookies.clear()
    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200, me.text
    user_id = uuid.UUID(me.json()["id"])
    return token, user_id


async def _seed_project_graph(session_factory, owner_id: uuid.UUID) -> dict[str, uuid.UUID]:
    async with session_factory() as db:
        project = Project(
            owner_id=owner_id,
            project_name="Fitness Studio Redesign",
            description="Public clarification test project",
        )
        db.add(project)
        await db.flush()

        sub = ContentSubmission(
            project_id=project.id,
            original_request="Build a modern website quickly. Budget TBD.",
            character_count=46,
            analysis_status="COMPLETED",
        )
        db.add(sub)
        await db.flush()

        analysis = AnalysisResult(
            submission_id=sub.id,
            total_requirements=3,
            confirmed_count=1,
            unclear_count=1,
            missing_count=1,
        )
        db.add(analysis)
        await db.flush()

        req_confirmed = Requirement(
            analysis_id=analysis.id,
            title="Website development",
            category="Deliverables",
            classification=RequirementClassification.CONFIRMED,
            source_excerpt="Build a modern website",
            explanation="Explicitly requested.",
            priority="HIGH",
        )
        req_unclear = Requirement(
            analysis_id=analysis.id,
            title="Modern website",
            category="Design",
            classification=RequirementClassification.UNCLEAR,
            source_excerpt="modern website",
            explanation="Subjective aesthetic wording.",
            priority="MEDIUM",
        )
        req_missing = Requirement(
            analysis_id=analysis.id,
            title="Approved budget",
            category="Budget",
            classification=RequirementClassification.MISSING,
            source_excerpt=None,
            explanation="No budget figure was provided.",
            priority="HIGH",
        )
        db.add_all([req_confirmed, req_unclear, req_missing])
        await db.flush()

        brief = ProjectBrief(
            project_id=project.id,
            analysis_id=analysis.id,
            project_overview="Fitness studio website",
            timeline="To be confirmed",
        )
        db.add(brief)
        await db.flush()

        checklist_item = ChecklistItem(
            brief_id=brief.id,
            title="Homepage build",
            is_completed=False,
            is_confirmed=True,
        )
        db.add(checklist_item)

        q_date = ClientQuestion(
            analysis_id=analysis.id,
            question="What is the expected completion date?",
            reason="Timeline is currently unspecified.",
            priority="HIGH",
            related_requirement_id=req_unclear.id,
            is_resolved=False,
        )
        q_budget = ClientQuestion(
            analysis_id=analysis.id,
            question="What is the approved project budget?",
            reason="Budget is missing.",
            priority="HIGH",
            related_requirement_id=req_missing.id,
            is_resolved=False,
        )
        db.add_all([q_date, q_budget])
        await db.commit()

        return {
            "project_id": project.id,
            "brief_id": brief.id,
            "req_confirmed_id": req_confirmed.id,
            "req_unclear_id": req_unclear.id,
            "req_missing_id": req_missing.id,
            "q_date_id": q_date.id,
            "q_budget_id": q_budget.id,
        }


def test_clarification_end_to_end_and_security(clarify_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Owner Dev", "owner@brieflytics.io"
            )
            other_token, _ = await _register_and_login(
                client, "Other Dev", "other@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            other_headers = {"Authorization": f"Bearer {other_token}"}

            ids = await _seed_project_graph(clarify_env, owner_id)
            project_id = ids["project_id"]

            # 1. Create form as DRAFT first with auto-generated + custom SINGLE_CHOICE item
            create_resp = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Fitness Studio Clarifications",
                    "description": "Please answer the open scope questions.",
                    "publish_immediately": False,
                    "allow_multiple_submissions": False,
                    "custom_items": [
                        {
                            "prompt_text": "Preferred hosting option",
                            "field_type": "SINGLE_CHOICE",
                            "options_json": ["Vercel", "AWS", "Client Managed"],
                            "is_required": True,
                            "display_order": 10,
                        }
                    ],
                },
            )
            assert create_resp.status_code == 201, create_resp.text
            created = create_resp.json()
            share_token = created["share_token"]
            form_data = created["form"]
            form_id = form_data["id"]
            assert share_token
            assert "share_token_hash" not in str(created)
            assert form_data["status"] == ClarificationFormStatus.DRAFT.value

            # Non-owner cannot list or publish forms
            r_other_forms = await client.get(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=other_headers,
            )
            assert r_other_forms.status_code == 403

            r_other_publish = await client.post(
                f"/api/v1/clarification-forms/{form_id}/publish",
                headers=other_headers,
            )
            assert r_other_publish.status_code == 403

            # Draft form cannot be viewed publicly
            r_draft_public = await client.get(f"/api/v1/clarify/{share_token}")
            assert r_draft_public.status_code == 403

            # Publish form
            r_publish = await client.post(
                f"/api/v1/clarification-forms/{form_id}/publish",
                headers=owner_headers,
            )
            assert r_publish.status_code == 200
            assert r_publish.json()["status"] == ClarificationFormStatus.PUBLISHED.value

            # Invalid token -> 404
            r_bad_tok = await client.get("/api/v1/clarify/nonexistent-token-xyz")
            assert r_bad_tok.status_code == 404

            # Valid public retrieval -> sanitized view
            r_pub = await client.get(f"/api/v1/clarify/{share_token}")
            assert r_pub.status_code == 200, r_pub.text
            pub_json = r_pub.json()
            assert pub_json["project_name"] == "Fitness Studio Redesign"
            assert "owner_id" not in pub_json
            assert "share_token_hash" not in str(pub_json)
            assert len(pub_json["items"]) == 1  # custom_items provided, so explicit mode used
            choice_item_id = pub_json["items"][0]["id"]

            # Required field validation (missing answer)
            # Test with a second form that auto-generates from questions + requirements
            create_auto = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Auto Scope Clarification",
                    "publish_immediately": True,
                    "allow_multiple_submissions": False,
                },
            )
            assert create_auto.status_code == 201, create_auto.text
            auto_token = create_auto.json()["share_token"]
            auto_items = create_auto.json()["form"]["items"]
            field_types = {i["prompt_text"]: i["field_type"] for i in auto_items}
            assert field_types["What is the expected completion date?"] == ClarificationFieldType.DATE.value
            assert field_types["What is the approved project budget?"] == ClarificationFieldType.BUDGET.value

            # Missing required item -> 400
            r_missing_req = await client.post(
                f"/api/v1/clarify/{auto_token}/submit",
                json={
                    "respondent_name": "Client Alice",
                    "answers": [
                        {
                            "form_item_id": auto_items[0]["id"],
                            "response_text": "2027-03-15",
                        }
                    ],
                },
            )
            assert r_missing_req.status_code == 400

            # Invalid DATE format -> 400
            r_bad_date = await client.post(
                f"/api/v1/clarify/{auto_token}/submit",
                json={
                    "answers": [
                        {"form_item_id": auto_items[0]["id"], "response_text": "next month"},
                        {"form_item_id": auto_items[1]["id"], "response_text": "$8,000"},
                    ]
                },
            )
            assert r_bad_date.status_code == 400

            # Invalid BUDGET format -> 400
            r_bad_budget = await client.post(
                f"/api/v1/clarify/{auto_token}/submit",
                json={
                    "answers": [
                        {"form_item_id": auto_items[0]["id"], "response_text": "2027-03-15"},
                        {"form_item_id": auto_items[1]["id"], "response_text": "not sure yet"},
                    ]
                },
            )
            assert r_bad_budget.status_code == 400

            # Invalid SINGLE_CHOICE option -> 400
            r_bad_choice = await client.post(
                f"/api/v1/clarify/{share_token}/submit",
                json={
                    "answers": [
                        {"form_item_id": choice_item_id, "response_text": "Heroku"},
                    ]
                },
            )
            assert r_bad_choice.status_code == 400

            # Valid public submission on auto_token -> 201
            r_submit_ok = await client.post(
                f"/api/v1/clarify/{auto_token}/submit",
                json={
                    "respondent_name": "Client Alice",
                    "respondent_email": "alice@studio.example",
                    "answers": [
                        {"form_item_id": auto_items[0]["id"], "response_text": "2027-03-15"},
                        {"form_item_id": auto_items[1]["id"], "response_text": "$8,000"},
                    ],
                },
            )
            assert r_submit_ok.status_code == 201, r_submit_ok.text
            sub_resp = r_submit_ok.json()
            assert sub_resp["status"] == ClarificationSubmissionStatus.PENDING_REVIEW.value
            assert sub_resp["answer_count"] == 2

            # Duplicate submission when allow_multiple_submissions=False -> 409
            r_dup = await client.post(
                f"/api/v1/clarify/{auto_token}/submit",
                json={
                    "respondent_name": "Client Alice",
                    "answers": [
                        {"form_item_id": auto_items[0]["id"], "response_text": "2027-03-20"},
                        {"form_item_id": auto_items[1]["id"], "response_text": "$9,000"},
                    ],
                },
            )
            assert r_dup.status_code == 409

            # Verify no direct mutation of Requirement, ProjectBrief, ChecklistItem, ScopeVersion
            async with clarify_env() as db:
                req_m = (
                    await db.execute(
                        select(Requirement).where(Requirement.id == ids["req_missing_id"])
                    )
                ).scalar_one()
                assert req_m.classification == RequirementClassification.MISSING
                assert req_m.source_excerpt is None
                assert req_m.is_resolved is False

                brief_row = (
                    await db.execute(
                        select(ProjectBrief).where(ProjectBrief.id == ids["brief_id"])
                    )
                ).scalar_one()
                assert brief_row.timeline == "To be confirmed"

                sv_count = len(
                    (
                        await db.execute(
                            select(ScopeVersion).where(ScopeVersion.project_id == project_id)
                        )
                    )
                    .scalars()
                    .all()
                )
                assert sv_count == 0

            # Non-owner cannot list responses or audit logs
            assert (
                await client.get(
                    f"/api/v1/projects/{project_id}/clarification-responses",
                    headers=other_headers,
                )
            ).status_code == 403
            assert (
                await client.get(
                    f"/api/v1/projects/{project_id}/clarification-audit",
                    headers=other_headers,
                )
            ).status_code == 403

            # Owner lists responses
            r_list_resp = await client.get(
                f"/api/v1/projects/{project_id}/clarification-responses",
                headers=owner_headers,
            )
            assert r_list_resp.status_code == 200
            submissions = r_list_resp.json()
            assert len(submissions) == 1
            responses = submissions[0]["responses"]
            assert len(responses) == 2
            resp_id_1 = responses[0]["id"]
            resp_id_2 = responses[1]["id"]
            assert all(
                r["review_status"] == ClientResponseReviewStatus.PENDING_REVIEW.value
                for r in responses
            )

            # Non-owner cannot review
            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{resp_id_1}/review",
                    headers=other_headers,
                    json={"action": ClarificationAuditAction.APPROVED.value},
                )
            ).status_code == 403

            # Developer approves resp_id_1
            r_approve = await client.post(
                f"/api/v1/clarification-responses/{resp_id_1}/review",
                headers=owner_headers,
                json={
                    "action": ClarificationAuditAction.APPROVED.value,
                    "notes": "Target date is feasible.",
                },
            )
            assert r_approve.status_code == 200, r_approve.text
            assert (
                r_approve.json()["review_status"]
                == ClientResponseReviewStatus.APPROVED.value
            )

            # Idempotent repeat approval -> 200 and no duplicate audit log
            r_approve_again = await client.post(
                f"/api/v1/clarification-responses/{resp_id_1}/review",
                headers=owner_headers,
                json={"action": ClarificationAuditAction.APPROVED.value},
            )
            assert r_approve_again.status_code == 200

            # Overwriting finalized APPROVED with REJECTED -> 409
            r_overwrite = await client.post(
                f"/api/v1/clarification-responses/{resp_id_1}/review",
                headers=owner_headers,
                json={"action": ClarificationAuditAction.REJECTED.value},
            )
            assert r_overwrite.status_code == 409

            # Developer requests clarification then rejects resp_id_2
            r_req_clar = await client.post(
                f"/api/v1/clarification-responses/{resp_id_2}/review",
                headers=owner_headers,
                json={
                    "action": ClarificationAuditAction.REQUESTED_CLARIFICATION.value,
                    "notes": "Does this include hosting?",
                },
            )
            assert r_req_clar.status_code == 200
            assert (
                r_req_clar.json()["review_status"]
                == ClientResponseReviewStatus.NEEDS_CLARIFICATION.value
            )

            r_reject = await client.post(
                f"/api/v1/clarification-responses/{resp_id_2}/review",
                headers=owner_headers,
                json={
                    "action": ClarificationAuditAction.REJECTED.value,
                    "notes": "Below minimum viable budget.",
                },
            )
            assert r_reject.status_code == 200
            assert (
                r_reject.json()["review_status"]
                == ClientResponseReviewStatus.REJECTED.value
            )

            # Audit history contains 3 entries (1 approve + 1 request clarification + 1 reject)
            r_audit = await client.get(
                f"/api/v1/projects/{project_id}/clarification-audit",
                headers=owner_headers,
            )
            assert r_audit.status_code == 200
            audit_rows = r_audit.json()
            assert len(audit_rows) == 3

            # Phase 3 rule: even after approval, ProjectBrief / Requirement / ScopeVersion not mutated
            async with clarify_env() as db:
                brief_after = (
                    await db.execute(
                        select(ProjectBrief).where(ProjectBrief.id == ids["brief_id"])
                    )
                ).scalar_one()
                assert brief_after.timeline == "To be confirmed"

            # Existing alignment workflow regression check
            r_align = await client.post(
                f"/api/v1/projects/{project_id}/alignment",
                headers=owner_headers,
                json={"expires_in_days": 5, "revoke_existing": False},
            )
            assert r_align.status_code == 201, r_align.text
            align_tok = r_align.json()["share_token"]
            assert (
                await client.get(f"/api/v1/alignment/{align_tok}")
            ).status_code == 200

    asyncio.run(_run())


def test_expired_and_revoked_clarification_tokens(clarify_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Expiry Dev", "expiry@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            ids = await _seed_project_graph(clarify_env, owner_id)
            project_id = ids["project_id"]

            r_create = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={"title": "Expiry Test Form", "publish_immediately": True},
            )
            assert r_create.status_code == 201
            token = r_create.json()["share_token"]
            alignment_id = uuid.UUID(r_create.json()["form"]["alignment_id"])

            # Expire alignment
            async with clarify_env() as db:
                align = (
                    await db.execute(
                        select(ClientAlignment).where(ClientAlignment.id == alignment_id)
                    )
                ).scalar_one()
                align.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
                await db.commit()

            r_expired = await client.get(f"/api/v1/clarify/{token}")
            assert r_expired.status_code == 410

            # Restore expiry and mark revoked
            async with clarify_env() as db:
                align = (
                    await db.execute(
                        select(ClientAlignment).where(ClientAlignment.id == alignment_id)
                    )
                ).scalar_one()
                align.expires_at = datetime.now(timezone.utc) + timedelta(days=3)
                align.status = "revoked"
                await db.commit()

            r_revoked = await client.get(f"/api/v1/clarify/{token}")
            assert r_revoked.status_code == 403

    asyncio.run(_run())


def test_duplicate_hash_blocked_even_with_multiple_submissions(clarify_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Multi Dev", "multi@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            ids = await _seed_project_graph(clarify_env, owner_id)
            project_id = ids["project_id"]

            r_create = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Multi Sub Form",
                    "allow_multiple_submissions": True,
                    "custom_items": [
                        {
                            "prompt_text": "Additional notes",
                            "field_type": "SHORT_TEXT",
                            "is_required": True,
                        }
                    ],
                },
            )
            assert r_create.status_code == 201
            token = r_create.json()["share_token"]
            item_id = r_create.json()["form"]["items"][0]["id"]

            payload = {
                "respondent_email": "same@client.io",
                "answers": [{"form_item_id": item_id, "response_text": "Same answer"}],
            }
            assert (
                await client.post(f"/api/v1/clarify/{token}/submit", json=payload)
            ).status_code == 201
            assert (
                await client.post(f"/api/v1/clarify/{token}/submit", json=payload)
            ).status_code == 409

    asyncio.run(_run())
