import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PIPELINE_SRC = Path(__file__).parents[1] / "src"
REPOSITORY_ROOT = Path(__file__).parents[4]
sys.path.insert(0, str(PIPELINE_SRC))
sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.run_httt_prelabel_candidates import (
    _collect_support_candidates,
    _collect_teaches_candidates,
    _review_rows,
)
from supports_skill_pipeline.s2_concept_extraction.extractor import (
    _parse_and_validate_records,
)
from supports_skill_pipeline.s55_llm_verification.verifier import (
    _VERIFICATION_PROMPT,
    _verify_batch_async,
)
from supports_skill_pipeline.models.candidate import ScoredCandidate
from teaches_skill_pipeline_B.layers.layer_01_extraction import (
    _BATCH_EXTRACTION_PROMPT,
)


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error

    async def generate_json_async(self, prompt):
        if self.error:
            raise self.error
        self.prompt = prompt
        return self.response


def make_support_candidate():
    return ScoredCandidate(
        skill_uri="https://esco.test/skill/1",
        skill_label="data analysis",
        skill_description="Analyze data.",
        skill_type="skill/competence",
    )


def test_teaches_and_support_prompts_define_distinct_tracks():
    assert "directly" in _BATCH_EXTRACTION_PROMPT
    assert "separate SUPPORTS track" in _BATCH_EXTRACTION_PROMPT
    assert "do not infer" in _BATCH_EXTRACTION_PROMPT.casefold()
    assert "exact contiguous quote" in _VERIFICATION_PROMPT
    assert "course title" in _VERIFICATION_PROMPT


def test_support_concepts_require_exact_source_quotes_and_english_labels():
    context = "CLO: Apply statistical methods to interpret survey results."
    response = json.dumps({
        "support_concepts": [{
            "concept": "statistical reasoning",
            "evidence_quote": "Apply statistical methods to interpret survey results.",
            "support_basis": "FOUNDATION",
        }]
    })

    records = _parse_and_validate_records(response, 15, context)

    assert records == [{
        "concept": "statistical reasoning",
        "evidence_quote": "Apply statistical methods to interpret survey results.",
        "support_basis": "FOUNDATION",
    }]


def test_support_concept_parser_skips_invented_evidence_and_keeps_valid_records(caplog):
    context = "CLO: Apply statistical methods to interpret survey results."
    response = json.dumps({
        "support_concepts": [
            {
                "concept": "logical reasoning",
                "evidence_quote": "Students develop logical reasoning.",
                "support_basis": "COMPLEMENTARY",
            },
            {
                "concept": "statistical reasoning",
                "evidence_quote": "Apply statistical methods to interpret survey results.",
                "support_basis": "FOUNDATION",
            },
        ]
    })

    records = _parse_and_validate_records(response, 15, context)

    assert records == [{
        "concept": "statistical reasoning",
        "evidence_quote": "Apply statistical methods to interpret survey results.",
        "support_basis": "FOUNDATION",
    }]
    assert "Skipping support concept 'logical reasoning'" in caplog.text


def test_support_concept_parser_returns_empty_when_all_evidence_is_invented():
    response = json.dumps({
        "support_concepts": [{
            "concept": "logical reasoning",
            "evidence_quote": "Students develop logical reasoning.",
            "support_basis": "COMPLEMENTARY",
        }]
    })

    assert _parse_and_validate_records(
        response,
        15,
        "CLO: Apply statistical methods to interpret survey results.",
    ) == []


def test_support_verifier_accepts_only_with_exact_quote_and_basis():
    candidate = make_support_candidate()
    context = "CLO: Apply statistical methods to interpret survey results."
    quote = "Apply statistical methods to interpret survey results."
    client = FakeClient([{
        "skill_uri": candidate.skill_uri,
        "is_supported": True,
        "support_basis": "FOUNDATION",
        "evidence_quote": quote,
        "reasoning": "The CLO explicitly grounds the statistical foundation.",
    }])

    result = asyncio.run(_verify_batch_async(client, [candidate], context, "Statistics"))

    assert result == [candidate]
    assert candidate.llm_evidence_quote == quote
    assert "not evidence" in client.prompt


def test_prelabel_row_preserves_both_candidate_generation_tracks():
    candidates = {}
    provenance = {}
    teaches_candidate = SimpleNamespace(
        skill_uri="https://esco.test/shared",
        skill_label="shared concept",
        skill_description="A shared concept.",
        concept_type="skill",
        mention_texts=["direct concept"],
        evidence_ids=[],
        score_rrf=0.8,
        score_rerank=0.9,
        retrieval_agreement=2,
    )
    supports_candidate = SimpleNamespace(
        skill_uri="https://esco.test/shared",
        skill_label="shared concept",
        skill_description="A shared concept.",
        skill_type="skill",
        concept_origins=["foundation concept"],
        evidence_text="Exact evidence sentence.",
        rrf_score=0.7,
        escoxlmr_score=0.6,
        evidence_score=0.8,
        final_score=0.75,
    )
    _collect_teaches_candidates([teaches_candidate], [], candidates, provenance)
    _collect_support_candidates([supports_candidate], candidates, provenance)

    row = _review_rows(
        {
            "course_code": "TEST101",
            "course_name": "Test course",
            "section": "A",
            "group_id": "G1",
        },
        candidates,
    )[0]

    assert row["candidate_tracks"] == "SUPPORTS;TEACHES"
    assert row["relation_label"] == ""


@pytest.mark.parametrize(
    "response",
    [
        [{
            "skill_uri": "https://esco.test/skill/1",
            "is_supported": True,
            "support_basis": "FOUNDATION",
            "evidence_quote": "invented evidence",
            "reasoning": "Unsupported inference.",
        }],
        [{
            "skill_uri": "https://esco.test/skill/1",
            "is_supported": True,
            "support_basis": "FOUNDATION",
            "reasoning": "Missing quote.",
        }],
    ],
)
def test_support_verifier_fails_closed_on_missing_or_invalid_evidence(response):
    candidate = make_support_candidate()
    result = asyncio.run(
        _verify_batch_async(
            FakeClient(response),
            [candidate],
            "CLO: Apply statistical methods.",
            "Statistics",
        )
    )

    assert result == []


def test_support_verifier_still_rejects_incomplete_response():
    with pytest.raises(ValueError, match="omitted support verification results"):
        asyncio.run(
            _verify_batch_async(
                FakeClient([]),
                [make_support_candidate()],
                "CLO: Apply statistical methods.",
                "Statistics",
            )
        )


def test_support_verifier_surfaces_llm_errors_instead_of_accepting_candidates():
    candidate = make_support_candidate()
    with pytest.raises(RuntimeError, match="request failed"):
        asyncio.run(
            _verify_batch_async(
                FakeClient(error=TimeoutError("request timed out")),
                [candidate],
                "CLO: Apply statistical methods.",
                "Statistics",
            )
        )
