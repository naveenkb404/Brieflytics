import re
from dataclasses import dataclass

from app.models.analysis import RequirementClassification
from app.schemas.analysis import (
    AmbiguityItemSchema,
    StructuredAnalysisPayload,
    SummaryCountsSchema,
)

VAGUE_EXPRESSION_RULES: list[tuple[str, str]] = [
    (
        r"\bas quickly as possible\b",
        "Expresses urgency without a concrete launch date, milestone schedule, or deadline.",
    ),
    (
        r"\basap\b",
        "Subjective urgency ('ASAP') requires an explicit calendar target date.",
    ),
    (
        r"\bquickly\b",
        "Subjective speed expectation ('quickly') does not define a measurable timeline.",
    ),
    (
        r"\bmodern\b",
        "Subjective aesthetic term ('modern') requires visual references, brand guidelines, or layout examples.",
    ),
    (
        r"\bsimple\b",
        "Subjective complexity term ('simple') needs clarification on exact features and user flows.",
    ),
    (
        r"\buser-friendly\b",
        "Broad usability goal ('user-friendly') requires specific UX, accessibility, or workflow criteria.",
    ),
    (
        r"\bprofessional\b",
        "Subjective quality term ('professional') does not define design tone or functional standards.",
    ),
    (
        r"\bhigh[- ]quality\b",
        "Subjective quality bar ('high quality') requires measurable acceptance criteria.",
    ),
]


@dataclass(frozen=True)
class EvidenceMatch:
    matched: bool
    verbatim_excerpt: str | None
    start_offset: int | None
    end_offset: int | None


def verify_source_excerpt(original_text: str, excerpt: str | None) -> EvidenceMatch:
    """
    Deterministically verify that an excerpt occurs in original_text.

    Returns the exact verbatim substring and character offsets when matched,
    or EvidenceMatch(matched=False, ...) if the quote is absent.
    """
    if not excerpt or not excerpt.strip() or not original_text:
        return EvidenceMatch(matched=False, verbatim_excerpt=None, start_offset=None, end_offset=None)

    cleaned = excerpt.strip().strip('"\'“”')
    if not cleaned:
        return EvidenceMatch(matched=False, verbatim_excerpt=None, start_offset=None, end_offset=None)

    # 1. Exact substring match
    idx = original_text.find(cleaned)
    if idx != -1:
        end = idx + len(cleaned)
        return EvidenceMatch(
            matched=True,
            verbatim_excerpt=original_text[idx:end],
            start_offset=idx,
            end_offset=end,
        )

    # 2. Case-insensitive & whitespace-normalized regex match mapped back to original offsets
    tokens = re.split(r"\s+", cleaned)
    pattern = r"\s+".join(re.escape(tok) for tok in tokens if tok)
    if pattern:
        match = re.search(pattern, original_text, flags=re.IGNORECASE)
        if match:
            return EvidenceMatch(
                matched=True,
                verbatim_excerpt=original_text[match.start() : match.end()],
                start_offset=match.start(),
                end_offset=match.end(),
            )

    return EvidenceMatch(matched=False, verbatim_excerpt=None, start_offset=None, end_offset=None)


def detect_vague_expressions(original_text: str) -> list[AmbiguityItemSchema]:
    """Scan original_text for vague expressions that require client clarification."""
    if not original_text:
        return []

    found: list[AmbiguityItemSchema] = []
    seen_phrases: set[str] = set()

    for pattern, reason in VAGUE_EXPRESSION_RULES:
        for match in re.finditer(pattern, original_text, flags=re.IGNORECASE):
            verbatim = original_text[match.start() : match.end()]
            key = verbatim.lower()
            if key in seen_phrases:
                continue
            seen_phrases.add(key)

            # Capture short surrounding phrase for context
            ctx_start = max(0, match.start() - 25)
            ctx_end = min(len(original_text), match.end() + 25)
            snippet = original_text[ctx_start:ctx_end].strip()

            found.append(
                AmbiguityItemSchema(
                    phrase=verbatim,
                    reason=reason,
                    source_excerpt=snippet,
                )
            )
    return found


def verify_and_sanitize_analysis(
    original_text: str, payload: StructuredAnalysisPayload
) -> StructuredAnalysisPayload:
    """
    Enforce Responsible AI and evidence-mapping rules on structured LLM output:
    - MISSING requirements must have source_excerpt = None.
    - CONFIRMED/UNCLEAR requirements must have verified excerpts present in original_text.
    - Unsupported/fabricated quotes are rejected; unverified CONFIRMED items are downgraded to UNCLEAR.
    - Deterministic vague expressions and accurate summary_counts are applied.
    """
    sanitized_reqs = []
    missing_titles: list[str] = []

    for req in payload.requirements:
        if req.classification == RequirementClassification.MISSING:
            req.source_excerpt = None
            if not req.explanation:
                req.explanation = "Information was not provided in the original request. To be confirmed."
            missing_titles.append(req.title)
            sanitized_reqs.append(req)
            continue

        evidence = verify_source_excerpt(original_text, req.source_excerpt)
        if evidence.matched:
            req.source_excerpt = evidence.verbatim_excerpt
        else:
            # Reject fabricated/unsupported evidence; never present unverified assumptions as CONFIRMED
            req.source_excerpt = None
            if req.classification == RequirementClassification.CONFIRMED:
                req.classification = RequirementClassification.UNCLEAR
                note = "Flagged for review: no exact supporting excerpt found in original request."
                req.explanation = f"{req.explanation} ({note})".strip() if req.explanation else note

        sanitized_reqs.append(req)

    # Merge deterministic ambiguities with LLM-detected ambiguities
    merged_ambiguities = list(payload.ambiguities)
    existing_keys = {a.phrase.strip().lower() for a in merged_ambiguities}
    for det in detect_vague_expressions(original_text):
        if det.phrase.strip().lower() not in existing_keys:
            merged_ambiguities.append(det)
            existing_keys.add(det.phrase.strip().lower())

    confirmed_count = sum(
        1 for r in sanitized_reqs if r.classification == RequirementClassification.CONFIRMED
    )
    unclear_count = sum(
        1 for r in sanitized_reqs if r.classification == RequirementClassification.UNCLEAR
    )
    missing_count = sum(
        1 for r in sanitized_reqs if r.classification == RequirementClassification.MISSING
    )

    merged_missing_info = payload.missing_information or missing_titles

    return StructuredAnalysisPayload(
        project_summary=payload.project_summary,
        requirements=sanitized_reqs,
        missing_information=merged_missing_info,
        ambiguities=merged_ambiguities,
        summary_counts=SummaryCountsSchema(
            confirmed=confirmed_count,
            unclear=unclear_count,
            missing=missing_count,
        ),
    )
