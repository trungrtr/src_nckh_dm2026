import os
import sys
import time
import logging
from pathlib import Path
from dotenv import load_dotenv

# Reconfigure stdout for UTF-8 on Windows
sys.stdout.reconfigure(encoding='utf-8')

# Root directory of this specialized HTTT project
PROJECT_ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
load_dotenv(PROJECT_ROOT / ".env")

# Setup sys.path
TEACHES_SRC = PROJECT_ROOT / "src" / "transform" / "esco-skill-mapping" / "src"
EXTRACT_ENTITIES_SRC = PROJECT_ROOT / "src" / "extract" / "extract-entities"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"

for p in [str(TEACHES_SRC), str(EXTRACT_ENTITIES_SRC), str(SCRIPTS_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("HTTT_Pipeline")

def run_stage_1_teaches():
    logger.info("=" * 70)
    logger.info("GIAI ĐOẠN 1: CHẠY TEACHES-SKILL PIPELINE CHO 14 MÔN CHUYÊN NGÀNH (II.4)")
    logger.info("=" * 70)
    
    from teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig
    from teaches_skill_pipeline_B.pipeline import TeachesSkillPipeline
    
    config = PipelineConfig()
    config.contract_dir = str(PROJECT_ROOT / "contract")
    config.output.output_dir = str(PROJECT_ROOT / "data" / "03_processed" / "data_teaches_B")
    
    # Path to intermediate ESCO indices
    config.retrieval.faiss_index_path = str(PROJECT_ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_full.index")
    config.retrieval.faiss_metadata_path = str(PROJECT_ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_metadata.json")
    config.retrieval.bm25_index_path = str(PROJECT_ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1" / "bm25" / "bm25_corpus.pkl")
    config.extraction.cache_dir = str(PROJECT_ROOT / "cache" / "extraction")
    
    pipeline = TeachesSkillPipeline(config)
    results = pipeline.run_all()
    logger.info(f"Giai đoạn 1 hoàn thành: {len(results)} học phần được xử lý.")
    return results

def run_stage_2_supports():
    logger.info("=" * 70)
    logger.info("GIAI ĐOẠN 2: CHẠY SUPPORTS-SKILL PIPELINE CHO 14 MÔN CHUYÊN NGÀNH (II.4)")
    logger.info("=" * 70)
    
    from supports_skill_pipeline.configs.pipeline_config import PipelineConfig
    from supports_skill_pipeline.pipeline import SupportsSkillPipeline
    
    config = PipelineConfig()
    config.contract_dir = str(PROJECT_ROOT / "contract" / "hoc_phan")
    config.output.output_dir = str(PROJECT_ROOT / "data" / "03_processed" / "data_support_skill")
    config.output.review_dir = str(PROJECT_ROOT / "data" / "03_processed" / "data_support_skill" / "_review")
    
    config.retrieval.faiss_index_path = str(PROJECT_ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_full.index")
    config.retrieval.faiss_metadata_path = str(PROJECT_ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_metadata.json")
    config.retrieval.bm25_index_path = str(PROJECT_ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1" / "bm25" / "bm25_corpus.pkl")
    config.llm.prompt_template_path = str(TEACHES_SRC / "supports_skill_pipeline" / "prompts" / "support_concept_extraction.txt")
    
    pipeline = SupportsSkillPipeline(config)
    pipeline.run_all(contract_dir=config.contract_dir)
    logger.info("Giai đoạn 2 hoàn thành.")

def run_stage_3_kg_export():
    logger.info("=" * 70)
    logger.info("GIAI ĐOẠN 3: XUẤT THỰC THỂ & QUAN HỆ SANG CSV CHO KNOWLEDGE GRAPH")
    logger.info("=" * 70)
    
    # Run main from extract-entities
    from main import main as run_kg_export
    run_kg_export()
    logger.info("Giai đoạn 3 hoàn thành: Đã xuất các file CSV vào data/export/final_kg_export/")

def run_stage_4_evaluation():
    logger.info("=" * 70)
    logger.info("GIAI ĐOẠN 4: ĐÁNH GIÁ HIỆU NĂNG TRÊN TẬP BENCHMARK CHUYÊN NGÀNH HTTT")
    logger.info("=" * 70)
    
    from evaluate_specialized_benchmark import evaluate
    evaluate()

def run_stage_5_variance_comparison():
    logger.info("=" * 70)
    logger.info("GIAI ĐOẠN 5: ĐO LƯỜNG ĐỘ LỆCH (VARIANCE & DIVERGENCE) VỚI RUN 1")
    logger.info("=" * 70)
    
    from compare_runs import compare_runs
    dir1 = PROJECT_ROOT / "runs" / "run_1" / "final_kg_export"
    dir2 = PROJECT_ROOT / "data" / "export" / "final_kg_export"
    if dir1.exists() and dir2.exists():
        compare_runs(dir1, dir2)
    else:
        logger.warning(f"Không tìm thấy thư mục để so sánh: {dir1} hoặc {dir2}")

def main():
    start_time = time.time()
    logger.info("BẮT ĐẦU TOÀN BỘ QUY TRÌNH CHO 1 CTDT HTTT (14 HỌC PHẦN CHUYÊN NGÀNH II.4)...")
    
    # 1. Teaches pipeline
    run_stage_1_teaches()
    
    # 2. Supports pipeline
    run_stage_2_supports()
    
    # 3. Knowledge Graph Export
    run_stage_3_kg_export()
    
    # 4. Evaluation
    run_stage_4_evaluation()
    
    # 5. Variance comparison with Run 1
    run_stage_5_variance_comparison()
    
    elapsed = time.time() - start_time
    logger.info("=" * 70)
    logger.info(f"HOÀN TẤT TOÀN BỘ PIPELINE TRONG {elapsed:.1f} GIÂY ({elapsed/60:.2f} PHÚT)!")
    logger.info("=" * 70)

if __name__ == "__main__":
    main()
