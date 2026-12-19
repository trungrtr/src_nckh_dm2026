"""Bước 5.5 — LLM Verification cho supports_skill_pipeline.

Sử dụng LLM (Gemini) để xác nhận xem skill ESCO đề xuất
có thực sự được học phần **bổ trợ** (support) hay không.

Phân biệt rõ:
- SUPPORTS: Học phần cung cấp nền tảng, kiến thức liên quan, hoặc
  kỹ năng phụ trợ giúp người học phát triển skill đó gián tiếp.
- TEACHES: Học phần dạy trực tiếp skill đó (không phải mục tiêu ở đây).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from ..models.candidate import ScoredCandidate

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

_VERIFICATION_PROMPT = """\
You are an evidence-based curriculum reviewer for the SUPPORTS relation only.

SUPPORTS means the supplied course content provides a defensible foundation,
prerequisite, or complementary capability for developing the ESCO skill indirectly.
This is not a candidate-generation task and is not a TEACHES decision:
- If the supplied content explicitly teaches the ESCO skill itself, it is not a
  SUPPORTS relation; return is_supported=false for this SUPPORTS track.
- Do not infer a relationship from the course title, subject stereotypes, common
  curricula, or general common sense.
- A true decision requires a specific, exact quote from the supplied course content
  that grounds the premise of the support relationship. The relationship may be
  indirect, but every premise must be supported by that quote.
- Reject generic or superficial associations and unsupported soft-skill claims.
- Prefer English evidence and English reasoning. Vietnamese may only cross-check
  meaning when English is present.

For every input skill URI, return exactly one result. Use an exact contiguous quote
copied from Course Content for every true decision. Return ONLY a JSON array with
this schema:
[
  {{
    "skill_uri": "...",
    "is_supported": true,
    "support_basis": "FOUNDATION",
    "evidence_quote": "exact quote from Course Content",
    "reasoning": "concise evidence-grounded explanation"
  }}
]

Allowed support_basis values: FOUNDATION, PREREQUISITE, COMPLEMENTARY.
For false decisions, include skill_uri, is_supported=false, and concise reasoning.

Course Title (context only; not evidence): {course_name}
Course Content:
{course_context}

Skills to evaluate:
{skills_list}

Output (JSON array only):"""


# ---------------------------------------------------------------------------
# Async batch verification
# ---------------------------------------------------------------------------

async def _verify_batch_async(
    client: Any,
    batch: list[ScoredCandidate],
    course_context: str,
    course_name: str,
) -> list[ScoredCandidate]:
    """Xác nhận 1 batch candidates bằng LLM."""

    skills_list_str = "\n\n".join(
        f"Skill URI: {c.skill_uri}\n"
        f"Label: {c.skill_label}\n"
        f"Description: {c.skill_description}\n"
        f"Skill Type: {c.skill_type}"
        for c in batch
    )
    verification_context = course_context[:6000]

    prompt = _VERIFICATION_PROMPT.format(
        course_name=course_name,
        course_context=verification_context,
        skills_list=skills_list_str,
    )

    try:
        results = await client.generate_json_async(prompt)
    except Exception as exc:
        logger.error("LLM support verification failed; refusing to accept candidates.")
        raise RuntimeError("LLM support verification request failed") from exc

    expected_uris = {candidate.skill_uri for candidate in batch}
    if not isinstance(results, list):
        raise ValueError("LLM support verification must return a JSON array")

    result_map: dict[str, dict[str, Any]] = {}
    for item in results:
        if not isinstance(item, dict):
            raise ValueError("LLM support verification entries must be objects")
        uri = item.get("skill_uri")
        if not isinstance(uri, str) or uri not in expected_uris:
            raise ValueError(f"LLM returned an unknown skill_uri: {uri!r}")
        if uri in result_map:
            raise ValueError(f"LLM returned duplicate results for {uri}")
        if not isinstance(item.get("is_supported"), bool):
            raise ValueError(f"LLM result for {uri} must include boolean is_supported")
        if not isinstance(item.get("reasoning"), str) or not item["reasoning"].strip():
            raise ValueError(f"LLM result for {uri} must include a non-empty reasoning")
        result_map[uri] = item

    missing_uris = expected_uris - result_map.keys()
    if missing_uris:
        raise ValueError(
            f"LLM omitted support verification results for: {sorted(missing_uris)}"
        )

    verified: list[ScoredCandidate] = []
    for cand in batch:
        res = result_map[cand.skill_uri]
        cand.llm_reasoning = res["reasoning"].strip()
        if not res["is_supported"]:
            logger.info(
                "  REJECTED by LLM: %s — %s",
                cand.skill_label,
                cand.llm_reasoning,
            )
            continue

        quote = res.get("evidence_quote")
        basis = res.get("support_basis")
        if (
            not isinstance(quote, str)
            or not quote.strip()
            or quote not in verification_context
        ):
            logger.warning(
                "  REJECTED by LLM: %s — missing exact evidence quote",
                cand.skill_label,
            )
            continue
        if basis not in {"FOUNDATION", "PREREQUISITE", "COMPLEMENTARY"}:
            logger.warning(
                "  REJECTED by LLM: %s — invalid support basis",
                cand.skill_label,
            )
            continue
        cand.llm_evidence_quote = quote
        verified.append(cand)

    return verified


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def verify_support_candidates(
    candidates: list[ScoredCandidate],
    course_context: str,
    course_name: str,
    llm_config: Any,
) -> list[ScoredCandidate]:
    """Xác nhận toàn bộ candidates bằng LLM (Async Batching).

    Args:
        candidates: Danh sách ScoredCandidate từ Bước 5.
        course_context: Course context text từ Bước 1.
        course_name: Tên học phần.
        llm_config: LLMConfig chứa model, temperature.

    Returns:
        Danh sách ScoredCandidate đã lọc (chỉ giữ is_supported=True).
    """
    if not candidates:
        return []

    logger.info(
        "Bước 5.5 (LLM Verification): Verifying %d candidates...",
        len(candidates),
    )

    from ..utils.async_llm import AsyncGeminiClient

    client = AsyncGeminiClient(
        model_name=getattr(llm_config, "model", "gemini-3.1-flash-lite"),
        temperature=getattr(llm_config, "temperature", 0.0),
    )

    # Batch: gộp tối đa 3 candidates/request
    batch_size = 3
    batches = [candidates[i:i + batch_size] for i in range(0, len(candidates), batch_size)]

    tasks = [
        _verify_batch_async(client, batch, course_context, course_name)
        for batch in batches
    ]
    batch_results = await asyncio.gather(*tasks)

    verified: list[ScoredCandidate] = []
    for batch_res in batch_results:
        verified.extend(batch_res)

    logger.info(
        "Bước 5.5 (LLM Verification): %d/%d candidates verified as SUPPORTED.",
        len(verified), len(candidates),
    )

    return verified
