import os
import pandas as pd
import unicodedata
import re
import json

def normalize_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    # NFC normalization for Vietnamese
    text = unicodedata.normalize('NFC', text)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', text)
    # Remove extra whitespaces
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def normalize_categorical(text):
    if pd.isna(text):
        return "unknown"
    text = str(text).lower().strip()
    return text if text else "unknown"

def main():
    input_dir = "../data_processed/01_validated"
    output_dir = "../data_processed/02_cleaned"
    mapping_dir = os.path.join(output_dir, "mappings")
    
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(mapping_dir, exist_ok=True)
    
    # Configuration
    nodes_config = {
        "HocPhan.csv": {
            "id_col": "ma_hoc_phan",
            "text_cols": ["mo_ta_tom_tat_en", "mo_ta_tom_tat_vi", "ten_en", "ten_vi"], # first is main, rest are fallbacks
            "cat_cols": ["loai_hoc_phan"],
            "num_cols": ["so_tin_chi_tong", "hoc_ky_goi_y"],
            "drop_cols": []
        },
        "CLO.csv": {
            "id_col": "clo_id",
            "text_cols": ["noi_dung_en", "noi_dung_vi"],
            "cat_cols": ["muc_do", "pi_so"],
            "num_cols": [],
            "drop_cols": []
        },
        "MucTieuHocPhan.csv": {
            "id_col": "mucTieu_id",
            "text_cols": ["noi_dung_en", "noi_dung_vi"],
            "cat_cols": ["loai_muc_tieu"],
            "num_cols": [],
            "drop_cols": []
        },
        "Bai.csv": {
            "id_col": "lesson_id",
            "text_cols": ["noi_dung_tom_tat_en", "noi_dung_tom_tat_vi", "ten_bai_en", "ten_bai_vi"],
            "cat_cols": [],
            "num_cols": ["so_thu_tu"],
            "drop_cols": []
        },
        "ConceptTag.csv": {
            "id_col": "normalized",
            "text_cols": ["text"],
            "cat_cols": ["loai"],
            "num_cols": [],
            "drop_cols": []
        },
        "KyNangESCO.csv": {
            "id_col": "skill_uri",
            "text_cols": [], # Will handle custom concat for this
            "cat_cols": ["concept_type", "skill_type", "reuse_level", "status", "uniskill_domain"],
            "num_cols": [],
            "drop_cols": ["modified_date", "in_scheme", "domain_reason"]
        }
    }
    
    global_id_mappings = {}
    
    # --- Load valid components for cascading filter ---
    hp_path = os.path.join(input_dir, "HocPhan.csv")
    has_lesson_path = os.path.join(input_dir, "rel_HAS_LESSON.csv")
    has_clo_path = os.path.join(input_dir, "rel_HAS_CLO.csv")
    has_obj_path = os.path.join(input_dir, "rel_HAS_OBJECTIVE.csv")

    EXCLUDE_PATTERNS = [
        # Thể chất & thể thao
        r'thể dục', r'thể chất', r'bơi', r'aerobic', r'pencak', r'đá cầu', r'bóng ném',
        r'bóng đá', r'bóng chuyền', r'bóng bàn', r'bóng rổ', r'cầu lông', r'cầu mây',
        r'tennis', r'futsal', r'pickleball', r'karate', r'võ', r'khiêu vũ', r'yoga',
        r'taekwondo', r'chạy', r'điền kinh',
        # Ngôn ngữ, các loại tiếng (ngoại ngữ)
        r'tiếng anh', r'tiếng pháp', r'tiếng nhật', r'tiếng trung', r'tiếng hàn',
        r'tiếng đức', r'tiếng nga', r'ngoại ngữ',
        # Âm nhạc, nghệ thuật, mỹ thuật
        r'âm nhạc', r'nghệ thuật', r'mỹ thuật', r'hội họa', r'điêu khắc',
        # Quốc phòng, an ninh, quân sự (tránh nhầm với "an ninh mạng")
        r'quốc phòng', r'quân sự', r'chiến đấu bộ binh', r'chiến thuật bộ binh', r'qp&an',
        # Triết học, chính trị, pháp luật
        r'triết học', r'pháp luật', r'chủ nghĩa xã hội', r'lịch sử đảng',
        r'tư tưởng hồ chí minh', r'kinh tế chính trị',
        # Đồ án và khóa luận tốt nghiệp
        r'đồ án', r'đồ an', r'khóa luận', r'khoá luận', r'tốt nghiệp',
    ]
    EXCLUDE_PREFIXES = ('PE', 'FL', 'SL', 'DC', 'LP')

    def is_excluded_course(row):
        ma = str(row.get('ma_hoc_phan', '')).strip().upper()
        ten_vi = normalize_text(str(row.get('ten_vi', ''))).lower()
        ten_en = normalize_text(str(row.get('ten_en', ''))).lower()
        for pfx in EXCLUDE_PREFIXES:
            if ma.startswith(pfx):
                return True
        for pat in EXCLUDE_PATTERNS:
            if re.search(pat, ten_vi) or re.search(pat, ten_en):
                return True
        return False

    valid_course_ids = set()
    valid_lesson_ids = set()
    valid_clo_ids = set()
    valid_obj_ids = set()

    if os.path.exists(hp_path):
        df_hp_raw = pd.read_csv(hp_path)
        kept_hp = df_hp_raw[~df_hp_raw.apply(is_excluded_course, axis=1)]
        valid_course_ids = set(kept_hp['ma_hoc_phan'].astype(str))

        if os.path.exists(has_lesson_path):
            df_hl = pd.read_csv(has_lesson_path)
            valid_lesson_ids = set(df_hl[df_hl['source_id'].astype(str).isin(valid_course_ids)]['target_id'].astype(str))
        if os.path.exists(has_clo_path):
            df_hc = pd.read_csv(has_clo_path)
            valid_clo_ids = set(df_hc[df_hc['source_id'].astype(str).isin(valid_course_ids)]['target_id'].astype(str))
        if os.path.exists(has_obj_path):
            df_ho = pd.read_csv(has_obj_path)
            valid_obj_ids = set(df_ho[df_ho['source_id'].astype(str).isin(valid_course_ids)]['target_id'].astype(str))

    print("--- 1. Processing Nodes ---")
    for file_name, config in nodes_config.items():
        file_path = os.path.join(input_dir, file_name)
        if not os.path.exists(file_path):
            print(f"Skipping {file_name} (not found)")
            continue
            
        df = pd.read_csv(file_path)
        
        # --- Lọc bỏ các môn không thuộc phạm vi đào tạo IT/chuyên ngành ---
        if file_name == "HocPhan.csv":
            initial_count = len(df)
            mask = df['ma_hoc_phan'].astype(str).isin(valid_course_ids)
            df = df[mask].reset_index(drop=True)
            print(f"  [Filter] Removed {initial_count - len(df)} excluded courses. Remaining: {len(df)}")
        elif file_name == "Bai.csv" and valid_lesson_ids:
            initial_count = len(df)
            df = df[df['lesson_id'].astype(str).isin(valid_lesson_ids)].reset_index(drop=True)
            print(f"  [Filter] Removed {initial_count - len(df)} lessons of excluded courses. Remaining: {len(df)}")
        elif file_name == "CLO.csv" and valid_clo_ids:
            initial_count = len(df)
            df = df[df['clo_id'].astype(str).isin(valid_clo_ids)].reset_index(drop=True)
            print(f"  [Filter] Removed {initial_count - len(df)} CLOs of excluded courses. Remaining: {len(df)}")
        elif file_name == "MucTieuHocPhan.csv" and valid_obj_ids:
            initial_count = len(df)
            df = df[df['mucTieu_id'].astype(str).isin(valid_obj_ids)].reset_index(drop=True)
            print(f"  [Filter] Removed {initial_count - len(df)} objectives of excluded courses. Remaining: {len(df)}")
            
        print(f"Processing {file_name} ({len(df)} rows)")
        
        # Drop columns
        for col in config["drop_cols"]:
            if col in df.columns:
                df = df.drop(columns=[col])
                
        # Custom KyNangESCO text concat
        if file_name == "KyNangESCO.csv":
            def concat_esco_text(row):
                parts = []
                for c in ["preferred_label", "description", "alternative_labels", "hidden_labels"]:
                    if c in row and not pd.isna(row[c]):
                        parts.append(str(row[c]))
                return " ".join(parts)
            df["text_feature"] = df.apply(concat_esco_text, axis=1)
            df["text_feature"] = df["text_feature"].apply(normalize_text)
            df["is_missing_desc"] = (df["text_feature"] == "").astype(int)
        
        # General Text Fallback
        elif len(config["text_cols"]) > 0:
            main_col = config["text_cols"][0]
            fallbacks = config["text_cols"][1:]
            
            # Create the 'text_feature' column
            def get_text(row):
                for col in [main_col] + fallbacks:
                    if col in row and not pd.isna(row[col]) and str(row[col]).strip() != "":
                        return str(row[col])
                return ""
                
            df["text_feature"] = df.apply(get_text, axis=1)
            df["text_feature"] = df["text_feature"].apply(normalize_text)
            
            # Flag missing primary text
            if main_col in df.columns:
                df["is_missing_desc"] = (df[main_col].isna() | (df[main_col].astype(str).str.strip() == "")).astype(int)
            else:
                df["is_missing_desc"] = 1
                
        # Categorical normalization
        for col in config["cat_cols"]:
            if col in df.columns:
                df[col] = df[col].apply(normalize_categorical)
                
        # Numeric normalization (Min-Max)
        for col in config["num_cols"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
                # Impute missing with median
                median_val = df[col].median()
                df[f"is_missing_{col}"] = df[col].isna().astype(int)
                df[col] = df[col].fillna(median_val)
                
                # Min-max scale
                min_val = df[col].min()
                max_val = df[col].max()
                if max_val > min_val:
                    df[col] = (df[col] - min_val) / (max_val - min_val)
                else:
                    df[col] = 0.0

        # Build ID mapping
        id_col = config["id_col"]
        if id_col in df.columns:
            # Sort to ensure consistent indexing
            df = df.sort_values(id_col).reset_index(drop=True)
            mapping = {str(orig_id): idx for idx, orig_id in enumerate(df[id_col])}
            
            mapping_file = os.path.join(mapping_dir, f"{file_name.replace('.csv', '')}_mapping.json")
            with open(mapping_file, "w", encoding="utf-8") as f:
                json.dump(mapping, f, ensure_ascii=False, indent=2)
                
            global_id_mappings.update(mapping)
            
            # Replace original ID with mapped integer index
            df["node_index"] = df[id_col].astype(str).map(mapping)
            
        # Export
        out_path = os.path.join(output_dir, file_name)
        df.to_csv(out_path, index=False)

    print("\n--- 2. Processing Edges ---")
    import glob
    edge_files = glob.glob(os.path.join(input_dir, "rel_*.csv"))
    
    edge_drop_cols = ["retrieval_score", "validation_confidence"]
    edge_cat_cols = ["role", "confidence", "pipeline_source"]
    
    for file_path in edge_files:
        file_name = os.path.basename(file_path)
        df = pd.read_csv(file_path)
        
        # Drop leakage columns
        for col in edge_drop_cols:
            if col in df.columns:
                df = df.drop(columns=[col])
                
        # Normalize edge categorical attributes
        for col in edge_cat_cols:
            if col in df.columns:
                df[col] = df[col].apply(normalize_categorical)
                
        # Map source_id and target_id to integer indices
        if 'source_id' in df.columns and 'target_id' in df.columns:
            df['source_index'] = df['source_id'].astype(str).map(global_id_mappings)
            df['target_index'] = df['target_id'].astype(str).map(global_id_mappings)
            
            # Drop rows where mapping failed (just in case, though step 1 handled referential integrity)
            missing_mapping = df['source_index'].isna() | df['target_index'].isna()
            if missing_mapping.any():
                print(f"WARNING: {file_name} has {missing_mapping.sum()} edges with unmapped IDs. Dropping them.")
                df = df[~missing_mapping]
                
            df['source_index'] = df['source_index'].astype(int)
            df['target_index'] = df['target_index'].astype(int)
            
        out_path = os.path.join(output_dir, file_name)
        df.to_csv(out_path, index=False)
        print(f"Processed {file_name} ({len(df)} edges)")
        
    print("\nDone! Cleaned files and index mappings saved to data_processed/02_cleaned")

if __name__ == "__main__":
    main()
