import os
import json
import yaml
import torch
import pandas as pd
import numpy as np
from torch_geometric.data import HeteroData
from sentence_transformers import SentenceTransformer
from sklearn.preprocessing import OneHotEncoder

def load_config():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def build_text_features(df, ntype, model):
    texts = []
    for _, row in df.iterrows():
        text = ""
        if ntype == "HocPhan":
            ten = str(row.get('ten_en', row.get('ten_vi', '')))
            mota = str(row.get('mo_ta_tom_tat_en', ''))
            text = f"{ten}. {mota}".strip()
        elif ntype in ["KyNangESCO", "NgheNghiepESCO"]:
            label = str(row.get('preferred_label', ''))
            desc = str(row.get('description', ''))
            text = f"{label}. {desc}".strip()
        elif ntype == "CLO":
            text = str(row.get('noi_dung_en', row.get('noi_dung_vi', '')))
        elif ntype == "MucTieuHocPhan":
            loai = str(row.get('loai_muc_tieu', ''))
            prefix_map = {
                "KIEN_THUC": "Knowledge objective: ",
                "KY_NANG": "Skill objective: ",
                "TU_CHU": "Autonomy objective: "
            }
            desc = str(row.get('noi_dung_en', row.get('noi_dung_vi', '')))
            text = f"{prefix_map.get(loai, '')}{desc}".strip()
        elif ntype == "Bai":
            text = str(row.get('ten_bai_en', row.get('ten_bai_vi', '')))
        elif ntype == "ConceptTag":
            text = str(row.get('text', ''))
        else:
            text = "Unknown node"
        
        # Fallback if empty
        if text.strip() == "" or text.strip() == ".":
            text = f"{ntype} node"
        texts.append(text)
    
    print(f"  Encoding {len(texts)} {ntype} text features (SBERT)...")
    embeddings = model.encode(texts, convert_to_tensor=True, show_progress_bar=True)
    return embeddings.cpu()


def build_structured_features(df, ntype):
    """
    Trích xuất đặc trưng cấu trúc (Categorical + Numeric) cho từng loại node.
    Kiến trúc lấy cảm hứng từ COMPGCN (Multimodal Feature Extraction).
    """
    # Cấu hình đặc trưng cấu trúc cho từng loại node
    nodes_config = {
        "HocPhan": {
            "cat_cols": ["loai_hoc_phan"],
            "num_cols": ["so_tin_chi_tong", "hoc_ky_goi_y", 
                         "is_missing_desc", "is_missing_so_tin_chi_tong", "is_missing_hoc_ky_goi_y"]
        },
        "KyNangESCO": {
            "cat_cols": ["skill_type", "reuse_level"],
            "num_cols": ["is_missing_desc"]
        },
        "NgheNghiepESCO": {
            "cat_cols": [],
            "num_cols": []
        },
        "CLO": {
            "cat_cols": ["muc_do", "pi_so"],
            "num_cols": ["is_missing_desc"]
        },
        "MucTieuHocPhan": {
            "cat_cols": ["loai_muc_tieu"],
            "num_cols": ["is_missing_desc"]
        },
        "Bai": {
            "cat_cols": [],
            "num_cols": ["so_thu_tu", "is_missing_desc", "is_missing_so_thu_tu"]
        },
        "ConceptTag": {
            "cat_cols": ["loai"],
            "num_cols": ["is_missing_desc"]
        }
    }
    
    config = nodes_config.get(ntype, {"cat_cols": [], "num_cols": []})
    feature_parts = []
    
    # 1. Categorical Features (One-Hot Encoding)
    for col in config["cat_cols"]:
        if col in df.columns:
            values = df[[col]].fillna("unknown").astype(str).values
            ohe = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
            encoded = ohe.fit_transform(values)
            feature_parts.append(torch.tensor(encoded, dtype=torch.float32))
            print(f"    One-Hot '{col}': {encoded.shape[1]} dims ({ohe.categories_[0].tolist()})")
    
    # 2. Numeric Features (đã chuẩn hóa sẵn trong dữ liệu raw)
    num_cols = [c for c in config["num_cols"] if c in df.columns]
    if num_cols:
        num_data = df[num_cols].fillna(0.0).astype(float).values
        feature_parts.append(torch.tensor(num_data, dtype=torch.float32))
        print(f"    Numeric: {len(num_cols)} dims ({num_cols})")
    
    if feature_parts:
        structured = torch.cat(feature_parts, dim=1)
        print(f"    Total structured features: {structured.shape[1]} dims")
        return structured
    else:
        return None


