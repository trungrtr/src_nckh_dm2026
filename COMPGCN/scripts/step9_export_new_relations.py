import os
import sys
import json
import torch
import numpy as np
import csv

# Add project root to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src_models.model import CompGCNLinkPredictor

# ---- Hyperparameters ----
HIDDEN_DIM = 128
NUM_LAYERS = 2
BEST_FOLD = 1  
TOP_K = 5  # Top K new relations per course for each relation type

ENCODER_TYPE = "compgcn"
TARGET_RELATIONS = [
    ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
    ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO"),
]

def load_mappings_and_text():
    cleaned_dir = os.path.join(os.path.dirname(__file__), '..', 'data_processed', '02_cleaned')
    with open(os.path.join(cleaned_dir, 'mappings', 'HocPhan_mapping.json'), 'r', encoding='utf-8') as f:
        hp_map = json.load(f)
    with open(os.path.join(cleaned_dir, 'mappings', 'KyNangESCO_mapping.json'), 'r', encoding='utf-8') as f:
        skill_map = json.load(f)
        
    hp_rev = {v: k for k, v in hp_map.items()}
    skill_rev = {v: k for k, v in skill_map.items()}

    hp_names = {}
    with open(os.path.join(cleaned_dir, 'HocPhan.csv'), 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            hp_names[row['ma_hoc_phan']] = row['ten_vi']
            
    skill_names = {}
    skill_types = {}
    with open(os.path.join(cleaned_dir, 'KyNangESCO.csv'), 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            uri = row['skill_uri']
            skill_names[uri] = row['preferred_label']
            if uri in skill_map:
                skill_types[skill_map[uri]] = row.get('skill_type', '')
    
    return hp_rev, skill_rev, hp_names, skill_names, skill_types

def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Loading data and mappings...")
    hp_rev, skill_rev, hp_names, skill_names, skill_types = load_mappings_and_text()
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    splits_dir = os.path.join(base_dir, "..", "data_processed", "05_splits")
    checkpoint_dir = os.path.join(base_dir, "..", "checkpoints", ENCODER_TYPE)
    
    data = torch.load(os.path.join(splits_dir, f"fold_{BEST_FOLD}.pt"), weights_only=False)
    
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
    
    print("Collecting all existing ground truth connections across all 4 relations...")
    # Ràng buộc 1: Thu thập TOÀN BỘ các cặp (u, v) đã kết nối trong đồ thị gốc
    all_known_connections = {}
    for target_rel in TARGET_RELATIONS:
        for attr in ['train_pos_edge_index', 'val_pos_edge_index', 'test_pos_edge_index', 'edge_index',
                     'train_edge_label_index', 'test_edge_label_index']:
            if hasattr(data[target_rel], attr):
                edges = getattr(data[target_rel], attr).numpy()
                if 'label' in attr:
                    labels = getattr(data[target_rel], attr.replace('_index', '')).numpy()
                    edges = edges[:, labels == 1]
                for i in range(edges.shape[1]):
                    u, v = edges[0, i], edges[1, i]
                    if u not in all_known_connections:
                        all_known_connections[u] = set()
                    all_known_connections[u].add(v)
                    
    total_gt_pairs = sum(len(vs) for vs in all_known_connections.values())
    print(f"-> Đã thu thập {total_gt_pairs} liên kết đã tồn tại từ đồ thị gốc cho {len(all_known_connections)} học phần.")
    
    # Phân loại thực thể ESCO (Kỹ năng vs Kiến thức)
    skill_indices = {idx for idx, st in skill_types.items() if st == 'skill/competence'}
    know_indices = {idx for idx, st in skill_types.items() if st == 'knowledge'}
    print(f"-> ESCO node split: {len(skill_indices)} skill/competence nodes, {len(know_indices)} knowledge nodes.")

    # Tính điểm suy luận từ mô hình cho toàn bộ các cặp
    print("Computing all-pair predictions across target relations...")
    scores_dict = {}
    with torch.no_grad():
        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        edge_index_dict = {k: v.to(device) for k, v in data.edge_index_dict.items()}
        h_dict = model.encoder(x_dict, edge_index_dict)
        h_src_all = h_dict["HocPhan"]
        h_dst_all = h_dict["KyNangESCO"]
        
        num_src = h_src_all.size(0)
        num_dst = h_dst_all.size(0)
        h_src_expanded = h_src_all.unsqueeze(1).expand(-1, num_dst, -1)
        h_dst_expanded = h_dst_all.unsqueeze(0).expand(num_src, -1, -1)
        
        for target_rel in TARGET_RELATIONS:
            rel_name = target_rel[1]
            r_emb = model.encoder.get_relation_embedding(rel_name)
            r_emb_expanded = r_emb.unsqueeze(0).expand(num_src, num_dst, -1)
            scores_dict[rel_name] = model.decoder(h_src_expanded, r_emb_expanded, h_dst_expanded).cpu().numpy()

    # Ràng buộc 2: Mỗi học phần chỉ có DUY NHẤT 1 quan hệ với 1 skill hoặc knowledge
    # Thứ tự ưu tiên sư phạm:
    # 1. TEACHES_SKILL (Kỹ năng dạy trực tiếp)
    # 2. TEACHES_KNOWLEDGE (Kiến thức dạy trực tiếp)
    # 3. SUPPORTS_SKILL (Kỹ năng hỗ trợ)
    # 4. SUPPORTS_KNOWLEDGE (Kiến thức hỗ trợ)
    relation_configs = [
        ("TEACHES_SKILL", skill_indices),
        ("TEACHES_KNOWLEDGE", know_indices),
        ("SUPPORTS_SKILL", skill_indices),
        ("SUPPORTS_KNOWLEDGE", know_indices),
    ]
    
    results = []
    print("Applying single-relation and non-duplication constraints per course...")
    
    for u in range(num_src):
        orig_hp_id = hp_rev[u]
        hp_name = hp_names.get(orig_hp_id, orig_hp_id)
        
        # Khởi tạo tập các skill/knowledge đã kết nối với học phần u (gồm cả đồ thị gốc)
        used_skills_for_course = set(all_known_connections.get(u, set()))
        
        for rel_name, candidate_set in relation_configs:
            scores_u = scores_dict[rel_name][u].copy()
            
            # Loại bỏ bất kỳ node nào không thuộc loại đối tượng tương ứng hoặc đã được kết nối/gán cho học phần u
            for v in range(num_dst):
                if v not in candidate_set or v in used_skills_for_course:
                    scores_u[v] = -np.inf
                    
            # Xếp hạng giảm dần và chọn Top-K
            top_k_indices = np.argsort(scores_u)[::-1][:TOP_K]
            
            rank = 1
            for v in top_k_indices:
                score = scores_u[v]
                if score > 0:
                    used_skills_for_course.add(v)  # Đánh dấu đã dùng: không cho phép quan hệ khác gán trùng!
                    orig_skill_id = skill_rev[v]
                    skill_name = skill_names.get(orig_skill_id, orig_skill_id)
                    results.append({
                        "HocPhan_Ma": orig_hp_id,
                        "HocPhan_Ten": hp_name,
                        "Relation_Type": rel_name,
                        "KyNang_URI": orig_skill_id,
                        "KyNang_Ten": skill_name,
                        "Rank": rank,
                        "Score": round(float(score), 3)
                    })
                    rank += 1
                    
    results.sort(key=lambda x: (x["HocPhan_Ma"], x["Relation_Type"], x["Rank"]))
    
    output_csv = os.path.join(base_dir, "predicted_new_relations.csv")
    with open(output_csv, "w", encoding='utf-8-sig', newline='') as f:
        if results:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
            
    print(f"\n-> Xuất thành công {len(results)} liên kết mới vào {output_csv}")
    
    # In phân phối số lượng theo từng loại quan hệ
    rel_counts = {}
    for r in results:
        t = r["Relation_Type"]
        rel_counts[t] = rel_counts.get(t, 0) + 1
    for t, c in rel_counts.items():
        print(f"   + {t}: {c} liên kết")

if __name__ == "__main__":
    main()
