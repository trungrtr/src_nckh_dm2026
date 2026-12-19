"""Build a blind, pre-label candidate pool for courses in HTTT curriculum 7480104."""

from __future__ import annotations

import asyncio
import csv
import json
import logging
import sys
from collections import Counter
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
PIPELINE_SRC = ROOT / "src" / "transform" / "esco-skill-mapping" / "src"
CONTRACT_DIR = ROOT / "contract"
CURRICULUM_PATH = CONTRACT_DIR / "ctdt" / "7480104" / "CTDT_7480104.json"
RUN_ROOT = ROOT / "data" / "03_processed" / "prelabel_candidate_runs"
ESCO_ROOT = (
    ROOT.parent
    / "pipeline-data"
    / "data"
    / "02_intermediate"
    / "esco_filtered"
    / "v1"
)
CSV_FIELDS = [
    "review_id",
    "course_code",
    "course_name",
    "curriculum_section",
    "curriculum_group",
    "esco_uri",
    "esco_label",
    "esco_description",
    "concept_type",
    "origin_concepts",
    "candidate_tracks",
    "evidence",
    "relation_label",
    "review_notes",
]
RELATION_LABELS = ["TEACHES", "SUPPORTS", "NONE", "UNCERTAIN"]
CONTRACT_SUFFIXES = ("hoc_phan", "muc_tieu", "clo", "bai_hoc")

logger = logging.getLogger("httt_prelabel")


def _jsonable(value: object) -> object:
    if hasattr(value, "model_dump"):
        return _jsonable(value.model_dump(mode="json"))
    if is_dataclass(value) and not isinstance(value, type):
        return _jsonable(asdict(value))
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, set):
        return [_jsonable(item) for item in sorted(value, key=str)]
    if isinstance(value, Path):
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"Unsupported JSON value: {type(value).__name__}")


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_jsonable(payload), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _course_inventory() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    curriculum = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    available: list[dict[str, Any]] = []
    unavailable: list[dict[str, Any]] = []
    for course in curriculum.get("courses", []):
        memberships = [
            item
            for item in course.get("memberships", [])
            if item.get("ma_ctdt") == "7480104"
        ]
        if not memberships:
            continue
        code = course["ma_hoc_phan"]
        folder = CONTRACT_DIR / "hoc_phan" / code
        missing = [
            f"{code}__{suffix}.json"
            for suffix in CONTRACT_SUFFIXES
            if not (folder / f"{code}__{suffix}.json").is_file()
        ]
        item = {
            "course_code": code,
            "course_name": memberships[0].get("ten_hoc_phan_en")
            or memberships[0].get("ten_hoc_phan")
            or code,
            "section": memberships[0].get("ma_phan", ""),
            "group_id": memberships[0].get("nhom_id", ""),
            "course_type": memberships[0].get("loai_nhom", ""),
            "missing_contract_files": missing,
        }
        (unavailable if missing else available).append(item)
    return available, unavailable


def _concept_type(value: str | None) -> str:
    return "knowledge" if "knowledge" in (value or "").casefold() else "skill"


def _add_evidence(
    candidate: dict[str, Any],
    evidence_id: str,
    source_type: str,
    source_id: str,
    text: str,
) -> None:
    key = evidence_id or f"{source_type}:{source_id}:{text}"
    candidate["evidence_units"].setdefault(
        key,
        {
            "evidence_id": evidence_id,
            "source_type": source_type,
            "source_id": source_id,
            "text": text,
        },
    )


