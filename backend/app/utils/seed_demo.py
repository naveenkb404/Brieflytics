"""Idempotent Judge Demo account and sample project provisioning utility.

Usage (from backend/ directory):
    python -m app.utils.seed_demo
"""

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401
from app.core.config import settings
from app.core.security import hash_password
from app.database.session import AsyncSessionLocal, close_db_connections
from app.models.alignment import ScopeVersion
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.project import Project
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.models.user import User

logger = logging.getLogger(__name__)

DEMO_PROJECT_NAME = "Fitness Studio Website (Judge Demo)"

DEMO_REQUEST_TEXT = (
    "Build a modern website for our fitness studio. We need a homepage, membership plans, "
    "trainer profiles and a contact page. The website should be mobile-friendly. "
    "We will provide the logo, but we need help with the website content. "
    "We want it completed as quickly as possible."
)


async def provision_judge_demo(db: AsyncSession) -> dict[str, object]:
    """
    Idempotently provision the Judge Demo user and one realistic sample project.

    Reads DEMO_USER_EMAIL and DEMO_USER_PASSWORD from backend settings.
    Never creates duplicate users/projects or modifies other users' data.
    """
    demo_email = settings.DEMO_USER_EMAIL.strip().lower()
    demo_password = settings.DEMO_USER_PASSWORD

    if not demo_email or "@" not in demo_email or "." not in demo_email.split("@")[-1]:
        raise RuntimeError(
            "DEMO_USER_EMAIL must be a valid email address in backend environment variables."
        )
    if (
        not demo_password
        or not demo_password.strip()
        or len(demo_password) < 8
        or demo_password == "replace-with-provisioned-demo-password"
    ):
        raise RuntimeError(
            "DEMO_USER_PASSWORD must be configured with at least 8 characters in backend environment variables."
        )

    user_created = False
    project_created = False

    try:
        user = (
            await db.execute(select(User).where(User.email == demo_email))
        ).scalar_one_or_none()

        if user is None:
            user = User(
                name="Judge Demo",
                email=demo_email,
                hashed_password=hash_password(demo_password),
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_created = True

        existing_project = (
            await db.execute(
                select(Project).where(
                    Project.owner_id == user.id,
                    Project.project_name == DEMO_PROJECT_NAME,
                )
            )
        ).scalar_one_or_none()

        if existing_project is not None:
            await db.commit()
            return {
                "user_created": user_created,
                "project_created": False,
                "user_id": str(user.id),
                "project_id": str(existing_project.id),
            }

        project = Project(
            owner_id=user.id,
            project_name=DEMO_PROJECT_NAME,
            description=(
                "Preconfigured sample project demonstrating BriefReady requirement extraction, "
                "evidence mapping, and structured brief generation."
            ),
            status="active",
        )
        db.add(project)
        await db.flush()
        project_created = True

        submission = ContentSubmission(
            project_id=project.id,
            original_request=DEMO_REQUEST_TEXT,
            character_count=len(DEMO_REQUEST_TEXT),
            analysis_status="COMPLETED",
        )
        db.add(submission)
        await db.flush()

        analysis = AnalysisResult(
            submission_id=submission.id,
            total_requirements=15,
            confirmed_count=7,
            unclear_count=3,
            missing_count=5,
            analysis_summary=(
                "Mobile-friendly website for a fitness studio with homepage, membership plans, "
                "trainer profiles, contact page, and client-provided logo. Timeline, budget, "
                "content ownership, hosting, revisions, and approval criteria remain To be confirmed."
            ),
        )
        db.add(analysis)
        await db.flush()

        requirements_data = [
            # 7 CONFIRMED
            ("Website development", "Core Scope", RequirementClassification.CONFIRMED, "Build a modern website for our fitness studio.", "Client explicitly requested a new website for their fitness studio.", "high"),
            ("Homepage", "Pages", RequirementClassification.CONFIRMED, "We need a homepage,", "Homepage is explicitly listed as a required page.", "high"),
            ("Membership plans", "Pages", RequirementClassification.CONFIRMED, "membership plans,", "Membership plans page or section is explicitly requested.", "high"),
            ("Trainer profiles", "Pages", RequirementClassification.CONFIRMED, "trainer profiles", "Trainer profiles page or section is explicitly requested.", "high"),
            ("Contact page", "Pages", RequirementClassification.CONFIRMED, "and a contact page.", "Contact page is explicitly listed in the required pages.", "high"),
            ("Mobile-friendly requirement", "Technical Constraints", RequirementClassification.CONFIRMED, "The website should be mobile-friendly.", "Responsive mobile support is explicitly stated.", "high"),
            ("Client provides logo", "Responsibilities", RequirementClassification.CONFIRMED, "We will provide the logo,", "Client confirmed they will supply the studio logo.", "medium"),
            # 3 UNCLEAR
            ('"Modern website"', "Design Direction", RequirementClassification.UNCLEAR, "Build a modern website for our fitness studio.", "Visual style, layout references, and brand guidelines are not defined. To be confirmed.", "low"),
            ('"As quickly as possible"', "Timeline", RequirementClassification.UNCLEAR, "We want it completed as quickly as possible.", "Urgency is expressed without a concrete launch date or milestone schedule. To be confirmed.", "high"),
            ('"Help with website content"', "Responsibilities", RequirementClassification.UNCLEAR, "but we need help with the website content.", "Unclear whether the team will write full copy or edit client drafts. To be confirmed.", "high"),
            # 5 MISSING (source_excerpt MUST be None)
            ("Exact deadline", "Timeline", RequirementClassification.MISSING, None, "No target launch date or milestone schedule was provided. To be confirmed.", "high"),
            ("Budget", "Budget", RequirementClassification.MISSING, None, "No budget range or cost ceiling was mentioned in the request. To be confirmed.", "high"),
            ("Hosting responsibility", "Technical Constraints", RequirementClassification.MISSING, None, "Domain and web hosting ownership was not specified. To be confirmed.", "medium"),
            ("Number of revisions", "Acceptance Criteria", RequirementClassification.MISSING, None, "No limit on design or content revision rounds was defined. To be confirmed.", "medium"),
            ("Final approval criteria", "Acceptance Criteria", RequirementClassification.MISSING, None, "Sign-off stakeholders and launch acceptance criteria were not provided. To be confirmed.", "medium"),
        ]

        req_by_title: dict[str, Requirement] = {}
        for title, category, classification, excerpt, explanation, priority in requirements_data:
            req = Requirement(
                analysis_id=analysis.id,
                title=title,
                description=explanation,
                category=category,
                classification=classification,
                source_excerpt=excerpt,
                explanation=explanation,
                priority=priority,
                is_resolved=False,
            )
            db.add(req)
            req_by_title[title] = req

        await db.flush()

        brief = ProjectBrief(
            project_id=project.id,
            analysis_id=analysis.id,
            project_overview=(
                "Design and build a mobile-friendly website for a fitness studio, covering "
                "Homepage, Membership Plans, Trainer Profiles, and Contact pages with a client-provided logo."
            ),
            objectives=(
                "- Establish an online presence for the fitness studio\n"
                "- Present membership plans and trainer profiles clearly\n"
                "- Provide a mobile-friendly contact page for prospective members"
            ),
            deliverables=(
                "- Website development\n"
                "- Homepage\n"
                "- Membership plans\n"
                "- Trainer profiles\n"
                "- Contact page\n"
                "- Mobile-friendly responsive layout\n"
                "- Integration of client-provided logo"
            ),
            technical_constraints=(
                "- Mobile-friendly responsive support confirmed.\n"
                "- Hosting provider and technical stack preferences: To be confirmed."
            ),
            responsibilities=(
                "- Logo: Client will provide the studio logo.\n"
                "- Website content & copywriting: To be confirmed."
            ),
            timeline=(
                "- Client requested completion 'as quickly as possible'.\n"
                "- Exact target launch date and milestones: To be confirmed."
            ),
            scope_boundaries=(
                "Included (Confirmed): Homepage, Membership plans, Trainer profiles, Contact page, mobile-friendly layout.\n"
                "Unresolved / Excluded: Budget, revision limits, hosting management, and additional integrations (To be confirmed)."
            ),
            definition_of_done=(
                "- All confirmed pages implemented and mobile-friendly.\n"
                "- Client-provided logo integrated.\n"
                "- Final approval criteria and sign-off stakeholders: To be confirmed."
            ),
            unresolved_decisions=(
                "- Visual style for 'modern website': To be confirmed\n"
                "- Exact launch deadline: To be confirmed\n"
                "- Approved project budget: To be confirmed\n"
                "- Website content responsibility: To be confirmed\n"
                "- Hosting responsibility: To be confirmed\n"
                "- Number of revisions: To be confirmed\n"
                "- Final approval criteria: To be confirmed"
            ),
        )
        db.add(brief)
        await db.flush()

        checklist_entries = [
            ("Website development setup & architecture", True, False),
            ("Homepage design & implementation", True, False),
            ("Membership plans page / section", True, False),
            ("Trainer profiles page / section", True, False),
            ("Contact page", True, False),
            ("Mobile-friendly responsive optimization", True, False),
            ("Client-provided logo integration", True, False),
            ("Website content & copywriting — To be confirmed", False, False),
            ("Hosting & domain configuration — To be confirmed", False, False),
        ]
        for title, is_confirmed, is_completed in checklist_entries:
            db.add(
                ChecklistItem(
                    brief_id=brief.id,
                    title=title,
                    description="Derived from Fitness Studio sample request.",
                    is_confirmed=is_confirmed,
                    is_completed=is_completed,
                )
            )

        questions_entries = [
            ("What is the expected project completion date?", "Prevents unrealistic scheduling around a concrete launch date.", "HIGH", "Exact deadline"),
            ("What is the approved project budget?", "Determines appropriate design complexity and content scope.", "HIGH", "Budget"),
            ("Who will provide the website content?", "Clarifies copywriting vs. editing responsibilities.", "HIGH", '"Help with website content"'),
            ("Which hosting provider should be used?", "Establishes deployment and domain ownership.", "MEDIUM", "Hosting responsibility"),
            ("How many revision rounds are expected?", "Sets clear boundaries on design and copy iteration cycles.", "MEDIUM", "Number of revisions"),
            ("Who will approve the final website?", "Identifies final sign-off stakeholders before launch.", "MEDIUM", "Final approval criteria"),
            ("Are there preferred design references?", "Aligns on what 'modern website' means visually.", "LOW", '"Modern website"'),
            ("Are there additional integrations planned?", "Surfaces hidden technical scope such as booking or payments early.", "LOW", None),
        ]
        for q_text, reason, prio, req_key in questions_entries:
            related = req_by_title.get(req_key) if req_key else None
            db.add(
                ClientQuestion(
                    analysis_id=analysis.id,
                    question=q_text,
                    reason=reason,
                    priority=prio,
                    related_requirement_id=related.id if related else None,
                    is_resolved=False,
                )
            )

        db.add(
            ScopeVersion(
                project_id=project.id,
                brief_id=brief.id,
                version_number=1,
                version_snapshot={
                    "project_overview": brief.project_overview,
                    "confirmed_deliverables": [
                        "Website development",
                        "Homepage",
                        "Membership plans",
                        "Trainer profiles",
                        "Contact page",
                        "Mobile-friendly requirement",
                        "Client provides logo",
                    ],
                    "unresolved_decisions": ["Exact deadline", "Budget", "Hosting responsibility", "Number of revisions", "Final approval criteria"],
                },
            )
        )

        await db.commit()
        return {
            "user_created": user_created,
            "project_created": project_created,
            "user_id": str(user.id),
            "project_id": str(project.id),
        }
    except Exception:
        await db.rollback()
        raise


async def _cli_main() -> None:
    try:
        async with AsyncSessionLocal() as db:
            result = await provision_judge_demo(db)
            print("Judge Demo provisioning completed:", result)
    finally:
        await close_db_connections()


if __name__ == "__main__":
    asyncio.run(_cli_main())
