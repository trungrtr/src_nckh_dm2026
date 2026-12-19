import asyncio
import json
import sys
from types import SimpleNamespace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from teaches_skill_pipeline_B.layers.layer_04_reranking import TieredCandidate
from teaches_skill_pipeline_B.layers.layer_06_to_10 import PostProcessingLayer
from teaches_skill_pipeline_B.layers.layer_05_llm_verification import _verify_batch_async
from teaches_skill_pipeline_B.models.schemas import (
    EvidenceUnit,
    FusedCandidate,
    SkillTeacherRecord,
)


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.prompt = None

    async def generate_json_async(self, prompt):
        if self.error:
            raise self.error
        self.prompt = prompt
        return self.response


def make_candidate(uri="https://esco.test/skill/1"):
    candidate = FusedCandidate(
        skill_uri=uri,
        skill_label="Prototyping development",
        skill_description="Develop prototypes.",
        concept_type="skill",
        evidence_ids=["TEST_CLO_L1"],
    )
    return TieredCandidate(
        candidate=candidate,
        tier="PRIMARY",
        confidence_level="HIGH",
        decision="ACCEPT",
    )


def run_verification(client, candidate, evidence=None):
    evidence = evidence or [
        EvidenceUnit(
            evidence_id="TEST_CLO_L1",
            course_code="TEST101",
            source_type="CLO",
            source_id="L1",
            text="Course content covers interface prototyping.",
        )
    ]
    return asyncio.run(
        _verify_batch_async(
            client,
            [candidate],
            "Software Engineering",
            evidence,
        )
    )[0]


def test_semantic_decision_accepts_with_exact_supporting_quote():
    candidate = make_candidate()
    client = FakeClient(
        [
            {
                "skill_uri": candidate.candidate.skill_uri,
                "is_taught": True,
                "evidence_ids": ["TEST_CLO_L1"],
                "evidence_quote": "covers interface prototyping",
                "reasoning": "The outcome explicitly supports interface prototyping.",
            }
        ]
    )
    result = run_verification(
        client,
        candidate,
    )

    assert result.decision == "ACCEPT"
    assert result.reject_reason is None
    assert result.llm_evidence_ids == ["TEST_CLO_L1"]
    assert result.llm_evidence_quote == "covers interface prototyping"
    assert "Software Engineering" in client.prompt
    assert '"relation_type": "TEACHES_SKILL"' in client.prompt
    assert '"is_taught": true / false' in client.prompt
    assert "Never return null" in client.prompt


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        [{"skill_uri": "https://esco.test/skill/1", "is_taught": True}],
        [
            {
                "skill_uri": "https://esco.test/skill/1",
                "is_taught": True,
                "evidence_ids": ["TEST_CLO_L1"],
                "evidence_quote": "The course teaches prototypes",
            }
        ],
        [
            {
                "skill_uri": "https://esco.test/skill/1",
                "is_taught": "yes",
                "evidence_ids": ["TEST_CLO_L1"],
                "evidence_quote": "interface prototyping",
            }
        ],
    ],
)
def test_uncertain_or_unsupported_response_is_rejected(response):
    result = run_verification(FakeClient(response), make_candidate())

    assert result.decision == "REJECT"
    assert result.reject_reason.startswith("LLM_VERIFICATION_")


def test_explicit_negative_decision_is_rejected():
    candidate = make_candidate()
    result = run_verification(
        FakeClient(
            [
                {
                    "skill_uri": candidate.candidate.skill_uri,
                    "is_taught": False,
                    "evidence_ids": ["TEST_CLO_L1"],
                    "evidence_quote": "Students study database security, not software prototyping.",
                    "reasoning": "The syllabus explicitly covers a different competency.",
                }
            ]
        ),
        candidate,
        [
            EvidenceUnit(
                evidence_id="TEST_CLO_L1",
                course_code="TEST101",
                source_type="CLO",
                source_id="L1",
                text="Students study database security, not software prototyping.",
            )
        ],
    )

    assert result.decision == "REJECT"
    assert result.reject_reason == "LLM_VERIFICATION_CLEAR_MISMATCH"


def test_negative_without_decisive_evidence_is_rejected_as_zero():
    candidate = make_candidate()
    result = run_verification(
        FakeClient(
            [
                {
                    "skill_uri": candidate.candidate.skill_uri,
                    "is_taught": False,
                    "evidence_ids": [],
                    "evidence_quote": "",
                    "reasoning": "The supplied evidence is insufficient to decide.",
                }
            ]
        ),
        candidate,
    )

    assert result.decision == "REJECT"
    assert result.reject_reason == "LLM_VERIFICATION_INSUFFICIENT_OR_INVALID_EVIDENCE"


