import asyncio
import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[4]))

from scripts.run_strict_mapping_review_10_courses import _write_review_batches
from scripts.run_strict_mapping_review_10_courses import _translate_evidence_batch_async


class FakeTranslationClient:
    def __init__(self, response):
        self.response = response

    async def generate_json_async(self, prompt):
        return self.response


def test_ai_review_batches_are_small_blind_and_linked_to_compact_ids(tmp_path):
    full_rows = []
    compact_rows = []
    for index in range(1, 7):
        label = f"ESCO concept {index}"
        full_rows.append(
            {
                "course_code": "TEST101",
                "course_title": "Test course",
                "relation_type": "TEACHES_SKILL",
                "preferred_label": label,
                "esco_uri": f"https://example.test/{index}",
                "decision_status": "ACCEPT",
                "confidence": "0.99",
                "evidence_count": 1,
                "evidence": (
                    f"[CLO:CLO{index}; weight=0.85] "
                    f"Vietnamese: evidence in Vietnamese {index}"
                ),
            }
        )
        compact_rows.append(
            {
                "id": index,
                "course_code": "TEST101",
                "relation": "TEACHES_SKILL",
                "esco_label": label,
            }
        )

    result = _write_review_batches(
        tmp_path,
        full_rows,
        compact_rows,
        {"https://example.test/1": "Description"},
        {
            f"TEST101:CLO{index}": f"English evidence {index}"
            for index in range(1, 7)
        },
    )

    assert result["candidate_count"] == 6
    assert result["batch_count"] == 2
    batch_dir = tmp_path / "ai_review_batches"
    first_batch = batch_dir / "TEST101_batch_01.csv"
    with first_batch.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5
    assert rows[0]["review_id"] == "1"
    assert rows[0]["esco_description"] == "Description"
    assert rows[0]["evidence"].endswith("English evidence 1")
    assert "Vietnamese:" not in rows[0]["evidence"]
    assert "decision_status" not in rows[0]
    assert "confidence" not in rows[0]
    assert rows[0]["verdict (1=yes, 0=no)"] == ""
    assert "verdict (1=yes, 0=no)" in (batch_dir / "AI_REVIEW_PROMPT.txt").read_text()

    index = json.loads((batch_dir / "batch_index.json").read_text(encoding="utf-8"))
    assert [batch["row_count"] for batch in index["batches"]] == [5, 1]
    assert set(json.loads((batch_dir / "evidence_translations_en.json").read_text())) == {
        f"TEST101:CLO{index}" for index in range(1, 7)
    }


def test_translation_accepts_array_response_and_requires_all_ids():
    response = [
        {"evidence_id": "TEST101:CLO1", "english_text": "Relational database design"}
    ]
    result = asyncio.run(
        _translate_evidence_batch_async(
            FakeTranslationClient(response),
            {"TEST101:CLO1": "Thiết kế cơ sở dữ liệu quan hệ"},
        )
    )
    assert result == {"TEST101:CLO1": "Relational database design"}

    with pytest.raises(ValueError, match="omitted evidence IDs"):
        asyncio.run(
            _translate_evidence_batch_async(
                FakeTranslationClient([]),
                {"TEST101:CLO1": "Thiết kế cơ sở dữ liệu quan hệ"},
            )
        )
