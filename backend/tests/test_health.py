import asyncio

import httpx

from app.main import app


async def _get(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get(path)


def test_health_check() -> None:
    response = asyncio.run(_get("/health"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["service"] == "BriefReady API"


def test_api_v1_root() -> None:
    response = asyncio.run(_get("/api/v1"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["api"] == "v1"
    assert payload["status"] == "ready"
