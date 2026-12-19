"""Phase 1 Pipeline: Extract Concepts from Syllabi.
Reads Raw JSON -> Extracts Mentions -> Deduplicates -> Outputs Extracted Concepts.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[5] / ".env")

from .configs.pipeline_config import PipelineConfig
from .models.schemas import CourseType, ExtractedConcept

from .layers.layer_00_ingestion import load_single_course, validate_course, discover_and_load_all
from .layers.layer_005_evidence_builder import build_evidence
from .layers.layer_01_extraction import LLMExtractor

logger = logging.getLogger(__name__)

class TeachesSkillPipelineExtract:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self._layer_01: LLMExtractor | None = None
        
        # Thư mục lưu dữ liệu trung gian
        self.output_dir = Path("data/03_processed/extracted_concepts")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _init_components(self) -> None:
        if self._layer_01 is None:
            self._layer_01 = LLMExtractor(self.config)

    def run_course(
        self,
        course_code: str,
        contract_dir: str | Path | None = None,
        course_type: CourseType = "SPECIALIZED",
    ) -> list[ExtractedConcept]:
        self._init_components()
        contract = Path(contract_dir or self.config.contract_dir)

        logger.info("=" * 60)
        logger.info("Phase 1 - EXTRACT START: %s (type=%s)", course_code, course_type)
        logger.info("=" * 60)

        try:
            course_data = load_single_course(course_code, contract)
        except Exception as e:
            logger.error("Course %s load failed: %s", course_code, e)
            return []
            
        validation = validate_course(course_data, self.config)
        if not validation.is_valid:
            logger.error("Course %s invalid or blocked: %s", course_code, validation.errors)
            return []
            
        course_title = course_data.hoc_phan.ten_en or course_data.hoc_phan.ten_vi or course_code

        evidence_units = build_evidence(course_data)
        if not evidence_units:
            logger.warning("Course %s: no evidence.", course_code)
            return []

        # Chạy trích xuất
        mentions = self._layer_01.run(evidence_units)
        
        # Gộp trùng (Deduplication) theo concept_text
        concept_map: dict[str, ExtractedConcept] = {}
        for m in mentions:
            text_lower = m.text.lower().strip()
            if not text_lower:
                continue
                
            evidence = {
                "evidence_id": m.evidence_id,
                "source_text": m.source_text,
                "source": m.source
            }
            
            if text_lower not in concept_map:
                concept_map[text_lower] = ExtractedConcept(
                    course_code=course_code,
                    course_title=course_title,
                    course_type=course_type,
                    concept_text=text_lower,
                    role="teach", # Mặc định pipeline này là teach
                    evidence_mentions=[evidence]
                )
            else:
                concept_map[text_lower].evidence_mentions.append(evidence)

        concepts = list(concept_map.values())
        
        # Lưu file trung gian
        output_file = self.output_dir / f"{course_code}_extracted_concepts.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump([c.to_dict() for c in concepts], f, ensure_ascii=False, indent=2)
            
        logger.info("Phase 1 DONE: %s - Trích xuất được %d concepts duy nhất.", course_code, len(concepts))
        return concepts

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
    pipeline = TeachesSkillPipelineExtract(config)
    pipeline.run_all()
