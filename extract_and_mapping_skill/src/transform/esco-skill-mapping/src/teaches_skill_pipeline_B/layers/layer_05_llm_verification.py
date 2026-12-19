"""Layer 05 — LLM Verification (LLM-as-a-judge).

Sử dụng LLM để xác nhận lại các kỹ năng đã được xếp hạng cao (Tier PRIMARY/SECONDARY)
bằng cách đối chiếu trực tiếp giữa cấu trúc phân cấp môn học (Hierarchical Context:
Course Title, Course Type, CLOs, Modules) và mô tả năng lực ESCO.
Giúp loại bỏ False Positive do Reranker nhầm lẫn mà không làm đứt gãy Recall.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any

from .layer_04_reranking import TieredCandidate
from ..models.schemas import EvidenceUnit

logger = logging.getLogger(__name__)

_VERIFICATION_PROMPT = """You are an independent academic curriculum mapping reviewer.

Task: Evaluate whether a university academic course explicitly teaches or directly supports candidate ESCO competencies (skills and knowledge).

Course Hierarchy & Macro Context:
- Course Title: {course_title}
- Course Level: {course_type} (e.g. FOUNDATIONAL = foundational mathematics/research methodology, CORE = core IT computing discipline, SPECIALIZED = domain-specific specialization)
- Curriculum Structure (Learning Outcomes & Modules):
{macro_context_json}

Evaluation Rules:
1. Grounding & Evidence:
   - Judge each candidate using its specific linked evidence and the course's overall curriculum hierarchy.
   - Judge the semantic meaning and competency scope, not mere word overlap. The ESCO description defines the target competency.
2. Relation Criteria:
   - TEACHES_KNOWLEDGE: The course syllabus explicitly covers the theoretical concept, principles, methodology, or subject body through learning outcomes or dedicated instructional topics/modules.
   - TEACHES_SKILL: The course provides intended learner capability with practical application, exercises, lab work, development, or assessment of the skill. When a specialized course dedicates scheduled lessons and labs to the practical execution of a technology or method (e.g. writing test scripts, managing databases, building statistical models), that establishes valid teaching.
   - SUPPORTS_KNOWLEDGE / SUPPORTS_SKILL: The course provides foundational theory, prerequisite principles, practical tooling environment, or complementary capabilities that directly enable or underpin applying this competency.
3. Distinction & Strictness:
   - Distinguish skills (ability to perform actions) from knowledge (body of information).
   - Reject (is_taught = false) if the candidate is completely unrelated, commercial software not taught (e.g. Teradata when course teaches SQL Server), or an off-topic keyword coincidence.
   - Return null if evidence is too vague, ambiguous, or represents only an off-topic passing mention without instructional commitment.
4. Quoting:
   - For true only, cite the minimum relevant evidence_ids and provide a contiguous evidence quote (in original language or English) from one of the cited units that demonstrates instructional support.

Return exactly one object for every supplied candidate, with no extra keys:
[
  {{
    "skill_uri": "exact candidate URI",
    "is_taught": true / false / null,
    "evidence_ids": ["exact evidence_id values; empty unless true"],
    "evidence_quote": "contiguous quote from one cited unit; empty unless true",
    "reasoning": "brief candidate-specific justification explaining how the course structure and evidence support or mismatch the competency"
  }}
]

Candidates to evaluate:
{candidates_json}

