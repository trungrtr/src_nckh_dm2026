"""Pipeline Orchestrator — điều phối Tầng 0 → Tầng 10.

Entry point chính cho teaches-skill pipeline v3 (Layered Architecture).
Chạy end-to-end cho 1 hoặc nhiều học phần.
"""

from __future__ import annotations

import logging
import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[5] / ".env")

from .configs.pipeline_config import PipelineConfig
from .models.schemas import SkillTeacherRecord, CourseType

# Layer imports
from .layers.layer_00_ingestion import load_single_course, validate_course, discover_and_load_all
from .layers.layer_005_evidence_builder import build_evidence, compute_course_sparse_flag
from .layers.layer_01_extraction import LLMExtractor
from .layers.layer_02_retrieval import RetrievalLayer
from .layers.layer_04_reranking import RerankDecisionLayer
from .layers.layer_05_llm_verification import LLMVerificationLayer
from .layers.layer_06_to_10 import PostProcessingLayer

logger = logging.getLogger(__name__)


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
    if isinstance(value, Path):
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"Unsupported value for stage JSON serialization: {type(value).__name__}")


class TeachesSkillPipeline:
    """Pipeline chính: Layer 00 → Layer 10 cho teaches-skill v3."""

    def __init__(self, config: PipelineConfig):
        self.config = config

        # Lazy-init components
        self._layer_01: LLMExtractor | None = None
        self._layer_02: RetrievalLayer | None = None
        self._layer_04: RerankDecisionLayer | None = None
        self._layer_05: LLMVerificationLayer | None = None
        self._layer_06: PostProcessingLayer | None = None

    def _init_components(self) -> None:
        """Lazy-init tất cả layers."""
        if self._layer_01 is None:
            self._layer_01 = LLMExtractor(self.config)
        if self._layer_02 is None:
            self._layer_02 = RetrievalLayer(self.config)
        if self._layer_04 is None:
            self._layer_04 = RerankDecisionLayer(self.config)
        if self._layer_05 is None:
            self._layer_05 = LLMVerificationLayer(self.config)
        if self._layer_06 is None:
            self._layer_06 = PostProcessingLayer(self.config)

    def _write_stage(self, course_code: str, stage_name: str, payload: object) -> None:
        output_root = Path(self.config.output.output_dir)
        stage_dir = output_root / "_stages" / course_code
        stage_dir.mkdir(parents=True, exist_ok=True)
        output_path = stage_dir / f"{stage_name}.json"
        output_path.write_text(
            json.dumps(
                {
                    "course_code": course_code,
                    "stage": stage_name,
                    "data": _to_jsonable(payload),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def run_course(
        self,
        course_code: str,
        contract_dir: str | Path | None = None,
        course_type: CourseType = "SPECIALIZED",
    ) -> list[SkillTeacherRecord]:
        self._init_components()
        contract = Path(contract_dir or self.config.contract_dir)

        logger.info("=" * 60)
        logger.info("Pipeline START: %s (type=%s)", course_code, course_type)
        logger.info("=" * 60)

        # Layer 00: Ingestion
        try:
            course_data = load_single_course(course_code, contract)
        except Exception as e:
            logger.exception("Course %s load failed", course_code)
            self._write_stage(
                course_code,
                "layer_00_ingestion",
                {"status": "LOAD_FAILED", "error": str(e)},
            )
            raise RuntimeError(f"Course {course_code} ingestion failed") from e
            
        validation = validate_course(course_data, self.config)
        self._write_stage(
            course_code,
            "layer_00_ingestion",
            {
                "status": "VALID" if validation.is_valid else "INVALID",
                "course_data": course_data,
                "validation": validation,
            },
        )
        if not validation.is_valid:
            logger.error("Course %s invalid or blocked: %s", course_code, validation.errors)
            return []
            
        course_title = course_data.hoc_phan.ten_en or course_data.hoc_phan.ten_vi or course_code

        # Layer 005: Evidence Builder
        evidence_units = build_evidence(course_data)
        self._write_stage(course_code, "layer_005_evidence_builder", evidence_units)
        if not evidence_units:
            logger.warning("Course %s: no evidence — skipping.", course_code)
            return []

        # Layer 01: Extraction
        mentions = self._layer_01.run(evidence_units)
        self._write_stage(course_code, "layer_01_extraction", mentions)
        direct_candidates = []
        
        # Layer 02+03: Retrieval (BM25 + FAISS + RRF) with per-concept augmentation
        fused_candidates = self._layer_02.run(mentions, direct_candidates, course_code=course_code)
        self._write_stage(course_code, "layer_02_03_retrieval_fusion", fused_candidates)
        if not fused_candidates:
            logger.warning("Course %s: no candidates after retrieval.", course_code)
            return []

        # Layer 04: Reranking & Decision
        accepted, rejected = self._layer_04.run(fused_candidates, course_code, course_title, evidence_units, course_type)
        self._write_stage(
            course_code,
            "layer_04_reranking_decisions",
            {"accepted_for_verification": accepted, "rejected_or_review": rejected},
        )

        # Layer 05: LLM Verification (Hierarchical Context)
        accepted = self._layer_05.run(accepted, course_title, evidence_units, course_type=course_type)
        self._write_stage(
            course_code,
            "layer_05_llm_verification",
            {"verified_candidates": accepted},
        )

        # Layer 06-10: Post-Processing & Export
        valid_records = self._layer_06.run(accepted, course_code, course_title, course_type, evidence_units, mentions)
        self._write_stage(course_code, "layer_06_10_postprocessing_export", valid_records)

        logger.info(
            "Pipeline DONE: %s — %d records (%d skill, %d knowledge)",
            course_code,
            len(valid_records),
            sum(1 for r in valid_records if r.relation_type == "TEACHES_SKILL"),
            sum(1 for r in valid_records if r.relation_type == "TEACHES_KNOWLEDGE"),
        )
        return valid_records

    def run_all(
        self,
        contract_dir: str | Path | None = None,
        course_type: CourseType = "SPECIALIZED",
    ) -> dict[str, list[SkillTeacherRecord]]:
        contract = Path(contract_dir or self.config.contract_dir)
        courses = discover_and_load_all(contract)
        
        self._init_components()

        results: dict[str, list[SkillTeacherRecord]] = {}
        failures: list[tuple[str, Exception]] = []
        for course in courses:
            course_code = course.ma_hoc_phan
            try:
                records = self.run_course(
                    course_code=course_code,
                    contract_dir=contract,
                    course_type=course_type,
                )
                results[course_code] = records
            except Exception as exc:
                logger.exception("Pipeline failed for %s", course_code)
                results[course_code] = []
                failures.append((course_code, exc))

        logger.info(
            "Pipeline completed: %d courses, %d total records",
            len(results),
            sum(len(r) for r in results.values()),
        )
        if failures:
            failed_courses = ", ".join(course_code for course_code, _ in failures)
            raise RuntimeError(
                f"TEACHES pipeline failed for {len(failures)} courses: {failed_courses}"
            ) from failures[0][1]
        return results

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    config = PipelineConfig()
    pipeline = TeachesSkillPipeline(config)
    pipeline.run_all()
