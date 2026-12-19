import asyncio
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from teaches_skill_pipeline_B.layers.layer_00_ingestion import validate_course
from teaches_skill_pipeline_B.layers.layer_005_evidence_builder import build_evidence
from teaches_skill_pipeline_B.layers.layer_01_extraction import _extract_batch_async
from teaches_skill_pipeline_B.models.schemas import (
    BaiHocSchema,
    CloSchema,
    CourseData,
    EvidenceUnit,
    HocPhanSchema,
    MucTieuSchema,
)


class FakeExtractionClient:
    def __init__(self, response):
        self.response = response

    async def generate_json_async(self, prompt):
        return self.response


def make_vietnamese_course():
    return CourseData(
        ma_hoc_phan="TEST101",
        hoc_phan=HocPhanSchema(
            ma_hoc_phan="TEST101",
            mo_ta_tom_tat="Học phần giới thiệu phân tích dữ liệu.",
        ),
        muc_tieu=[
            MucTieuSchema(
                ma_muc_tieu="MT1",
                loai_muc_tieu="KY_NANG",
                noi_dung="Phân tích dữ liệu bằng Python.",
            )
        ],
        clo=[CloSchema(ma_cdr_goc="CLO1", noi_dung="Thiết kế cơ sở dữ liệu quan hệ.")],
        bai_hoc=[
            BaiHocSchema(
                ten_bai="Học máy",
                noi_dung_tom_tat="Huấn luyện mô hình phân loại.",
            )
        ],
    )


def test_vietnamese_only_course_builds_active_evidence_and_passes_validation():
    course = make_vietnamese_course()

    assert validate_course(course).is_valid

    units = build_evidence(course)
    assert len(units) == 4
    assert all(not unit.is_boilerplate for unit in units)
    assert all(unit.text.startswith("Vietnamese: ") for unit in units)
    assert "Phân tích dữ liệu bằng Python." in units[1].text
    assert "Học máy. Huấn luyện mô hình phân loại." in units[3].text
    assert units[3].meta["content_richness"] == "full"


def test_extraction_response_must_cover_each_evidence_unit():
    unit = EvidenceUnit(
        evidence_id="TEST101_CLO_CLO1",
        course_code="TEST101",
        source_type="CLO",
        source_id="CLO1",
        text="Vietnamese: Thiết kế cơ sở dữ liệu quan hệ.",
    )
    client = FakeExtractionClient({"results": [{"unit_id": unit.evidence_id, "mentions": []}]})

    assert asyncio.run(_extract_batch_async(client, [unit])) == {unit.evidence_id: []}

    incomplete_client = FakeExtractionClient({"results": []})
    with pytest.raises(ValueError, match="omitted evidence units"):
        asyncio.run(_extract_batch_async(incomplete_client, [unit]))


def test_duplicate_extraction_rows_merge_mentions_without_duplicates():
    unit = EvidenceUnit(
        evidence_id="TEST101_CLO_CLO1",
        course_code="TEST101",
        source_type="CLO",
        source_id="CLO1",
        text="Vietnamese: Thiết kế cơ sở dữ liệu quan hệ.",
    )
    client = FakeExtractionClient(
        {
            "results": [
                {"unit_id": unit.evidence_id, "mentions": ["relational database design"]},
                {"unit_id": unit.evidence_id, "mentions": ["Relational Database Design", "SQL"]},
            ]
        }
    )

    assert asyncio.run(_extract_batch_async(client, [unit])) == {
        unit.evidence_id: ["relational database design", "SQL"]
    }
