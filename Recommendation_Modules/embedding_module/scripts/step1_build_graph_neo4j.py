import os
import json
import yaml
import torch
import pandas as pd
import numpy as np
from torch_geometric.data import HeteroData
from sentence_transformers import SentenceTransformer
from sklearn.preprocessing import OneHotEncoder
from neo4j import GraphDatabase

def load_config():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

class Neo4jDataLoader:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def fetch_nodes(self, node_label, id_property="id", target_id_col="id"):
        """
        Fetch nodes of a specific label from Neo4j and return as a Pandas DataFrame.
        node_label: Neo4j label (e.g. 'Course', 'HocPhan')
        id_property: The Neo4j property name that stores the unique ID
        target_id_col: The column name expected by our processing code (e.g. 'ma_hoc_phan')
        """
        query = f"MATCH (n:{node_label}) RETURN properties(n) AS props"
        with self.driver.session() as session:
            result = session.run(query)
            data = [record["props"] for record in result]
            
        df = pd.DataFrame(data)
        if id_property in df.columns and id_property != target_id_col:
            df = df.rename(columns={id_property: target_id_col})
        return df

    def fetch_edges(self, src_label, rel_type, dst_label, src_id_prop="id", dst_id_prop="id"):
        """
        Fetch edges and return as Pandas DataFrame with source_id and target_id.
        """
        query = f"""
        MATCH (s:{src_label})-[r:{rel_type}]->(d:{dst_label})
        RETURN s.{src_id_prop} AS source_id, d.{dst_id_prop} AS target_id, properties(r) AS rel_props
        """
        with self.driver.session() as session:
            result = session.run(query)
            data = []
            for record in result:
                row = {"source_id": record["source_id"], "target_id": record["target_id"]}
                row.update(record["rel_props"])
                data.append(row)
                
        return pd.DataFrame(data)


# =========================================================================
# The Feature Building Functions remain EXACTLY the same as before
# =========================================================================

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
        
        if text.strip() == "" or text.strip() == ".":
            text = f"{ntype} node"
        texts.append(text)
    
    print(f"  Encoding {len(texts)} {ntype} text features (SBERT)...")
    embeddings = model.encode(texts, convert_to_tensor=True, show_progress_bar=True)
    return embeddings.cpu()


