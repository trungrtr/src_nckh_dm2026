import sys
import logging
from pathlib import Path

# Thêm thư mục 'src' vào sys.path để import
src_dir = Path(__file__).parent.parent
sys.path.insert(0, str(src_dir))

from supports_skill_pipeline.configs.pipeline_config import PipelineConfig
from supports_skill_pipeline.pipeline import SupportsSkillPipeline

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    
    config = PipelineConfig()
    
    # Path mappings for execution
    project_root = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
    
    # Set paths in config
    config.contract_dir = str(project_root / "contract" / "hoc_phan")
    config.output.output_dir = str(project_root / "data" / "03_processed" / "data_support_skill")
    config.output.review_dir = str(project_root / "data" / "03_processed" / "data_support_skill" / "_review")
    
    # Cập nhật đường dẫn tuyệt đối cho index
    config.retrieval.faiss_index_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_full.index")
    config.retrieval.faiss_metadata_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_metadata.json")
    config.retrieval.bm25_index_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "bm25" / "bm25_corpus.pkl")
    
    # Sửa đường dẫn prompt
    config.llm.prompt_template_path = str(Path(__file__).parent / "prompts" / "support_concept_extraction.txt")

    pipeline = SupportsSkillPipeline(config)
    
    print("=" * 70)
    print("Starting SUPPORTS pipeline for 36 HTTT specialized courses...")
    print("=" * 70)
    pipeline.run_all(contract_dir=config.contract_dir)

if __name__ == "__main__":
    main()