def test_duplicate_judge_results_are_rejected():
    candidate = make_candidate()
    other_candidate = make_candidate("https://esco.test/skill/2")
    item = {
        "skill_uri": candidate.candidate.skill_uri,
        "is_taught": True,
        "evidence_ids": ["TEST_CLO_L1"],
        "evidence_quote": "interface prototyping",
        "reasoning": "The outcome explicitly supports the skill.",
    }
    results = asyncio.run(
        _verify_batch_async(
            FakeClient([item, item]),
            [candidate, other_candidate],
            "Software Engineering",
            [
                EvidenceUnit(
                    evidence_id="TEST_CLO_L1",
                    course_code="TEST101",
                    source_type="CLO",
                    source_id="L1",
                    text="Course content covers interface prototyping.",
                )
            ],
        )
    )

    assert [result.decision for result in results] == ["REJECT", "REJECT"]
    assert all(
        result.reject_reason == "LLM_VERIFICATION_MISSING_OR_DUPLICATE_RESULT"
        for result in results
    )


def test_course_description_alone_cannot_support_acceptance():
    candidate = make_candidate()
    evidence = [
        EvidenceUnit(
            evidence_id="TEST_MOTA",
            course_code="TEST101",
            source_type="MO_TA",
            source_id="M",
            text="Course content covers interface prototyping.",
        )
    ]
    candidate.candidate.evidence_ids = ["TEST_MOTA"]
    result = run_verification(
        FakeClient(
            [
                {
                    "skill_uri": candidate.candidate.skill_uri,
                    "is_taught": True,
                    "evidence_ids": ["TEST_MOTA"],
                    "evidence_quote": "interface prototyping",
                }
            ]
        ),
        candidate,
        evidence,
    )

    assert result.decision == "REJECT"


def test_lesson_module_alone_cannot_support_positive_decision():
    candidate = make_candidate()
    evidence = [
        EvidenceUnit(
            evidence_id="TEST_BAIHOC_L1",
            course_code="TEST101",
            source_type="BAI_HOC",
            source_id="L1",
            text="Course content covers interface prototyping.",
        )
    ]
    candidate.candidate.evidence_ids = ["TEST_BAIHOC_L1"]
    result = run_verification(
        FakeClient(
            [
                {
                    "skill_uri": candidate.candidate.skill_uri,
                    "is_taught": True,
                    "evidence_ids": ["TEST_BAIHOC_L1"],
                    "evidence_quote": "covers interface prototyping",
                    "reasoning": "The module covers the target skill.",
                }
            ]
        ),
        candidate,
        evidence,
    )

    assert result.decision == "REJECT"
    assert result.reject_reason == "LLM_VERIFICATION_INSUFFICIENT_OR_INVALID_EVIDENCE"


def test_supports_accepts_cited_partial_contribution_from_lesson_module():
    candidate = make_candidate()
    candidate.tier = "SECONDARY"
    candidate.candidate.evidence_ids = ["TEST_BAIHOC_L1"]
    evidence = [
        EvidenceUnit(
            evidence_id="TEST_BAIHOC_L1",
            course_code="TEST101",
            source_type="BAI_HOC",
            source_id="L1",
            text="Students use a database to store and retrieve project records.",
        )
    ]
    client = FakeClient(
        [
            {
                "skill_uri": candidate.candidate.skill_uri,
                "is_taught": True,
                "evidence_ids": ["TEST_BAIHOC_L1"],
                "evidence_quote": "use a database to store and retrieve project records",
                "reasoning": (
                    "This lesson supports part of the target by providing practice "
                    "with database storage and retrieval, without teaching the full competency."
                ),
            }
        ]
    )

    result = run_verification(client, candidate, evidence)

    assert result.decision == "ACCEPT"
    assert '"relation_type": "SUPPORTS_SKILL"' in client.prompt
    assert "partial contribution" in client.prompt


