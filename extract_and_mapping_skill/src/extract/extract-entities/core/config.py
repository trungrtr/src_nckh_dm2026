import os
from pathlib import Path

# Thư mục gốc của project pipeline-data
BASE_DIR = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill")

# ── INPUT PATHS ──────────────────────────────────────────────────────────────
# 1. Contract data (GĐ1)
CONTRACT_DIR = BASE_DIR / "src" / "contract"
CONTRACT_CTDT_DIR = CONTRACT_DIR / "ctdt"
CONTRACT_HOCPHAN_DIR = CONTRACT_DIR / "hoc_phan"

# 2. ESCO data (GĐ2)
ESCO_ZIP_PATH = BASE_DIR / "data/raw/raw_files" / "ESCO dataset - v1.2.1 - classification - en - csv.zip"
ESCO_SKILLS_CSV = BASE_DIR / "data/intermediate/esco_data" / "skills.csv"
ESCO_ROLES_CSV = BASE_DIR / "data/intermediate/esco_data" / "occupations.csv" 

# 3. Mappings (GĐ3)
M4_DIR = BASE_DIR / "data" / "03_processed" / "data_teaches_B"
M5_DIR = BASE_DIR / "data" / "03_processed" / "data_support_skill"
ESCO_META_PATH = Path(r"d:\NCKH_2026\src\pipeline-data\data\02_intermediate\esco_filtered\v1\faiss\esco_metadata.json")

# ── OUTPUT PATHS ─────────────────────────────────────────────────────────────
CSV_OUTPUT_DIR = Path(r"d:\NCKH_2026\src\final_kg_export_data")
CSV_OUTPUT_DIR_LOCAL = BASE_DIR / "src" / "extract" / "extract-entities" / "output_csv"

# ── NEO4J CONFIGS ────────────────────────────────────────────────────────────
ARRAY_SEP = ";" # Ký tự phân cách cho mảng (vd: pi_so)
