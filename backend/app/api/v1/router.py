from fastapi import APIRouter

from app.api.v1.endpoints import (
    alignment,
    analysis,
    auth,
    briefs,
    checklist,
    clarification,
    intelligence,
    projects,
    questions,
    submissions,
)

api_router = APIRouter()


@api_router.get("", summary="API v1 root status")
async def api_v1_root() -> dict[str, str]:
    """Basic API v1 discovery endpoint."""
    return {
        "api": "v1",
        "service": "BriefReady API",
        "status": "ready",
    }


api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(submissions.router)
api_router.include_router(analysis.router)
api_router.include_router(briefs.router)
api_router.include_router(checklist.router)
api_router.include_router(questions.router)
api_router.include_router(alignment.router)
api_router.include_router(clarification.router)
api_router.include_router(intelligence.router)
