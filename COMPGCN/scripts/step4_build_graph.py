import os
import json
import torch
import pandas as pd
from torch_geometric.data import HeteroData
import torch_geometric.transforms as T
from sklearn.preprocessing import LabelEncoder

def main():
    features_dir = "../data_processed/03_features"
    edges_dir = "../data_processed/02_cleaned"
    mapping_dir = os.path.join(edges_dir, "mappings")
    output_dir = "../data_processed/04_graph"
    os.makedirs(output_dir, exist_ok=True)
    
    data = HeteroData()
    
    # 1. Load Node Features
    print("--- 1. Loading Node Features ---")
    node_types = ["HocPhan", "CLO", "MucTieuHocPhan", "Bai", "ConceptTag", "KyNangESCO"]
    for ntype in node_types:
        feat_path = os.path.join(features_dir, f"{ntype}_features.pt")
        if os.path.exists(feat_path):
            node_data = torch.load(feat_path)
            data[ntype].x = node_data["x"]
            print(f"Loaded {ntype}: {data[ntype].x.shape[0]} nodes, {data[ntype].x.shape[1]} features")
        else:
            print(f"Warning: Features for {ntype} not found!")

    # 2. Load per-type ID mappings (local indices per node type)
    print("\n--- 2. Loading Per-Type ID Mappings ---")
    id_mappings = {}
    for ntype in node_types:
        mapping_file = os.path.join(mapping_dir, f"{ntype}_mapping.json")
        if os.path.exists(mapping_file):
            with open(mapping_file, "r", encoding="utf-8") as f:
                id_mappings[ntype] = json.load(f)
            print(f"Loaded {ntype} mapping: {len(id_mappings[ntype])} entries")
        else:
            print(f"Warning: Mapping for {ntype} not found!")

    # 3. Load Edges using per-type mappings
    print("\n--- 3. Loading Edges ---")
    edge_types = {
        "rel_HAS_CLO.csv": ("HocPhan", "HAS_CLO", "CLO"),
        "rel_HAS_OBJECTIVE.csv": ("HocPhan", "HAS_OBJECTIVE", "MucTieuHocPhan"),
        "rel_HAS_LESSON.csv": ("HocPhan", "HAS_LESSON", "Bai"),
        "rel_HAS_CONCEPT.csv": ("HocPhan", "HAS_CONCEPT", "ConceptTag"),
        "rel_EVIDENCE_FOR.csv": ("ConceptTag", "EVIDENCE_FOR", "KyNangESCO"),
        "rel_TEACHES_SKILL.csv": ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
        "rel_TEACHES_KNOWLEDGE.csv": ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
        "rel_SUPPORTS_SKILL.csv": ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
        "rel_SUPPORTS_KNOWLEDGE.csv": ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO")
    }

    edge_encoders = {}
    
    for filename, triplet in edge_types.items():
        filepath = os.path.join(edges_dir, filename)
        if not os.path.exists(filepath):
            print(f"Skipping {filename} (not found)")
            continue
            
        df = pd.read_csv(filepath)
        if len(df) == 0:
            print(f"Skipping {filename} (empty)")
            continue
        
        src_type, rel_name, dst_type = triplet
        
        # Map source_id and target_id using per-type mappings
        src_mapping = id_mappings[src_type]
        dst_mapping = id_mappings[dst_type]
        
        df['local_src_idx'] = df['source_id'].astype(str).map(src_mapping)
        df['local_dst_idx'] = df['target_id'].astype(str).map(dst_mapping)
        
        # Drop any edges where mapping failed
        missing = df['local_src_idx'].isna() | df['local_dst_idx'].isna()
        if missing.any():
            print(f"  WARNING: {filename} has {missing.sum()} edges with unmapped IDs. Dropping.")
            df = df[~missing]
        
        source_idx = torch.tensor(df['local_src_idx'].values.astype(int), dtype=torch.long)
        target_idx = torch.tensor(df['local_dst_idx'].values.astype(int), dtype=torch.long)
        edge_index = torch.stack([source_idx, target_idx], dim=0)
        
        # Validate bounds
        assert source_idx.max() < data[src_type].x.size(0), f"Source index OOB for {triplet}"
        assert target_idx.max() < data[dst_type].x.size(0), f"Target index OOB for {triplet}"
        
        data[triplet].edge_index = edge_index
        print(f"Added edge {triplet}: {edge_index.shape[1]} edges (src_max={source_idx.max().item()}, dst_max={target_idx.max().item()})")
        
        # Handle edge attributes (if any)
        edge_attr_cols = [c for c in ["role", "confidence", "pipeline_source"] if c in df.columns]
        if edge_attr_cols:
            attr_tensors = []
            for col in edge_attr_cols:
                if col not in edge_encoders:
                    edge_encoders[col] = LabelEncoder()
                    df[col] = df[col].fillna("unknown").astype(str)
                    edge_encoders[col].fit(df[col].values)
                
                vals = df[col].fillna("unknown").astype(str).values
                encoded = edge_encoders[col].transform(vals)
                attr_tensors.append(torch.tensor(encoded, dtype=torch.long).unsqueeze(1))
                
            edge_attr = torch.cat(attr_tensors, dim=1)
            data[triplet].edge_attr = edge_attr
            print(f"  Added edge_attr for {triplet}: {edge_attr.shape} ({', '.join(edge_attr_cols)})")

    # 4. Add Reciprocal Edges
    print("\n--- 4. Adding Reciprocal Edges ---")
    transform = T.ToUndirected()
    data = transform(data)
    print("Applied ToUndirected transform to add reciprocal (rev_*) edges.")

    # 5. Final Validation & Save
    print("\n--- 5. Final Graph Metadata ---")
    print(data)
    
    total_nodes = sum(data[n].num_nodes for n in data.node_types)
    total_edges = sum(data[e].num_edges for e in data.edge_types)
    print(f"\nTotal Nodes: {total_nodes}")
    print(f"Total Edges: {total_edges} (including reverse edges)")
    
    out_path = os.path.join(output_dir, "hetero_graph.pt")
    torch.save(data, out_path)
    print(f"\nGraph saved to {out_path}")

if __name__ == "__main__":
    main()
