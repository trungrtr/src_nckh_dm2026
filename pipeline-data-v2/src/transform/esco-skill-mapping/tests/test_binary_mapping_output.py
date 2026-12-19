import json
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).parents[4]
PIPELINE_SRC = (
    REPOSITORY_ROOT
    / "src"
    / "transform"
    / "esco-skill-mapping"
    / "src"
)
if str(PIPELINE_SRC) not in sys.path:
    sys.path.insert(0, str(PIPELINE_SRC))

from supports_skill_pipeline.models.record import SupportSkillRecord
from supports_skill_pipeline.s7_export.json_writer import write_summary
from teaches_skill_pipeline_B.models.schemas import SkillTeacherRecord


def test_teaches_record_serializes_accept_as_binary_one():
    record = SkillTeacherRecord(
        course_code="TEST101",
        course_title="Test course",
        course_type="SPECIALIZED",
        relation_type="TEACHES_SKILL",
        concept_type="skill",
        esco_uri="esco:test",
        preferred_label="Test skill",
        skill_type="skill/competence",
        confidence=0.95,
        tier="PRIMARY",
        confidence_level="HIGH",
        decision_status="ACCEPT",
        decision_evidence_ids=["CLO-1"],
        decision_evidence_quote="supports the mapped skill",
    )

    serialized = record.to_dict()

    assert serialized["mapping_result"] == 1
    assert serialized["decision_evidence"] == {
        "evidence_ids": ["CLO-1"],
        "quote": "supports the mapped skill",
    }
    assert "decision_status" not in serialized


def test_teaches_record_serializes_decisive_rejection_as_binary_zero():
    record = SkillTeacherRecord(
        course_code="TEST101",
        course_title="Test course",
        course_type="SPECIALIZED",
        relation_type="TEACHES_SKILL",
        concept_type="skill",
        esco_uri="esco:test",
        preferred_label="Test skill",
        skill_type="skill/competence",
        confidence=0.25,
        tier="PRIMARY",
        confidence_level="LOW",
        decision_status="REJECT",
    )

    assert record.to_dict()["mapping_result"] == 0


def test_supports_summary_uses_binary_one_without_review_status(tmp_path):
    record = SupportSkillRecord(
        course_code="TEST101",
        course_title="Test course",
        esco_uri="esco:test",
        preferred_label="Test skill",
        skill_type="skill/competence",
        review_status="pending",
    )

    write_summary("TEST101", "Test course", [record], tmp_path)

    summary = json.loads(
        (tmp_path / "TEST101" / "_summary.json").read_text(encoding="utf-8")
    )
    serialized_record = record.to_dict()
    assert summary["skills"][0]["mapping_result"] == 1
    assert "review_status" not in summary["skills"][0]
    assert serialized_record["mapping_result"] == 1
    assert "review_status" not in serialized_record
