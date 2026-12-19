"""Phase 2 Pipeline: Map Extracted Concepts to ESCO.
Reads Extracted Concepts JSON -> Hybrid Retrieval -> Reranking -> Verification -> Output KG CSVs.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[5] / ".env")

from .configs.pipeline_config import PipelineConfig
from .models.schemas import CourseType, SkillTeacherRecord, RawMention

from .layers.layer_00_ingestion import load_single_course, validate_course, discover_and_load_all
from .layers.layer_005_evidence_builder import build_evidence
from .layers.layer_02_retrieval import RetrievalLayer
from .layers.layer_04_reranking import RerankDecisionLayer
from .layers.layer_05_llm_verification import LLMVerificationLayer
from .layers.layer_06_to_10 import PostProcessingLayer

logger = logging.getLogger(__name__)

class TeachesSkillPipelineMap:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self._layer_02: RetrievalLayer | None = None
        self._layer_04: RerankDecisionLayer | None = None
        self._layer_05: LLMVerificationLayer | None = None
        self._layer_06: PostProcessingLayer | None = None
        
        self.input_dir = Path("data/03_processed/extracted_concepts")

    def _init_components(self) -> None:
        if self._layer_02 is None:
            self._layer_02 = RetrievalLayer(self.config)
        if self._layer_04 is None:
            self._layer_04 = RerankDecisionLayer(self.config)
        if self._layer_05 is None:
            self._layer_05 = LLMVerificationLayer(self.config)
        if self._layer_06 is None:
            self._layer_06 = PostProcessingLayer(self.config)

    def run_course(
        self,
        course_code: str,
        contract_dir: str | Path | None = None,
        course_type: CourseType = "SPECIALIZED",
    ) -> list[SkillTeacherRecord]:
        self._init_components()
        contract = Path(contract_dir or self.config.contract_dir)

        logger.info("=" * 60)
        logger.info("Phase 2 - MAPPING START: %s (type=%s)", course_code, course_type)
        logger.info("=" * 60)
        
        # Load concepts từ file trung gian
        input_file = self.input_dir / f"{course_code}_extracted_concepts.json"
        if not input_file.exists():
            logger.error("Không tìm thấy file %s. Hãy chạy Phase 1 (Extract) trước.", input_file)
            return []
            
        with open(input_file, 'r', encoding='utf-8') as f:
            concepts_data = json.load(f)

        # Build lại RawMentions từ Concepts
        mentions = []
        for c in concepts_data:
            for ev in c.get("evidence_mentions", []):
                mentions.append(RawMention(
                    text=c["concept_text"],
                    evidence_id=ev["evidence_id"],
                    source=ev["source"],
                    source_text=ev.get("source_text", "")
                ))

        # Re-build evidence_units (rất nhanh, không tốn API) để layer 04, 05 có text context
        course_data = load_single_course(course_code, contract)
        course_title = course_data.hoc_phan.ten_en or course_data.hoc_phan.ten_vi or course_code
        evidence_units = build_evidence(course_data)
        
        direct_candidates = []
        
        # Layer 02+03: Retrieval
        fused_candidates = self._layer_02.run(mentions, direct_candidates)
        if not fused_candidates:
            logger.warning("Course %s: no candidates after retrieval.", course_code)
            return []

        # Layer 04: Reranking & Decision
        accepted, rejected = self._layer_04.run(fused_candidates, course_code, course_title, evidence_units, course_type)

        # Layer 05: LLM Verification (Hierarchical Context)
        accepted = self._layer_05.run(accepted, course_title, evidence_units, course_type=course_type)

        # Layer 06-10: Post-Processing & Export
        valid_records = self._layer_06.run(accepted, course_code, course_title, course_type, evidence_units, mentions)

        logger.info(
            "Phase 2 DONE: %s — %d records (%d skill, %d knowledge)",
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
    ):
        contract = Path(contract_dir or self.config.contract_dir)
        courses = discover_and_load_all(contract)
        
        self._init_components()

        results = {}
        for course in courses:
            course_code = course.ma_hoc_phan
            try:
                results[course_code] = self.run_course(course_code, contract, course_type)
            except Exception:
                logger.exception("Pipeline failed for %s", course_code)
                
        return results

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    config = PipelineConfig()
    pipeline = TeachesSkillPipelineMap(config)
    pipeline.run_all()
