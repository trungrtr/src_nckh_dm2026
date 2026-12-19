import os
import sys
import json
import torch
import pandas as pd
import numpy as np

# Add project root to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src_models.model import CompGCNLinkPredictor

# ---- Hyperparameters (must match training) ----
HIDDEN_DIM = 128
NUM_LAYERS = 2
BEST_FOLD = 1  # We'll use Fold 2 (index 1) which had stable performance
TOP_K = 10

# ---- Encoder type for case study ----
ENCODER_TYPE = "compgcn"  # Use the best encoder; change to "hetero_sage" if needed

TARGET_RELATION = ("HocPhan", "TEACHES_SKILL", "KyNangESCO")


def load_mappings_and_text():
    """Load ID mappings and textual descriptions."""
    with open('../data_processed/02_cleaned/mappings/HocPhan_mapping.json', 'r', encoding='utf-8') as f:
        hp_map = json.load(f)
    with open('../data_processed/02_cleaned/mappings/KyNangESCO_mapping.json', 'r', encoding='utf-8') as f:
        skill_map = json.load(f)
        
    hp_rev = {v: k for k, v in hp_map.items()}
    skill_rev = {v: k for k, v in skill_map.items()}

    hp_df = pd.read_csv('../data_processed/02_cleaned/HocPhan.csv')
    skill_df = pd.read_csv('../data_processed/02_cleaned/KyNangESCO.csv')
    
    # Create quick lookup dicts
    hp_names = {row['ma_hoc_phan']: row['ten_vi'] for _, row in hp_df.iterrows()}
    skill_names = {row['skill_uri']: row['preferred_label'] for _, row in skill_df.iterrows()}
    
    return hp_rev, skill_rev, hp_names, skill_names


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    print(f"Encoder type: {ENCODER_TYPE}")
    
    # 1. Load Data & Mappings
    print("Loading data and model...")
    hp_rev, skill_rev, hp_names, skill_names = load_mappings_and_text()
    
    splits_dir = "../data_processed/05_splits"
    checkpoint_dir = f"../checkpoints/{ENCODER_TYPE}"
    fold_path = os.path.join(splits_dir, f"fold_{BEST_FOLD}.pt")
    
    data = torch.load(fold_path, weights_only=False)
    
    # 2. Load Model
    in_channels_dict = {ntype: data[ntype].x.size(1) for ntype in data.node_types}
    edge_types = list(data.edge_types)
    target_rel_names = ["TEACHES_SKILL", "TEACHES_KNOWLEDGE", "SUPPORTS_SKILL", "SUPPORTS_KNOWLEDGE"]
    
    model = CompGCNLinkPredictor(
        in_channels_dict=in_channels_dict,
        hidden_dim=HIDDEN_DIM,
        num_layers=NUM_LAYERS,
        edge_types=edge_types,
        target_relations=target_rel_names,
        encoder_type=ENCODER_TYPE,
    ).to(device)
    
    ckpt_path = os.path.join(checkpoint_dir, f"best_model_fold_{BEST_FOLD}.pt")
    model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=False))
    model.eval()
    
    # 3. Calculate all-pair scores for TEACHES_SKILL
    print("Computing all-pair predictions for TEACHES_SKILL...")
    src_type, rel_name, dst_type = TARGET_RELATION
    
    with torch.no_grad():
        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        edge_index_dict = {k: v.to(device) for k, v in data.edge_index_dict.items()}
        
        h_dict = model.encoder(x_dict, edge_index_dict)
        h_src_all = h_dict[src_type]
        h_dst_all = h_dict[dst_type]
        
        # Get relation embedding (source depends on encoder type)
        if model.encoder_type == "hetero_sage":
            r_emb = model.rel_embeddings[rel_name]
        else:  # compgcn
            r_emb = model.encoder.get_relation_embedding(rel_name)
        
        # [num_HocPhan, num_KyNangESCO]
        all_pair_scores = torch.matmul(h_src_all * r_emb, h_dst_all.t()).cpu().numpy()
        
    # 4. Select interesting IT courses (either by code or indices)
    target_course_codes = ["SC6019", "SC6205", "SC6234", "SC6266"] # Hoc may, CTDL&GT, An ninh mang, Python nang cao
    sample_indices = []
    for code in target_course_codes:
        if code in hp_rev.values():
            for idx, c in hp_rev.items():
                if c == code:
                    sample_indices.append(idx)
                    break
    if not sample_indices:
        sample_indices = [i for i in [0, 10, 25, min(50, all_pair_scores.shape[0]-1)] if i < all_pair_scores.shape[0]]
    
    output_path = "step8_case_study_output.txt"
    with open(output_path, "w", encoding="utf-8") as f_out:
        f_out.write(f"\n{'='*60}\nCASE STUDY: TOP {TOP_K} TEACHES_SKILL PREDICTIONS\n")
        f_out.write(f"Encoder: {ENCODER_TYPE}\n{'='*60}\n")
        
        for u in sample_indices:
            if u >= all_pair_scores.shape[0]:
                continue
                
            orig_hp_id = hp_rev[u]
            hp_name = hp_names.get(orig_hp_id, orig_hp_id)
            
            f_out.write(f"\n--- Hoc phan [{u}]: {hp_name} ---\n")
            f_out.write("-" * 50 + "\n")
            
            scores_u = all_pair_scores[u]
            top_k_indices = np.argsort(scores_u)[::-1][:TOP_K]
            
            known_positives = set()
            for edge_attr in ['train_edge_label_index', 'test_edge_label_index']:
                if hasattr(data[TARGET_RELATION], edge_attr):
                    edges = getattr(data[TARGET_RELATION], edge_attr).numpy()
                    labels = getattr(data[TARGET_RELATION], edge_attr.replace('_index', '')).numpy()
                    pos_edges = edges[:, labels == 1]
                    v_nodes = pos_edges[1, pos_edges[0] == u]
                    known_positives.update(v_nodes)
            
            for rank, v in enumerate(top_k_indices):
                orig_skill_id = skill_rev[v]
                skill_name = skill_names.get(orig_skill_id, orig_skill_id)
                score = scores_u[v]
                
                status = "KNOWN" if v in known_positives else "NEW/LATENT"
                f_out.write(f"  {rank+1:2d}. {status:10s} | Score: {score:6.3f} | {skill_name}\n")
    
    print(f"Case study output saved to {output_path}")


if __name__ == "__main__":
    main()