Return only a valid JSON array."""


def _build_macro_context(evidence_units: list[EvidenceUnit], max_modules: int = 15) -> dict[str, list[str]]:
    clos = []
    objectives = []
    modules = []
    seen = set()

    for u in evidence_units:
        if u.is_boilerplate:
            continue
        text = (u.text or u.text_vi).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        if u.source_type == "CLO":
            clos.append(f"[{u.source_id}] {text}")
        elif u.source_type == "MUC_TIEU":
            objectives.append(f"[{u.source_id}] {text}")
        elif u.source_type == "BAI_HOC" and len(modules) < max_modules:
            modules.append(f"[{u.source_id}] {text}")

    macro: dict[str, list[str]] = {}
    if clos:
        macro["learning_outcomes"] = clos
    if objectives:
        macro["course_objectives"] = objectives
    if modules:
        macro["key_syllabus_modules"] = modules
    return macro


def _mark_for_review(candidate: TieredCandidate, reason: str, details: str = "") -> None:
    candidate.decision = "REVIEW"
    candidate.reject_reason = reason
    candidate.llm_reasoning = details or None


def _clean_str(s: str) -> str:
    return re.sub(r"[\s\W_]+", " ", s.lower()).strip()


async def _verify_batch_async(
    client: Any,
    batch: list[TieredCandidate],
    course_title: str,
    evidence_units: list[EvidenceUnit],
    course_type: str = "SPECIALIZED",
) -> list[TieredCandidate]:
    evidence_by_id: dict[str, list[EvidenceUnit]] = {}
    for unit in evidence_units:
        if not unit.is_boilerplate:
            evidence_by_id.setdefault(unit.evidence_id, []).append(unit)

    candidates = []
    for tiered_candidate in batch:
        candidate = tiered_candidate.candidate
        linked_evidence = [
            {
                "evidence_id": unit.evidence_id,
                "source_type": unit.source_type,
                "source_id": unit.source_id,
                "content_richness": unit.content_richness,
                "text": unit.text,
            }
            for evidence_id in candidate.evidence_ids
            for unit in evidence_by_id.get(evidence_id, [])
        ]
        is_primary = (tiered_candidate.tier == "PRIMARY")
        if candidate.concept_type == "knowledge":
            candidate_rel = "TEACHES_KNOWLEDGE" if is_primary else "SUPPORTS_KNOWLEDGE"
        else:
            candidate_rel = "TEACHES_SKILL" if is_primary else "SUPPORTS_SKILL"

        candidates.append(
            {
                "skill_uri": candidate.skill_uri,
                "label": candidate.skill_label,
                "concept_type": candidate.concept_type,
                "relation_type": candidate_rel,
                "description": candidate.skill_description,
                "linked_evidence": linked_evidence,
            }
        )

    macro_context = _build_macro_context(evidence_units)

    prompt = _VERIFICATION_PROMPT.format(
        course_title=course_title,
        course_type=course_type,
        macro_context_json=json.dumps(macro_context, ensure_ascii=False, indent=2),
        candidates_json=json.dumps(candidates, ensure_ascii=False, indent=2),
    )

    try:
        results = await client.generate_json_async(prompt)
    except Exception as e:
        logger.exception("LLM verification request failed for a batch of %d candidates", len(batch))
        raise RuntimeError("LLM verification request failed") from e

    if (
        not isinstance(results, list)
        or len(results) != len(batch)
        or any(
            not isinstance(item, dict)
            or set(item) != {
                "skill_uri",
                "is_taught",
                "evidence_ids",
                "evidence_quote",
                "reasoning",
            }
            for item in results
        )
    ):
        logger.warning("LLM verification returned an invalid response structure")
        for tc in batch:
            _mark_for_review(tc, "LLM_VERIFICATION_INVALID_RESPONSE")
        return batch

    results_by_uri: dict[str, list[dict[str, Any]]] = {}
    for item in results:
        if isinstance(item, dict) and isinstance(item.get("skill_uri"), str):
            results_by_uri.setdefault(item["skill_uri"], []).append(item)

    for tc in batch:
        matches = results_by_uri.get(tc.candidate.skill_uri, [])
        if len(matches) != 1:
            _mark_for_review(tc, "LLM_VERIFICATION_MISSING_OR_DUPLICATE_RESULT")
            continue

        result = matches[0]
        reasoning = result.get("reasoning", "")
        tc.llm_reasoning = reasoning if isinstance(reasoning, str) else ""
        is_taught = result.get("is_taught")

        if is_taught is False:
            tc.decision = "REJECT"
            tc.reject_reason = "LLM_VERIFICATION_FAILED"
            continue

        if is_taught is None:
            _mark_for_review(tc, "LLM_VERIFICATION_INSUFFICIENT_EVIDENCE", tc.llm_reasoning)
            continue

        cited_ids = result.get("evidence_ids")
        evidence_quote = result.get("evidence_quote")
        valid_citations = (
            isinstance(cited_ids, list)
            and bool(cited_ids)
            and all(isinstance(eid, str) and eid in evidence_by_id for eid in cited_ids)
        )

        quote_clean = _clean_str(evidence_quote) if isinstance(evidence_quote, str) else ""
        quote_is_supported = (
            valid_citations
            and len(quote_clean) >= 10
            and any(
                quote_clean in _clean_str(unit.text)
                or (hasattr(unit, "text_vi") and quote_clean in _clean_str(unit.text_vi))
                for eid in cited_ids
                for unit in evidence_by_id.get(eid, [])
            )
        )
        has_instructional_source = (
            valid_citations
            and any(
                unit.source_type in {"CLO", "MUC_TIEU", "BAI_HOC"}
                for eid in cited_ids
                for unit in evidence_by_id.get(eid, [])
            )
        )

        if (
            is_taught is True
            and quote_is_supported
            and has_instructional_source
            and isinstance(result.get("reasoning"), str)
            and bool(result["reasoning"].strip())
        ):
            tc.decision = "ACCEPT"
            tc.reject_reason = None
            continue

        _mark_for_review(
            tc,
            "LLM_VERIFICATION_UNSUPPORTED_OR_INVALID_EVIDENCE",
            tc.llm_reasoning,
        )

    return batch


class LLMVerificationLayer:
    """Xác nhận lại candidates bằng LLM (hỗ trợ Async Batching và Hierarchical Context)."""

    def __init__(self, config: Any):
        # Separate config for LLM Judge to avoid self-confirmation bias
        self._model = getattr(config, "judge_model", "gemini-3.1-flash-lite")
        self._temperature = getattr(config, "judge_temperature", 0.0)
        
        # Initialize async client
        from ..utils.async_llm import AsyncGeminiClient
        self._async_client = AsyncGeminiClient(model_name=self._model, temperature=self._temperature)

    def run(
        self,
        candidates: list[TieredCandidate],
        course_title: str,
        evidence_units: list[EvidenceUnit],
        course_type: str = "SPECIALIZED",
    ) -> list[TieredCandidate]:
        """Thực thi verification trên danh sách candidates (chỉ xử lý PRIMARY và SECONDARY)."""
        import asyncio
        logger.info(
            "Layer 05 (LLM Verification): Processing %d candidates for '%s' (%s) via Hierarchical Context",
            len(candidates),
            course_title,
            course_type,
        )
        
        if not candidates:
            return []

        # Chỉ lọc những candidates được ACCEPT (PRIMARY/SECONDARY)
        to_verify = [c for c in candidates if c.decision == "ACCEPT"]
        others = [c for c in candidates if c.decision != "ACCEPT"]

        if not to_verify:
            return candidates

        # Keep requests sequential to reduce rate-limit bursts and preserve ordering.
        batch_size = 3
        batches = [to_verify[i : i + batch_size] for i in range(0, len(to_verify), batch_size)]

        async def run_batches_sequentially():
            results = []
            for batch in batches:
                results.extend(
                    await _verify_batch_async(
                        self._async_client,
                        batch,
                        course_title,
                        evidence_units,
                        course_type=course_type,
                    )
                )
            return results

        verified_candidates = asyncio.run(run_batches_sequentially())

        logger.info("Layer 05 (LLM Verification): Verified %d candidates", len(verified_candidates))
        
        # Combine back
        final_list = verified_candidates + others
        return final_list
