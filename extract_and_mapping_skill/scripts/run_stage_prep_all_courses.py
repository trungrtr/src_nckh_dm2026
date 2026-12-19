"""Run Extraction, Retrieval, Fusion, and Cross-Encoder Reranking for all courses with syllabi.

This script executes the pipeline from Layer 00 through Layer 04 (before decision thresholding and LLM verification)
to prepare pre-computed, cached candidate pools for all courses with available syllabi.
"""

from __future__ import annotations

import csv
import json
import logging
import sys
import time
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# Reconfigure output to utf-8 for Windows PowerShell
sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
PIPELINE_SRC = ROOT / "src" / "transform" / "esco-skill-mapping" / "src"
CONFIG_PATH = PIPELINE_SRC / "teaches_skill_pipeline_B" / "configs" / "default_config.yaml"
CONTRACT_DIR = ROOT / "contract"
ESCO_ROOT = ROOT.parent / "pipeline-data" / "data" / "02_intermediate" / "esco_filtered" / "v1"
CACHE_DIR = ROOT / "cache" / "extraction"
OUTPUT_ROOT = ROOT / "data" / "03_processed" / "prepared_stages"

CONTRACT_FILES = ["hoc_phan", "muc_tieu", "clo", "bai_hoc"]

logger = logging.getLogger("stage_prep")


