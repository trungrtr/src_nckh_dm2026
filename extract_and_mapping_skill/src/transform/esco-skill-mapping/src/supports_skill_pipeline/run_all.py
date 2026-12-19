import sys
import logging
from pathlib import Path

# Thêm thư mục 'src' vào sys.path để import
src_dir = Path(__file__).parent.parent
sys.path.insert(0, str(src_dir))

from supports_skill_pipeline.configs.pipeline_config import PipelineConfig
from supports_skill_pipeline.pipeline import SupportsSkillPipeline

def main():
    logging.basicConfig(level=logging.INFO)
    
    config = PipelineConfig()
    
    # Path mappings for execution
    base_dir = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\src\transform\esco-skill-mapping")
    project_root = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill")
    
    # Set paths in config
    config.contract_dir = str(project_root / "data" / "01_raw" / "contract_httt" / "hoc_phan")
    config.output.output_dir = str(project_root / "data" / "03_processed" / "data_support_skill_httt")
    config.output.review_dir = str(project_root / "data" / "03_processed" / "data_support_skill_httt" / "_review")
    
    # Cập nhật đường dẫn tuyệt đối cho index
    config.retrieval.faiss_index_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_full.index")
    config.retrieval.faiss_metadata_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_metadata.json")
    config.retrieval.bm25_index_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "bm25" / "bm25_corpus.pkl")
    
    # Sửa đường dẫn prompt
    config.llm.prompt_template_path = str(Path(__file__).parent / "prompts" / "support_concept_extraction.txt")

    pipeline = SupportsSkillPipeline(config)
    
    print("Starting supports_skill_pipeline for ALL courses...")
    pipeline.run_all(contract_dir=config.contract_dir)

if __name__ == "__main__":
    main()
