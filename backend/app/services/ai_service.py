import asyncio
import json
import logging
import re

import httpx
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.analysis import StructuredAnalysisPayload
from app.utils.evidence import verify_and_sanitize_analysis

logger = logging.getLogger(__name__)

TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}

SYSTEM_PROMPT = """You are a senior software requirements analyst for BriefReady.
Analyze the client's unstructured project request and extract structured requirements across:
Project type, Project objectives, Deliverables, Features, Technical constraints, Timeline, Budget, Responsibilities, Dependencies, and Acceptance criteria.

STRICT RULES:
1. Only extract information supported by the original request. Never invent deadlines, budgets, or deliverables.
2. Classification must be one of: CONFIRMED, UNCLEAR, MISSING.
   - CONFIRMED: Explicitly stated in the original request. Must include an exact verbatim quote in source_excerpt.
   - UNCLEAR: Mentioned in the request but vague or ambiguous (e.g., "modern", "simple", "user-friendly", "quickly", "ASAP", "professional", "high quality"). Must include an exact verbatim quote in source_excerpt and explain why clarification is needed.
   - MISSING: Important project information absent from the request. source_excerpt MUST be null. Explain what is missing.
3. Return ONLY valid JSON matching this exact structure:
{
  "project_summary": "string",
  "requirements": [
    {
      "title": "string",
      "description": "string",
      "category": "string",
      "classification": "CONFIRMED | UNCLEAR | MISSING",
      "source_excerpt": "string or null",
      "explanation": "string",
      "priority": "HIGH | MEDIUM | LOW"
    }
  ],
  "missing_information": ["string"],
  "ambiguities": [
    {
      "phrase": "string",
      "reason": "string",
      "source_excerpt": "string or null"
    }
  ],
  "summary_counts": {
    "confirmed": 0,
    "unclear": 0,
    "missing": 0
  }
}"""


class AIServiceError(Exception):
    """Raised when the AI provider fails, times out, or returns invalid structured output."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AIService:
    """Modular async LLM client with retry, timeout, and strict Pydantic output validation."""

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._external_client = http_client

    @staticmethod
    def _extract_json_text(raw_content: str) -> str:
        text = raw_content.strip()
        fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
        if fence_match:
            return fence_match.group(1).strip()
        return text

    async def _post_completion(self, original_request: str) -> str:
        if not settings.AI_API_KEY:
            raise AIServiceError(
                "AI service is not configured (missing AI_API_KEY).", status_code=503
            )

        endpoint = f"{settings.AI_API_BASE_URL.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.AI_API_KEY}",
            "Content-Type": "application/json",
        }
        body = {
            "model": settings.AI_MODEL,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": original_request},
            ],
        }

        max_attempts = max(1, settings.AI_MAX_RETRIES + 1)
        last_error: Exception | None = None

        async def _send_with_client(client: httpx.AsyncClient) -> str:
            nonlocal last_error
            for attempt in range(1, max_attempts + 1):
                try:
                    response = await client.post(
                        endpoint,
                        headers=headers,
                        json=body,
                        timeout=settings.AI_TIMEOUT_SECONDS,
                    )
                    if response.status_code in TRANSIENT_STATUS_CODES:
                        raise httpx.HTTPStatusError(
                            f"Transient AI API status {response.status_code}",
                            request=response.request,
                            response=response,
                        )
                    response.raise_for_status()
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
                except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
                    last_error = exc
                    is_transient = isinstance(
                        exc, (httpx.TimeoutException, httpx.ConnectError)
                    ) or (
                        isinstance(exc, httpx.HTTPStatusError)
                        and exc.response.status_code in TRANSIENT_STATUS_CODES
                    )
                    logger.warning(
                        "AI request attempt %d/%d failed (%s)",
                        attempt,
                        max_attempts,
                        type(exc).__name__,
                    )
                    if not is_transient or attempt == max_attempts:
                        break
                    await asyncio.sleep(0.25 * attempt)
                except (KeyError, IndexError, TypeError, ValueError) as exc:
                    logger.error("Malformed AI response envelope (%s)", type(exc).__name__)
                    raise AIServiceError(
                        "AI provider returned an unexpected response format."
                    ) from exc

            raise AIServiceError(
                "AI analysis service is temporarily unavailable. Please try again."
            ) from last_error

        if self._external_client is not None:
            return await _send_with_client(self._external_client)

        async with httpx.AsyncClient() as client:
            return await _send_with_client(client)

    async def extract_requirements(
        self, original_request: str
    ) -> StructuredAnalysisPayload:
        """Send request to LLM, validate JSON output, and enforce evidence rules."""
        raw_content = await self._post_completion(original_request)
        cleaned_json = self._extract_json_text(raw_content)

        try:
            parsed = json.loads(cleaned_json)
            validated = StructuredAnalysisPayload.model_validate(parsed)
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.error(
                "AI structured output validation failed (%s)", type(exc).__name__
            )
            raise AIServiceError(
                "AI response failed structured output validation."
            ) from exc

        return verify_and_sanitize_analysis(original_request, validated)