def _to_jsonable(value: object) -> object:
    if hasattr(value, "model_dump"):
        return _to_jsonable(value.model_dump(mode="json"))
    if hasattr(value, "to_dict"):
        return _to_jsonable(value.to_dict())
    if is_dataclass(value) and not isinstance(value, type):
        return _to_jsonable(asdict(value))
    if isinstance(value, dict):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, set):
        return [_to_jsonable(item) for item in sorted(value, key=str)]
    if isinstance(value, Path):
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"Unsupported value for JSON serialization: {type(value).__name__}")


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_to_jsonable(payload), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _discover_courses_with_syllabus() -> list[dict[str, Any]]:
    curriculum_path = CONTRACT_DIR / "ctdt" / "7480104" / "CTDT_7480104.json"
    httt_memberships: dict[str, dict[str, Any]] = {}
    if curriculum_path.is_file():
        curriculum = json.loads(curriculum_path.read_text(encoding="utf-8"))
        for c in curriculum.get("courses", []):
            code = c.get("ma_hoc_phan")
            members = [m for m in c.get("memberships", []) if m.get("ma_ctdt") == "7480104"]
            if code and members:
                httt_memberships[code] = members[0]

    hoc_phan_dir = CONTRACT_DIR / "hoc_phan"
    discovered: list[dict[str, Any]] = []

    for d in sorted(hoc_phan_dir.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        code = d.name
        is_complete = all((d / f"{code}__{f}.json").is_file() for f in CONTRACT_FILES)
        if not is_complete:
            continue

        hp_file = d / f"{code}__hoc_phan.json"
        hp_data = json.loads(hp_file.read_text(encoding="utf-8")) if hp_file.is_file() else {}

        membership = httt_memberships.get(code, {})
        course_name = (
            membership.get("ten_hoc_phan_en")
            or membership.get("ten_hoc_phan")
            or hp_data.get("ten_vi")
            or hp_data.get("ten_en")
            or code
        )
        curriculum_section = membership.get("ma_phan", "NGOAI_CTDT")
        group_id = membership.get("nhom_id", "KHAC")

        discovered.append({
            "course_code": code,
            "course_name": course_name,
            "curriculum_section": curriculum_section,
            "group_id": group_id,
            "is_httt": code in httt_memberships,
        })

    # Sort HTTT courses first, then others
    discovered.sort(key=lambda x: (not x["is_httt"], x["curriculum_section"], x["course_code"]))
    return discovered


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    if str(PIPELINE_SRC) not in sys.path:
        sys.path.insert(0, str(PIPELINE_SRC))

    load_dotenv(ROOT / ".env")

    from teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig
    from teaches_skill_pipeline_B.layers.layer_00_ingestion import load_single_course, validate_course
    from teaches_skill_pipeline_B.layers.layer_005_evidence_builder import build_evidence
    from teaches_skill_pipeline_B.pipeline import TeachesSkillPipeline

    print("=" * 85)
    print("CHẠY BÓC TÁCH KHÁI NIỆM & TRUY XUẤT ỨNG VIÊN ESCO CHO TOÀN BỘ HỌC PHẦN CÓ ĐỀ CƯƠNG")
    print("      (Layer 00 Ingestion -> Layer 01 Extraction -> Layer 02-03 Retrieval/Fusion -> Layer 04 Reranking)")
    print("=" * 85)

    courses = _discover_courses_with_syllabus()
    print(f"\nTìm thấy tổng cộng: {len(courses)} học phần có đề cương đầy đủ 4/4 file contract.")
    httt_count = sum(1 for c in courses if c["is_httt"])
    print(f"  - Học phần thuộc CTĐT HTTT 7480104: {httt_count} môn")
    print(f"  - Học phần chuyên ngành/cơ sở khác : {len(courses) - httt_count} môn")

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    config = PipelineConfig.from_yaml(CONFIG_PATH)
    config.contract_dir = str(CONTRACT_DIR)
    config.output.output_dir = str(OUTPUT_ROOT)
    config.retrieval.faiss_index_path = str(ESCO_ROOT / "faiss" / "esco_full.index")
    config.retrieval.faiss_metadata_path = str(ESCO_ROOT / "faiss" / "esco_metadata.json")
    config.retrieval.bm25_index_path = str(ESCO_ROOT / "bm25" / "bm25_corpus.pkl")
    config.retrieval.top_k = 100
    config.retrieval.top_k_per_channel = 150
    config.retrieval.per_concept_retrieval = True
    config.rerank.rerank_top_k = 100
    config.extraction.cache_dir = str(CACHE_DIR)
    config.course_filter.enabled = False  # Keep all courses so all are extracted and retrieved

    print(f"\nCấu hình thực thi:")
    print(f"  - Thư mục Cache Extraction  : {CACHE_DIR}")
    print(f"  - Thư mục Lưu Stages        : {OUTPUT_ROOT}")
    print(f"  - Số file Cache hiện có     : {len(list(CACHE_DIR.glob('*.json')))}")
    print(f"  - FAISS Index               : {config.retrieval.faiss_index_path}")
    print(f"  - BM25 Index                : {config.retrieval.bm25_index_path}")

    pipeline = TeachesSkillPipeline(config)
    pipeline._init_components()

    summary_rows: list[dict[str, Any]] = []
    total_start = time.time()

    for idx, c in enumerate(courses, start=1):
        code = c["course_code"]
        name = c["course_name"]
        sec = c["curriculum_section"]
        stage_dir = OUTPUT_ROOT / code
        stage_dir.mkdir(parents=True, exist_ok=True)

        t0 = time.time()
        print(f"\n[{idx:02d}/{len(courses)}] >>> Đang xử lý: {code} - {name} (Phần: {sec})...")

        try:
            # Layer 00: Ingestion & Validation
            course_data = load_single_course(code, CONTRACT_DIR)
            validation = validate_course(course_data, config)
            _write_json(stage_dir / "00_ingestion.json", {
                "course_data": course_data,
                "validation": validation,
            })

            course_title = course_data.hoc_phan.ten_en or course_data.hoc_phan.ten_vi or code

            # Layer 005: Evidence Builder
            evidence_units = build_evidence(course_data)
            _write_json(stage_dir / "005_evidence.json", evidence_units)

            # Layer 01: Concept Extraction
            mentions = pipeline._layer_01.run(evidence_units) if pipeline._layer_01 else []
            _write_json(stage_dir / "01_extracted_concepts.json", mentions)

            # Layer 02 & 03: Hybrid Retrieval & Fusion
            fused_candidates = []
            if mentions and pipeline._layer_02:
                fused_candidates = pipeline._layer_02.run(mentions, [], course_code=code)
            _write_json(stage_dir / "02_03_retrieval_fusion.json", fused_candidates)

            # Layer 04: Reranking (Cross-Encoder scoring)
            reranked_candidates = []
            if fused_candidates and pipeline._layer_04:
                reranked_candidates = pipeline._layer_04.reranker.rerank(fused_candidates, course_title)
            _write_json(stage_dir / "04_reranked_candidates.json", reranked_candidates)

            elapsed = time.time() - t0
            print(f"      ✓ Thành công: {len(evidence_units)} minh chứng -> {len(mentions)} khái niệm -> {len(fused_candidates)} ứng viên ESCO (Reranked: {len(reranked_candidates)}) [{elapsed:.2f}s]")

            summary_rows.append({
                "course_code": code,
                "course_name": name,
                "curriculum_section": sec,
                "is_httt": c["is_httt"],
                "status": "SUCCESS",
                "evidence_count": len(evidence_units),
                "concept_count": len(mentions),
                "fused_candidate_count": len(fused_candidates),
                "reranked_candidate_count": len(reranked_candidates),
                "elapsed_seconds": round(elapsed, 2),
                "error": "",
            })

        except Exception as exc:
            elapsed = time.time() - t0
            logger.exception("Error processing course %s", code)
            print(f"      ❌ LỖI: {type(exc).__name__}: {exc} [{elapsed:.2f}s]")
            _write_json(stage_dir / "error.json", {
                "status": "FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
            summary_rows.append({
                "course_code": code,
                "course_name": name,
                "curriculum_section": sec,
                "is_httt": c["is_httt"],
                "status": "FAILED",
                "evidence_count": 0,
                "concept_count": 0,
                "fused_candidate_count": 0,
                "reranked_candidate_count": 0,
                "elapsed_seconds": round(elapsed, 2),
                "error": f"{type(exc).__name__}: {exc}",
            })

    total_time = time.time() - total_start

    # Write summary CSV
    summary_csv = OUTPUT_ROOT / "prepared_summary.csv"
    with summary_csv.open("w", newline="", encoding="utf-8-sig") as f:
        fieldnames = [
            "course_code", "course_name", "curriculum_section", "is_httt",
            "status", "evidence_count", "concept_count", "fused_candidate_count",
            "reranked_candidate_count", "elapsed_seconds", "error",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)

    # Write manifest JSON
    manifest = {
        "timestamp": datetime.now().isoformat(),
        "total_courses": len(courses),
        "successful_courses": sum(1 for r in summary_rows if r["status"] == "SUCCESS"),
        "failed_courses": sum(1 for r in summary_rows if r["status"] == "FAILED"),
        "total_elapsed_seconds": round(total_time, 2),
        "output_directory": str(OUTPUT_ROOT),
        "cache_directory": str(CACHE_DIR),
        "cached_units_count": len(list(CACHE_DIR.glob("*.json"))),
        "courses": summary_rows,
    }
    _write_json(OUTPUT_ROOT / "manifest.json", manifest)

    print("\n" + "=" * 85)
    print("HOÀN TẤT TOÀN BỘ QUÁ TRÌNH CHUẨN BỊ NGUYÊN LIỆU MAPPING CHO MỌI HỌC PHẦN")
    print("=" * 85)
    print(f"Tổng số môn đã xử lý      : {len(courses)}")
    print(f"Số môn thành công 100%     : {manifest['successful_courses']}/{len(courses)}")
    print(f"Thời gian thực thi tổng cộng: {total_time:.1f}s ({total_time/60:.2f} phút)")
    print(f"Bảng tổng hợp chi tiết     : {summary_csv}")
    print(f"Thư mục stage các môn      : {OUTPUT_ROOT}")
    print("=" * 85)


if __name__ == "__main__":
    main()