def _collect_teaches_candidates(
    ranked_candidates: list[Any],
    evidence_units: list[Any],
    candidates: dict[str, dict[str, Any]],
    provenance: dict[str, dict[str, Any]],
) -> None:
    evidence_by_id = {unit.evidence_id: unit for unit in evidence_units}
    for rank, fused in enumerate(ranked_candidates, start=1):
        uri = fused.skill_uri
        candidate = candidates.setdefault(
            uri,
            {
                "esco_uri": uri,
                "esco_label": fused.skill_label,
                "esco_description": fused.skill_description,
                "concept_types": set(),
                "origin_concepts": set(),
                "candidate_tracks": set(),
                "evidence_units": {},
            },
        )
        candidate["candidate_tracks"].add("TEACHES")
        candidate["concept_types"].add(_concept_type(fused.concept_type))
        candidate["origin_concepts"].update(fused.mention_texts)
        for evidence_id in fused.evidence_ids:
            unit = evidence_by_id.get(evidence_id)
            if unit is not None:
                _add_evidence(
                    candidate,
                    unit.evidence_id,
                    unit.source_type,
                    unit.source_id,
                    unit.text,
                )
        provenance.setdefault(uri, {}).setdefault("teaches_retrieval", []).append(
            {
                "rank_after_rerank": rank,
                "score_rrf": fused.score_rrf,
                "score_rerank": fused.score_rerank,
                "retrieval_agreement": fused.retrieval_agreement,
                "evidence_ids": fused.evidence_ids,
            }
        )


def _collect_support_candidates(
    ranked_candidates: list[Any],
    candidates: dict[str, dict[str, Any]],
    provenance: dict[str, dict[str, Any]],
) -> None:
    for candidate_rank, scored in enumerate(ranked_candidates, start=1):
        uri = scored.skill_uri
        candidate = candidates.setdefault(
            uri,
            {
                "esco_uri": uri,
                "esco_label": scored.skill_label,
                "esco_description": scored.skill_description,
                "concept_types": set(),
                "origin_concepts": set(),
                "candidate_tracks": set(),
                "evidence_units": {},
            },
        )
        candidate["candidate_tracks"].add("SUPPORTS")
        candidate["concept_types"].add(_concept_type(scored.skill_type))
        candidate["origin_concepts"].update(scored.concept_origins)
        if scored.evidence_text.strip():
            _add_evidence(
                candidate,
                "",
                "SUPPORT_CONTEXT_SNIPPET",
                f"rank-{candidate_rank}",
                scored.evidence_text.strip(),
            )
        provenance.setdefault(uri, {}).setdefault("support_retrieval", []).append(
            {
                "rank_after_scoring": candidate_rank,
                "rrf_score": scored.rrf_score,
                "escoxlmr_score": scored.escoxlmr_score,
                "evidence_score": scored.evidence_score,
                "final_score": scored.final_score,
            }
        )


