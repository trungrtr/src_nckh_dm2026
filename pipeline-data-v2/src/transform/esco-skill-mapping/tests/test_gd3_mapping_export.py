import json
import sys
from pathlib import Path

EXTRACT_ENTITIES = Path(__file__).parents[3] / "extract" / "extract-entities"
if str(EXTRACT_ENTITIES) not in sys.path:
    sys.path.insert(0, str(EXTRACT_ENTITIES))

import extractors.gd3_mapping as gd3_mapping


def test_teaches_secondary_candidates_export_as_supports(tmp_path, monkeypatch):
    teaches_dir = tmp_path / "teaches"
    supports_dir = tmp_path / "supports"
    teaches_course = teaches_dir / "TEST101"
    supports_course = supports_dir / "TEST101"
    teaches_course.mkdir(parents=True)
    supports_course.mkdir(parents=True)

    (teaches_course / "_summary.json").write_text(
        json.dumps({
            "skills": [
                {
                    "esco_uri": "esco:primary-skill",
                    "mapping_result": 1,
                    "tier": "PRIMARY",
                    "confidence": 0.96,
                },
                {
                    "esco_uri": "esco:secondary-skill",
                    "decision_status": "ACCEPT",
                    "tier": "SECONDARY",
                    "confidence": 0.84,
                },
                {
                    "esco_uri": "esco:review-skill",
                    "mapping_result": 0,
                    "tier": "PRIMARY",
                },
            ],
            "knowledges": [
                {
                    "esco_uri": "esco:secondary-knowledge",
                    "decision_status": "ACCEPT",
                    "tier": "SECONDARY",
                    "confidence": 0.83,
                }
            ],
        }),
        encoding="utf-8",
    )
    (supports_course / "_summary.json").write_text(
        json.dumps({
            "skills": [{
                "esco_uri": "esco:support-skill",
                "mapping_result": 1,
                "final_score": 0.81,
            }]
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(gd3_mapping, "M4_DIR", teaches_dir)
    monkeypatch.setattr(gd3_mapping, "M5_DIR", supports_dir)
    extractor = gd3_mapping.GD3MappingExtractor()
    extractor.run()

    relationships = extractor.extract_relationships()
    assert [r.target_id for r in relationships["TEACHES_SKILL"]] == [
        "esco:primary-skill"
    ]
    assert [r.target_id for r in relationships["SUPPORTS_SKILL"]] == [
        "esco:secondary-skill",
        "esco:support-skill",
    ]
    assert [r.target_id for r in relationships["SUPPORTS_KNOWLEDGE"]] == [
        "esco:secondary-knowledge"
    ]
    assert relationships["TEACHES_KNOWLEDGE"] == []
    assert relationships["SUPPORTS_SKILL"][1].properties[
        "validation_confidence"
    ] == "0.81"
