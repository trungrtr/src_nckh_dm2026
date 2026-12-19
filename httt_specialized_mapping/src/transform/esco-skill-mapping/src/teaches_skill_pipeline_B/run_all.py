import sys
import logging
from pathlib import Path

# Thêm thư mục 'src' vào sys.path để import teaches_skill_pipeline_B như một package
src_dir = Path(__file__).parent.parent
sys.path.insert(0, str(src_dir))

from teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig
from teaches_skill_pipeline_B.pipeline import TeachesSkillPipeline

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    
    config = PipelineConfig()
    
    # Path mappings for execution
    project_root = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
    
    # Set paths in config
    config.contract_dir = str(project_root / "contract")
    config.output.output_dir = str(project_root / "data" / "03_processed" / "data_teaches_B")
    
    # Cập nhật đường dẫn tuyệt đối cho index
    config.retrieval.faiss_index_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_full.index")
    config.retrieval.faiss_metadata_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "faiss" / "esco_metadata.json")
    config.retrieval.bm25_index_path = str(project_root / "data" / "02_intermediate" / "esco_filtered" / "v1" / "bm25" / "bm25_corpus.pkl")
    config.extraction.cache_dir = str(project_root / "cache" / "extraction")
    
    pipeline = TeachesSkillPipeline(config)
    
    print("=" * 70)
    print("Starting TEACHES pipeline for 36 HTTT specialized courses...")
    print("=" * 70)
    pipeline.run_all()

if __name__ == "__main__":
    main()