def _review_rows(
    course: dict[str, Any],
    candidates: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    result = []
    for candidate in candidates.values():
        evidence = "\n\n".join(
            f"[{item['source_type']}:{item['source_id']}"
            f"{'; ' + item['evidence_id'] if item['evidence_id'] else ''}] "
            f"{item['text']}"
            for item in candidate["evidence_units"].values()
        )
        result.append(
            {
                "course_code": course["course_code"],
                "course_name": course["course_name"],
                "curriculum_section": course["section"],
                "curriculum_group": course["group_id"],
                "esco_uri": candidate["esco_uri"],
                "esco_label": candidate["esco_label"],
                "esco_description": candidate["esco_description"],
                "concept_type": ";".join(sorted(candidate["concept_types"])),
                "origin_concepts": "; ".join(sorted(candidate["origin_concepts"])),
                "candidate_tracks": ";".join(sorted(candidate["candidate_tracks"])),
                "evidence": evidence,
                "relation_label": "",
                "review_notes": "",
            }
        )
    result.sort(key=lambda item: (item["esco_label"].casefold(), item["esco_uri"]))
    return result


def run_prelabel() -> Path:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    if str(PIPELINE_SRC) not in sys.path:
        sys.path.insert(0, str(PIPELINE_SRC))
    load_dotenv(ROOT / ".env")

    from teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig as TeachesConfig
    from teaches_skill_pipeline_B.layers.layer_00_ingestion import (
        load_single_course,
        validate_course,
    )
    from teaches_skill_pipeline_B.layers.layer_005_evidence_builder import build_evidence
    from teaches_skill_pipeline_B.pipeline import TeachesSkillPipeline
    from supports_skill_pipeline.configs.pipeline_config import (
        PipelineConfig as SupportsConfig,
    )
    from supports_skill_pipeline.s1_preprocessing.context_builder import build_course_context
    from supports_skill_pipeline.s2_concept_extraction.extractor import (
        extract_support_concept_records,
    )
    from supports_skill_pipeline.s3_retrieval import (
        bm25_search,
        escoxlmr_search,
        faiss_search,
    )
    from supports_skill_pipeline.s4_fusion import rrf_fusion
    from supports_skill_pipeline.s5_ranking import rank_candidates

    courses, unavailable = _course_inventory()
    if not courses:
        raise RuntimeError("No HTTT courses have all four required contract files")

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    run_dir = RUN_ROOT / run_id
    stage_root = run_dir / "stages"
    run_dir.mkdir(parents=True, exist_ok=False)
    _write_csv(run_dir / "unavailable_courses.csv", [
        "course_code",
        "course_name",
        "curriculum_section",
        "curriculum_group",
        "missing_contract_files",
    ], [
        {
            "course_code": item["course_code"],
            "course_name": item["course_name"],
            "curriculum_section": item["section"],
            "curriculum_group": item["group_id"],
            "missing_contract_files": "; ".join(item["missing_contract_files"]),
        }
        for item in unavailable
    ])

    teaches_config = TeachesConfig.from_yaml(
        PIPELINE_SRC / "teaches_skill_pipeline_B" / "configs" / "default_config.yaml"
    )
    teaches_config.contract_dir = str(CONTRACT_DIR)
    teaches_config.output.output_dir = str(run_dir / "teaches_outputs")
    teaches_config.retrieval.faiss_index_path = str(ESCO_ROOT / "faiss" / "esco_full.index")
    teaches_config.retrieval.faiss_metadata_path = str(ESCO_ROOT / "faiss" / "esco_metadata.json")
    teaches_config.retrieval.bm25_index_path = str(ESCO_ROOT / "bm25" / "bm25_corpus.pkl")
    teaches_config.retrieval.top_k = 100
    teaches_config.retrieval.top_k_per_channel = 150
    teaches_config.rerank.rerank_top_k = 100
    shared_cache_dir = RUN_ROOT / "_cache"
    teaches_config.extraction.cache_dir = str(shared_cache_dir / "teaches_extraction")
    teaches_config.course_filter.enabled = False
    teaches_pipeline = TeachesSkillPipeline(teaches_config)
    teaches_pipeline._init_components()

    supports_config = SupportsConfig()
    supports_config.contract_dir = str(CONTRACT_DIR)
    supports_config.output.output_dir = str(run_dir / "supports_outputs")
    supports_config.output.write_cypher = False
    supports_config.course_filter.enabled = False
    supports_config.llm.cache_dir = str(shared_cache_dir / "supports_extraction")
    supports_config.retrieval.faiss_index_path = str(ESCO_ROOT / "faiss" / "esco_full.index")
    supports_config.retrieval.faiss_metadata_path = str(ESCO_ROOT / "faiss" / "esco_metadata.json")
    supports_config.retrieval.bm25_index_path = str(ESCO_ROOT / "bm25" / "bm25_corpus.pkl")
    supports_config.retrieval.top_k_per_channel = 50
    supports_config.ranking.top_k = 10

    review_rows: list[dict[str, Any]] = []
    course_results: list[dict[str, Any]] = []
    provenance_all: dict[str, Any] = {}
    manifest_path = run_dir / "manifest.json"
    manifest: dict[str, Any] = {
        "run_id": run_id,
        "curriculum": {
            "code": "7480104",
            "name": "Information Systems",
        },
        "scope": {
            "courses_listed": len(courses) + len(unavailable),
            "courses_with_complete_contracts": len(courses),
            "courses_missing_contracts": len(unavailable),
            "course_filter_disabled_to_include_all_curriculum_groups": True,
        },
        "purpose": "Candidate generation before human assignment of TEACHES or SUPPORTS labels.",
        "relation_label_assignment_performed": False,
        "relation_label_column": "relation_label",
        "allowed_relation_labels": RELATION_LABELS,
        "cut_points": {
            "teaches": "after extraction, hybrid retrieval/fusion and cross-encoder reranking; before LLM verification and post-processing relation assignment",
            "supports": "after support-concept extraction, three-channel retrieval, RRF fusion and multi-signal ranking; before support verification and relation assignment",
        },
        "files": {
            "review_csv": "prelabel_candidates.csv",
            "provenance_json": "candidate_provenance.json",
            "unavailable_courses_csv": "unavailable_courses.csv",
            "stages_directory": "stages",
        },
        "courses": [],
        "candidate_count": 0,
    }
    _write_json(manifest_path, manifest)

    for course in courses:
        code = course["course_code"]
        stage_dir = stage_root / code
        course_candidates: dict[str, dict[str, Any]] = {}
        course_provenance: dict[str, dict[str, Any]] = {}
        result: dict[str, Any] = {
            "course_code": code,
            "course_name": course["course_name"],
            "section": course["section"],
            "group_id": course["group_id"],
            "teaches_status": "NOT_STARTED",
            "supports_status": "NOT_STARTED",
        }
        logger.info("Preparing unlabeled candidates for %s (%s)", code, course["course_name"])

        try:
            course_data = load_single_course(code, CONTRACT_DIR)
            validation = validate_course(course_data, teaches_config)
            if not validation.is_valid:
                raise ValueError(f"Invalid course contract: {validation.errors}")
            evidence_units = build_evidence(course_data)
            _write_json(stage_dir / "00_ingestion_and_evidence.json", {
                "course_data": course_data,
                "validation": validation,
                "evidence_units": evidence_units,
            })

            course_title = (
                course_data.hoc_phan.ten_en
                or course_data.hoc_phan.ten_vi
                or code
            )
            mentions = teaches_pipeline._layer_01.run(evidence_units)
            _write_json(stage_dir / "10_teaches_extraction.json", mentions)
            fused_teaches = teaches_pipeline._layer_02.run(
                mentions,
                [],
                course_code=code,
            ) if mentions else []
            _write_json(stage_dir / "11_teaches_retrieval_fusion.json", fused_teaches)
            reranked_teaches = (
                teaches_pipeline._layer_04.reranker.rerank(fused_teaches, course_title)
                if fused_teaches
                else []
            )
            _write_json(stage_dir / "12_teaches_reranked_prelabel.json", reranked_teaches)
            _collect_teaches_candidates(
                reranked_teaches,
                evidence_units,
                course_candidates,
                course_provenance,
            )
            result["teaches_status"] = "COMPLETE"
            result["teaches_candidate_count"] = len(reranked_teaches)
        except Exception as exc:
            logger.exception("Teach candidate generation failed for %s", code)
            _write_json(stage_dir / "teaches_error.json", {
                "status": "FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
            result["teaches_status"] = "FAILED"
            result["teaches_error"] = f"{type(exc).__name__}: {exc}"

        try:
            course_name, course_context = build_course_context(code, CONTRACT_DIR)
            _write_json(stage_dir / "20_support_context.json", {
                "course_name": course_name,
                "course_context": course_context,
            })
            support_concept_records = asyncio.run(
                extract_support_concept_records(course_context, supports_config.llm)
            )
            _write_json(
                stage_dir / "21_support_concept_extraction.json",
                support_concept_records,
            )
            support_concepts = [
                item["concept"] for item in support_concept_records
            ]
            if support_concepts:
                retrieval = supports_config.retrieval
                bm25_candidates = bm25_search(
                    support_concepts,
                    retrieval.bm25_index_path,
                    retrieval.faiss_metadata_path,
                    retrieval.top_k_per_channel,
                )
                faiss_candidates = faiss_search(
                    support_concepts,
                    course_context,
                    retrieval.faiss_index_path,
                    retrieval.faiss_metadata_path,
                    retrieval.embedding_model,
                    retrieval.top_k_per_channel,
                )
                escoxlmr_candidates = escoxlmr_search(
                    support_concepts,
                    course_context,
                    retrieval.faiss_metadata_path,
                    retrieval.escoxlmr_model,
                    retrieval.top_k_per_channel,
                )
                _write_json(stage_dir / "22_support_retrieval_channels.json", {
                    "bm25": bm25_candidates,
                    "faiss": faiss_candidates,
                    "escoxlmr": escoxlmr_candidates,
                })
                fused_support = rrf_fusion(
                    bm25_candidates,
                    faiss_candidates,
                    escoxlmr_candidates,
                    supports_config.fusion.rrf_k,
                    supports_config.fusion.top_n,
                )
                _write_json(stage_dir / "23_support_rrf_fusion.json", fused_support)
                ranked_support = rank_candidates(
                    fused_support,
                    support_concepts,
                    course_context,
                    supports_config.ranking.alpha,
                    supports_config.ranking.beta,
                    supports_config.ranking.gamma,
                    supports_config.ranking.top_k,
                    retrieval.embedding_model,
                )
            else:
                bm25_candidates = []
                faiss_candidates = []
                escoxlmr_candidates = []
                fused_support = []
                ranked_support = []
                _write_json(stage_dir / "22_support_retrieval_channels.json", {
                    "bm25": [],
                    "faiss": [],
                    "escoxlmr": [],
                })
                _write_json(stage_dir / "23_support_rrf_fusion.json", [])
            _write_json(stage_dir / "24_support_ranked_prelabel.json", ranked_support)
            _collect_support_candidates(
                ranked_support,
                course_candidates,
                course_provenance,
            )
            result["supports_status"] = "COMPLETE"
            result["support_concept_count"] = len(support_concepts)
            result["supports_candidate_count"] = len(ranked_support)
        except Exception as exc:
            logger.exception("Support candidate generation failed for %s", code)
            _write_json(stage_dir / "supports_error.json", {
                "status": "FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
            result["supports_status"] = "FAILED"
            result["supports_error"] = f"{type(exc).__name__}: {exc}"

        course_rows = _review_rows(course, course_candidates)
        for index, row in enumerate(course_rows, start=1):
            row["review_id"] = f"{code}-{index:04d}"
            uri = row["esco_uri"]
            course_provenance[uri]["review_id"] = row["review_id"]
        provenance_all[code] = course_provenance
        review_rows.extend(course_rows)
        result["unique_candidate_count"] = len(course_rows)
        result["status"] = (
            "COMPLETE"
            if result["teaches_status"] == "COMPLETE"
            and result["supports_status"] == "COMPLETE"
            else "PARTIAL"
        )
        course_results.append(result)
        manifest["courses"] = course_results
        manifest["candidate_count"] = len(review_rows)
        _write_csv(run_dir / "prelabel_candidates.csv", CSV_FIELDS, review_rows)
        _write_json(run_dir / "candidate_provenance.json", provenance_all)
        _write_json(manifest_path, manifest)
        logger.info(
            "Finished %s: teach=%s (%d), support=%s (%d), unique=%d",
            code,
            result["teaches_status"],
            result.get("teaches_candidate_count", 0),
            result["supports_status"],
            result.get("supports_candidate_count", 0),
            result["unique_candidate_count"],
        )

    manifest["status_counts"] = dict(Counter(item["status"] for item in course_results))
    manifest["teaches_status_counts"] = dict(
        Counter(item["teaches_status"] for item in course_results)
    )
    manifest["supports_status_counts"] = dict(
        Counter(item["supports_status"] for item in course_results)
    )
    manifest["candidate_count"] = len(review_rows)
    manifest["relation_label_assignment_performed"] = False
    _write_json(manifest_path, manifest)
    _write_json(run_dir / "input_coverage.json", {
        "available_courses": courses,
        "unavailable_courses": unavailable,
    })
    print(f"Pre-label candidate run: {run_id}")
    print(f"Output folder: {run_dir}")
    print(f"Available courses: {len(courses)} / {len(courses) + len(unavailable)}")
    print(f"Candidates: {len(review_rows)}")
    return run_dir


if __name__ == "__main__":
    run_prelabel()