def main():
    config = load_config()
    raw_dir = config['data']['raw_dir']
    processed_dir = config['data']['processed_dir']
    embeddings_dir = config['data']['embeddings_dir']
    supports_scale = config['data']['supports_scale']
    
    os.makedirs(processed_dir, exist_ok=True)
    os.makedirs(embeddings_dir, exist_ok=True)
    
    data = HeteroData()
    id_mappings = {}
    feature_dims = {}  # Lưu chiều feature thực tế của từng node type
    
    # 1. Load SentenceTransformer
    print("Loading SentenceTransformer model...")
    sbert_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    
    # 2. Process Nodes (Multimodal Feature Extraction)
    print("\n--- 1. Processing Nodes (Multimodal Features) ---")
    node_configs = {
        "HocPhan": {"file": "HocPhan.csv", "id_col": "ma_hoc_phan"},
        "KyNangESCO": {"file": "KyNangESCO.csv", "id_col": "skill_uri"},
        "NgheNghiepESCO": {"file": "NgheNghiepESCO.csv", "id_col": "occupation_uri"},
        "CLO": {"file": "CLO.csv", "id_col": "clo_id"},
        "MucTieuHocPhan": {"file": "MucTieuHocPhan.csv", "id_col": "mucTieu_id"},
        "Bai": {"file": "Bai.csv", "id_col": "lesson_id"},
        "ConceptTag": {"file": "ConceptTag.csv", "id_col": "normalized"}
    }
    
    for ntype, ncfg in node_configs.items():
        filepath = os.path.join(raw_dir, ncfg["file"])
        if not os.path.exists(filepath):
            print(f"WARNING: File {filepath} not found! Skipping {ntype}.")
            continue
            
        df = pd.read_csv(filepath)
        id_col = ncfg["id_col"]
        
        # Mapping: original_id -> integer index
        mapping = {str(orig_id): idx for idx, orig_id in enumerate(df[id_col])}
        id_mappings[ntype] = mapping
        
        print(f"\n[{ntype}] Processing {len(mapping)} nodes...")
        
        # A. Build Text Features (SBERT 384-dim)
        text_tensor = build_text_features(df, ntype, sbert_model)
        
        # B. Build Structured Features (One-Hot + Numeric)
        struct_tensor = build_structured_features(df, ntype)
        
        # C. Concatenate: [SBERT 384] + [Structured N] = [384+N] dim
        if struct_tensor is not None:
            x_tensor = torch.cat([text_tensor, struct_tensor], dim=1)
            print(f"  Final feature: SBERT({text_tensor.shape[1]}) + Structured({struct_tensor.shape[1]}) = {x_tensor.shape[1]} dims")
        else:
            x_tensor = text_tensor
            print(f"  Final feature: SBERT-only = {x_tensor.shape[1]} dims")
        
        data[ntype].x = x_tensor
        feature_dims[ntype] = x_tensor.shape[1]
        print(f"  [OK] Loaded {ntype}: {len(mapping)} nodes, Shape: {x_tensor.shape}")

    # Lưu feature_dims vào file để model đọc
    feature_dims_path = os.path.join(processed_dir, "feature_dims.json")
    with open(feature_dims_path, "w") as f:
        json.dump(feature_dims, f, indent=2)
    print(f"\nSaved feature dimensions: {feature_dims}")

    # 3. Process Edges
    print("\n--- 2. Processing Edges ---")
    edge_configs = [
        ("HocPhan", "TEACHES_SKILL", "KyNangESCO", "rel_TEACHES_SKILL.csv"),
        ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO", "rel_TEACHES_KNOWLEDGE.csv"),
        ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO", "rel_SUPPORTS_SKILL.csv"),
        ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO", "rel_SUPPORTS_KNOWLEDGE.csv"),
        ("NgheNghiepESCO", "REQUIRES_SKILL", "KyNangESCO", "rel_REQUIRES_SKILL.csv"),
        ("HocPhan", "HAS_CLO", "CLO", "rel_HAS_CLO.csv"),
        ("HocPhan", "HAS_OBJECTIVE", "MucTieuHocPhan", "rel_HAS_OBJECTIVE.csv")
    ]
    
    for src_type, rel_type, dst_type, filename in edge_configs:
        filepath = os.path.join(raw_dir, filename)
        if not os.path.exists(filepath):
            print(f"WARNING: File {filepath} not found! Skipping {rel_type}.")
            continue
            
        df = pd.read_csv(filepath)
        src_map = id_mappings.get(src_type, {})
        dst_map = id_mappings.get(dst_type, {})
        
        edge_index = []
        edge_weights = []
        
        for _, row in df.iterrows():
            src_id = str(row['source_id'])
            dst_id = str(row['target_id'])
            
            if src_id in src_map and dst_id in dst_map:
                edge_index.append([src_map[src_id], dst_map[dst_id]])
                
                # Parse weight
                w = 1.0
                if "TEACHES_" in rel_type:
                    w = 1.0  # TEACHES edges get full weight
                elif "SUPPORTS_" in rel_type:
                    w = supports_scale  # SUPPORTS edges get reduced weight (0.6)
                elif rel_type == "REQUIRES_SKILL":
                    # Đọc đúng cột relationType (essential/optional)
                    rel_f = 1.0 if str(row.get('relationType', '')).lower() == 'essential' else 0.5
                    skill_f = 1.0 if str(row.get('skillType', '')).lower() == 'skill/competence' else 0.7
                    w = rel_f * skill_f
                
                edge_weights.append(w)
                
        if len(edge_index) > 0:
            edge_index_tensor = torch.tensor(edge_index, dtype=torch.long).t().contiguous()
            edge_weight_tensor = torch.tensor(edge_weights, dtype=torch.float)
            
            # Forward edge
            data[src_type, rel_type, dst_type].edge_index = edge_index_tensor
            data[src_type, rel_type, dst_type].edge_weight = edge_weight_tensor
            
            # Inverse edge (required for undirected message passing in CompGCN/CompGAT)
            inv_rel_type = rel_type + "_INV"
            data[dst_type, inv_rel_type, src_type].edge_index = edge_index_tensor.flip([0])
            data[dst_type, inv_rel_type, src_type].edge_weight = edge_weight_tensor
            
            print(f"Loaded {rel_type}: {edge_index_tensor.size(1)} edges (and {edge_index_tensor.size(1)} inverse edges)")
        else:
            print(f"WARNING: No valid edges found for {rel_type} after ID mapping.")

    # 4. Save Outputs
    print("\n--- 3. Saving Outputs ---")
    graph_path = os.path.join(processed_dir, "extended_graph.pt")
    torch.save(data, graph_path)
    print(f"Saved extended HeteroData to {graph_path}")
    print("\nGraph summary:")
    print(data)
    
    mapping_path = os.path.join(embeddings_dir, "node_id_map.json")
    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(id_mappings, f, ensure_ascii=False, indent=2)
    print(f"\nSaved ID mappings to {mapping_path}")

if __name__ == "__main__":
    main()