def test_quote_must_come_from_cited_candidate_evidence():
    candidate = make_candidate()
    evidence = [
        EvidenceUnit(
            evidence_id="TEST_CLO_L1",
            course_code="TEST101",
            source_type="CLO",
            source_id="L1",
            text="Course content covers interface prototyping.",
        ),
        EvidenceUnit(
            evidence_id="TEST_CLO_L2",
            course_code="TEST101",
            source_type="CLO",
            source_id="L2",
            text="Students study database security.",
        ),
    ]
    result = run_verification(
        FakeClient(
            [
                {
                    "skill_uri": candidate.candidate.skill_uri,
                    "is_taught": True,
                    "evidence_ids": ["TEST_CLO_L2"],
                    "evidence_quote": "interface prototyping",
                }
            ]
        ),
        candidate,
        evidence,
    )

    assert result.decision == "REJECT"


def test_quote_must_match_exact_case_and_contiguous_text():
    candidate = make_candidate()
    result = run_verification(
        FakeClient(
            [
                {
                    "skill_uri": candidate.candidate.skill_uri,
                    "is_taught": True,
                    "evidence_ids": ["TEST_CLO_L1"],
                    "evidence_quote": "COVERS INTERFACE PROTOTYPING",
                    "reasoning": "The outcome explicitly supports the skill.",
                }
            ]
        ),
        candidate,
    )

    assert result.decision == "REJECT"


def test_extra_judge_output_fields_fail_closed_to_reject():
    candidate = make_candidate()
    result = run_verification(
        FakeClient(
            [
                {
                    "skill_uri": candidate.candidate.skill_uri,
                    "is_taught": True,
                    "evidence_ids": ["TEST_CLO_L1"],
                    "evidence_quote": "covers interface prototyping",
                    "reasoning": "The outcome explicitly supports the skill.",
                    "confidence": 1.0,
                }
            ]
        ),
        candidate,
    )

    assert result.decision == "REJECT"
    assert result.reject_reason == "LLM_VERIFICATION_INVALID_RESPONSE"


def test_judge_request_errors_are_propagated():
    with pytest.raises(RuntimeError, match="LLM verification request failed"):
        run_verification(FakeClient(error=OSError("service unavailable")), make_candidate())


def test_insufficient_evidence_rejection_is_exported_as_zero_in_summary(tmp_path):
    candidate = make_candidate()
    candidate.decision = "REJECT"
    candidate.reject_reason = "LLM_VERIFICATION_INSUFFICIENT_OR_INVALID_EVIDENCE"
    candidate.llm_evidence_ids = ["TEST_CLO_L1"]
    candidate.llm_evidence_quote = "supports the mapped skill"
    config = SimpleNamespace(
        output=SimpleNamespace(output_dir=str(tmp_path)),
        retrieval=SimpleNamespace(faiss_metadata_path=str(tmp_path / "missing_metadata.json")),
    )

    PostProcessingLayer(config).run(
        [candidate],
        "TEST101",
        "Test course",
        "SPECIALIZED",
        [],
    )

    summary = json.loads(
        (tmp_path / "TEST101" / "_summary.json").read_text(encoding="utf-8")
    )
    assert summary["statistics"]["total_records"] == 1
    assert summary["skills"][0]["mapping_result"] == 0
    assert summary["skills"][0]["reject_reason"] == (
        "LLM_VERIFICATION_INSUFFICIENT_OR_INVALID_EVIDENCE"
    )
    assert summary["skills"][0]["decision_evidence"] == {
        "evidence_ids": ["TEST_CLO_L1"],
        "quote": "supports the mapped skill",
    }
    assert not (tmp_path / "TEST101" / "_abstention_audit.json").exists()


def test_unsupported_decision_status_cannot_be_serialized():
    record = SkillTeacherRecord(
        course_code="TEST101",
        course_title="Test course",
        course_type="SPECIALIZED",
        relation_type="TEACHES_SKILL",
        concept_type="skill",
        esco_uri="esco:test",
        preferred_label="Test skill",
        skill_type="skill/competence",
        confidence=0.5,
        tier="PRIMARY",
        confidence_level="LOW",
        decision_status="REVIEW",  # type: ignore[arg-type]
    )

    with pytest.raises(ValueError, match="Unsupported decision_status"):
        record.to_dict()


def test_optional_tier_assigns_reject_instead_of_review():
    from teaches_skill_pipeline_B.layers.layer_04_reranking import _assign_tier

    thresholds = {"primary": 0.90, "secondary": 0.82, "optional": 0.72, "overflow": 0.60}
    assert _assign_tier(0.75, thresholds) == ("OPTIONAL", "LOW", "REJECT")
