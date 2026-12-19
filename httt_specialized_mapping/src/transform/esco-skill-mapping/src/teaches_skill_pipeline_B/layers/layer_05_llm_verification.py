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

VERIFICATION_PROMPT_VERSION = "binary-evidence-gated-v3"

_VERIFICATION_PROMPT = """You are an independent academic curriculum mapping reviewer.

Task: Evaluate whether a university academic course supports the exact candidate relation to an ESCO competency (skill or knowledge). The candidate relation_type determines what must be established.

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
   - TEACHES_KNOWLEDGE: The course intentionally teaches the target body of knowledge: its concepts, principles, methods, or subject matter.
   - TEACHES_SKILL: Students are taught and learn the target ability through instruction, practice, application, lab work, or assessment. Evidence must establish learning or practice of that skill, not just mention a related topic or tool.
   - SUPPORTS_KNOWLEDGE / SUPPORTS_SKILL: The course provides, supplements, or supports some part/aspect of the target competency. It need not teach the whole competency or make students independently proficient in it. Accept only when the evidence shows a concrete contribution that helps develop, understand, or apply an identifiable part of the target; mere topical similarity, a shared word, or a loose prerequisite is insufficient.
   - Do not upgrade SUPPORTS to TEACHES: partial contribution is enough only for SUPPORTS, while TEACHES requires evidence the target knowledge is taught or the target skill is learned/practiced.
3. Exact scope match (precision-first):
   - Compare meaning and competency scope, not exact vocabulary. ESCO's label does not need to appear verbatim: a genuine synonym or different wording can establish a match when the cited evidence has the same meaning. A coincidental shared word or approximate synonym with a different meaning is not evidence.
   - For TEACHES, interpret the ESCO description as the full target scope: evidence must establish the target's central action and object at the same level of specificity.
   - For SUPPORTS, the evidence may establish a meaningful part/aspect of that scope, but explain exactly which part is supported and how it contributes to the target. Do not treat general relevance as support.
   - Do not stretch a narrow task into a broader competency or infer a skill because it is a "core component" of, "aligned with", or commonly used by another skill.
   - Writing a research report is not publishing academic research; publishing requires evidence of preparing/submitting work to a publication venue or engaging with publisher/peer review.
   - Collecting, processing, or analyzing class/research data is not research-data management; require evidence of stewardship such as organizing, documenting, storing, preserving, sharing, or governing research data.
   - Using an ERP's database feature is not teaching database management systems; require direct instruction in the DBMS itself, not just application of a system that contains a database.
   - Database backup/recovery is not implementing an ICT recovery system. A quiz or course assessment is not managing system testing. Software security testing is not network/ICT security testing unless that specific target is taught.
   - A narrow metric, lifecycle mention, tool use, or application example does not establish a broader ESCO knowledge area unless the evidence covers that broader scope.
4. Binary decision and strictness:
   - Distinguish skills (ability to perform actions) from knowledge (body of information).
   - Return true only when the supplied evidence explicitly establishes the stated relation_type. For SUPPORTS, this means a concrete partial contribution; for TEACHES, it means the target is taught/learned as defined above.
   - Return false only when the evidence clearly establishes a mismatch, such as a different named technology, an unrelated competency, or a keyword coincidence with no instructional link.
   - Absence of a keyword, a broad topic, a title-only mention, or incomplete context is not proof of a mismatch.
   - The decision field has exactly two values: true or false. Never return null or another value.
5. Quoting:
   - For TEACHES true, cite at least one CLO or MUC_TIEU that establishes teaching/learning of the target; a BAI_HOC module alone is insufficient.
   - For SUPPORTS true, cite at least one relevant CLO, MUC_TIEU, or BAI_HOC that establishes the concrete partial contribution. Explain the supported aspect; a module can be sufficient for SUPPORTS even when it would not prove the full skill is taught.
   - For a decisive false, cite the minimum relevant evidence_ids and provide a contiguous exact quote from one cited instructional unit (CLO, MUC_TIEU, or BAI_HOC) that establishes the mismatch.
   - If the context is insufficient to make either decision, return false with empty evidence_ids and evidence_quote, and state briefly in reasoning that the evidence is insufficient. The pipeline will abstain from assigning a mapping_result in this case; it is not a negative mapping.
   - Never invent or paraphrase a quote. Use the original language or English text exactly as supplied.

Return exactly one object for every supplied candidate, with no extra keys:
[
  {{
    "skill_uri": "exact candidate URI",
    "is_taught": true / false (true means the candidate relation_type is supported; for SUPPORTS this is partial support, not a claim that the full competency is taught),
    "evidence_ids": ["exact evidence_id values; empty only when context is insufficient"],
    "evidence_quote": "contiguous exact quote from one cited unit; empty only when context is insufficient",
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
    return re.sub(r"\s+", " ", s).strip()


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

        if not isinstance(is_taught, bool):
            _mark_for_review(tc, "LLM_VERIFICATION_NON_BINARY_DECISION", tc.llm_reasoning)
            continue

        cited_ids = result.get("evidence_ids")
        evidence_quote = result.get("evidence_quote")
        tc.llm_evidence_ids = (
            [eid for eid in cited_ids if isinstance(eid, str)]
            if isinstance(cited_ids, list)
            else []
        )
        tc.llm_evidence_quote = (
            evidence_quote if isinstance(evidence_quote, str) else None
        )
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
        has_learning_outcome_source = (
            valid_citations
            and any(
                unit.source_type in {"CLO", "MUC_TIEU"}
                for eid in cited_ids
                for unit in evidence_by_id.get(eid, [])
            )
        )

        has_reasoning = isinstance(result.get("reasoning"), str) and bool(
            result["reasoning"].strip()
        )
        requires_learning_outcome = tc.tier == "PRIMARY"
        if (
            is_taught
            and quote_is_supported
            and (
                has_learning_outcome_source
                if requires_learning_outcome
                else has_instructional_source
            )
            and has_reasoning
        ):
            tc.decision = "ACCEPT"
            tc.reject_reason = None
            continue

        if not is_taught and quote_is_supported and has_instructional_source and has_reasoning:
            tc.decision = "REJECT"
            tc.reject_reason = "LLM_VERIFICATION_CLEAR_MISMATCH"
            continue

        _mark_for_review(
            tc,
            "LLM_VERIFICATION_INSUFFICIENT_OR_INVALID_EVIDENCE",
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
