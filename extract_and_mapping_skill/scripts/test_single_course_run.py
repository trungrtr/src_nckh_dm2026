import sys
from pathlib import Path
import logging

sys.stdout.reconfigure(encoding='utf-8')
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

# Add teachingskill pipeline src
pipeline_src = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\src\transform\esco-skill-mapping\src")
if str(pipeline_src) not in sys.path:
    sys.path.insert(0, str(pipeline_src))

from dotenv import load_dotenv
load_dotenv(Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\.env"))

from teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig
from teaches_skill_pipeline_B.pipeline import TeachesSkillPipeline

def test_run():
    config = PipelineConfig()
    
    # Input contract directory
    config.contract_dir = r"d:\NCKH_2026\src\extract_and_mapping_skill\src\contract"
    
    # Output directory for test
    test_out = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\data\03_processed\data_teaches_B_test")
    config.output.output_dir = str(test_out)
    
    # Pre-built indexes
    config.retrieval.faiss_index_path = r"d:\NCKH_2026\src\pipeline-data\data\02_intermediate\esco_filtered\v1\faiss\esco_full.index"
    config.retrieval.faiss_metadata_path = r"d:\NCKH_2026\src\pipeline-data\data\02_intermediate\esco_filtered\v1\faiss\esco_metadata.json"
    config.retrieval.bm25_index_path = r"d:\NCKH_2026\src\pipeline-data\data\02_intermediate\esco_filtered\v1\bm25\bm25_corpus.pkl"
    
    pipeline = TeachesSkillPipeline(config)
    print("Testing pipeline on course SC6014 (Cơ sở dữ liệu)...")
    records = pipeline.run_course("SC6014")
    print(f"SUCCESS: Extracted {len(records)} verified records for SC6014!")
    for r in records[:5]:
        print(f"  - [{r.relation_type}] {r.preferred_label} (tier={r.tier}, conf={r.confidence:.3f})")

if __name__ == "__main__":
    test_run()