def build_structured_features(df, ntype):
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
    
    for col in config["cat_cols"]:
        if col in df.columns:
            values = df[[col]].fillna("unknown").astype(str).values
            ohe = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
            encoded = ohe.fit_transform(values)
            feature_parts.append(torch.tensor(encoded, dtype=torch.float32))
            print(f"    One-Hot '{col}': {encoded.shape[1]} dims")
    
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
    processed_dir = config['data']['processed_dir']
    embeddings_dir = config['data']['embeddings_dir']
    supports_scale = config['data']['supports_scale']
    
    neo4j_conf = config.get('neo4j', {
        'uri': 'bolt://localhost:7687',
        'user': 'neo4j',
        'password': 'password'
    })
    
    os.makedirs(processed_dir, exist_ok=True)
    os.makedirs(embeddings_dir, exist_ok=True)
    
    data = HeteroData()
    id_mappings = {}
    feature_dims = {}
    
    print(f"Connecting to Neo4j at {neo4j_conf['uri']}...")
    db = Neo4jDataLoader(neo4j_conf['uri'], neo4j_conf['user'], neo4j_conf['password'])
    
    print("Loading SentenceTransformer model...")
    sbert_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    
    print("\n--- 1. Processing Nodes (Directly from Neo4j) ---")
    # TÙY CHỈNH: Sửa 'neo4j_label' cho khớp với đồ thị Neo4j thực tế của bạn
    node_configs = {
        "HocPhan": {"neo4j_label": "HocPhan", "neo4j_id": "ma_hoc_phan", "target_id": "ma_hoc_phan"},
        "KyNangESCO": {"neo4j_label": "KyNangESCO", "neo4j_id": "skill_uri", "target_id": "skill_uri"},
        "NgheNghiepESCO": {"neo4j_label": "NgheNghiepESCO", "neo4j_id": "occupation_uri", "target_id": "occupation_uri"},
        "CLO": {"neo4j_label": "CLO", "neo4j_id": "clo_id", "target_id": "clo_id"},
        "MucTieuHocPhan": {"neo4j_label": "MucTieuHocPhan", "neo4j_id": "mucTieu_id", "target_id": "mucTieu_id"},
        "Bai": {"neo4j_label": "Bai", "neo4j_id": "lesson_id", "target_id": "lesson_id"},
        "ConceptTag": {"neo4j_label": "ConceptTag", "neo4j_id": "normalized", "target_id": "normalized"}
    }
    
    try:
        for ntype, ncfg in node_configs.items():
            print(f"\n[{ntype}] Fetching nodes from Neo4j...")
            df = db.fetch_nodes(ncfg["neo4j_label"], ncfg["neo4j_id"], ncfg["target_id"])
            
            if df.empty:
                print(f"WARNING: No nodes found for label {ncfg['neo4j_label']}. Skipping {ntype}.")
                continue
                
            id_col = ncfg["target_id"]
            
            mapping = {str(orig_id): idx for idx, orig_id in enumerate(df[id_col])}
            id_mappings[ntype] = mapping
            print(f"  Fetched {len(mapping)} nodes.")
            
            text_tensor = build_text_features(df, ntype, sbert_model)
            struct_tensor = build_structured_features(df, ntype)
            
            if struct_tensor is not None:
                x_tensor = torch.cat([text_tensor, struct_tensor], dim=1)
            else:
                x_tensor = text_tensor
            
            data[ntype].x = x_tensor
            feature_dims[ntype] = x_tensor.shape[1]
            print(f"  [OK] Loaded {ntype}: Shape: {x_tensor.shape}")

        feature_dims_path = os.path.join(processed_dir, "feature_dims.json")
        with open(feature_dims_path, "w") as f:
            json.dump(feature_dims, f, indent=2)

        print("\n--- 2. Processing Edges (Directly from Neo4j) ---")
        edge_configs = [
            ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
            ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
            ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
            ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO"),
            ("NgheNghiepESCO", "REQUIRES_SKILL", "KyNangESCO"),
            ("HocPhan", "HAS_CLO", "CLO"),
            ("HocPhan", "HAS_OBJECTIVE", "MucTieuHocPhan")
        ]
        
        for src_type, rel_type, dst_type in edge_configs:
            print(f"\nFetching edge {rel_type}...")
            # Lấy thông tin nhãn trên Neo4j
            src_label = node_configs[src_type]["neo4j_label"]
            dst_label = node_configs[dst_type]["neo4j_label"]
            src_id_prop = node_configs[src_type]["neo4j_id"]
            dst_id_prop = node_configs[dst_type]["neo4j_id"]
            
            df = db.fetch_edges(src_label, rel_type, dst_label, src_id_prop, dst_id_prop)
            
            if df.empty:
                print(f"WARNING: No edges found for {rel_type}.")
                continue
                
            src_map = id_mappings.get(src_type, {})
            dst_map = id_mappings.get(dst_type, {})
            
            edge_index = []
            edge_weights = []
            
            for _, row in df.iterrows():
                src_id = str(row['source_id'])
                dst_id = str(row['target_id'])
                
                if src_id in src_map and dst_id in dst_map:
                    edge_index.append([src_map[src_id], dst_map[dst_id]])
                    
                    w = 1.0
                    if "SUPPORTS_" in rel_type:
                        w = supports_scale
                    elif rel_type == "REQUIRES_SKILL":
                        rel_f = 1.0 if str(row.get('relationType', '')).lower() == 'essential' else 0.5
                        skill_f = 1.0 if str(row.get('skillType', '')).lower() == 'skill/competence' else 0.7
                        w = rel_f * skill_f
                    
                    edge_weights.append(w)
                    
            if len(edge_index) > 0:
                edge_index_tensor = torch.tensor(edge_index, dtype=torch.long).t().contiguous()
                edge_weight_tensor = torch.tensor(edge_weights, dtype=torch.float)
                
                data[src_type, rel_type, dst_type].edge_index = edge_index_tensor
                data[src_type, rel_type, dst_type].edge_weight = edge_weight_tensor
                
                inv_rel_type = rel_type + "_INV"
                data[dst_type, inv_rel_type, src_type].edge_index = edge_index_tensor.flip([0])
                data[dst_type, inv_rel_type, src_type].edge_weight = edge_weight_tensor
                
                print(f"  Loaded {rel_type}: {edge_index_tensor.size(1)} edges")
            else:
                print(f"WARNING: No valid mapped edges for {rel_type}.")
                
    finally:
        db.close()

    print("\n--- 3. Saving Outputs ---")
    graph_path = os.path.join(processed_dir, "extended_graph.pt")
    torch.save(data, graph_path)
    print(f"Saved extended HeteroData to {graph_path}")
    
    mapping_path = os.path.join(embeddings_dir, "node_id_map.json")
    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(id_mappings, f, ensure_ascii=False, indent=2)
    print(f"Saved ID mappings to {mapping_path}")

if __name__ == "__main__":
    main()
