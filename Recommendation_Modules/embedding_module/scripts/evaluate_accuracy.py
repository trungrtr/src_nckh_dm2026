import os
import json
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
import sys
sys.stdout.reconfigure(encoding='utf-8')

def main():
    emb_dir = "../data/embeddings"
    raw_dir = "../data/raw"
    
    hp_emb = np.load(os.path.join(emb_dir, "hocphan_embeddings.npy"))
    nn_emb = np.load(os.path.join(emb_dir, "nghenghiepesco_embeddings.npy"))
    
    with open(os.path.join(emb_dir, "node_id_map.json"), "r", encoding="utf-8") as f:
        id_map = json.load(f)
        
    hp_idx_to_id = {v: k for k, v in id_map["HocPhan"].items()}
    nn_idx_to_id = {v: k for k, v in id_map["NgheNghiepESCO"].items()}
    
    # Calculate CSLS Matrix
    sim_matrix = cosine_similarity(nn_emb, hp_emb)
    K = 10
    nn_topK_mean = np.sort(sim_matrix, axis=1)[:, -K:].mean(axis=1)
    hp_topK_mean = np.sort(sim_matrix, axis=0)[-K:, :].mean(axis=0)
    csls_matrix = 2 * sim_matrix - nn_topK_mean[:, None] - hp_topK_mean[None, :]
    
    # Build pseudo-ground truth (HP-NN connection via Skills)
    # A course teaches/supports a skill. An occupation requires a skill.
    df_teaches = pd.read_csv(os.path.join(raw_dir, "rel_TEACHES_SKILL.csv"))
    df_supports = pd.read_csv(os.path.join(raw_dir, "rel_SUPPORTS_SKILL.csv"))
    df_req = pd.read_csv(os.path.join(raw_dir, "rel_REQUIRES_SKILL.csv"))
    
    # Skill to HP map
    skill_to_hp = {}
    for _, row in df_teaches.iterrows():
        sid = str(row['target_id'])
        hpid = str(row['source_id'])
        if sid not in skill_to_hp: skill_to_hp[sid] = set()
        skill_to_hp[sid].add(hpid)
        
    for _, row in df_supports.iterrows():
        sid = str(row['target_id'])
        hpid = str(row['source_id'])
        if sid not in skill_to_hp: skill_to_hp[sid] = set()
        skill_to_hp[sid].add(hpid)
        
    # NN to HP map
    nn_to_hp_ground_truth = {}
    for _, row in df_req.iterrows():
        nnid = str(row['source_id'])
        sid = str(row['target_id'])
        if nnid not in nn_to_hp_ground_truth: nn_to_hp_ground_truth[nnid] = set()
        if sid in skill_to_hp:
            nn_to_hp_ground_truth[nnid].update(skill_to_hp[sid])
            
    # Convert GT to index
    gt_idx = {}
    for nn_idx, nn_id in nn_idx_to_id.items():
        gt_hps = nn_to_hp_ground_truth.get(nn_id, set())
        gt_idx[nn_idx] = set()
        for hp_id in gt_hps:
            if hp_id in id_map["HocPhan"]:
                gt_idx[nn_idx].add(id_map["HocPhan"][hp_id])
                
    # Evaluate Precision@10 and Recall@10
    total_p10 = 0
    total_p5 = 0
    total_valid_nn = 0
    
    pos_scores = []
    neg_scores = []
    
    for nn_idx in range(len(nn_idx_to_id)):
        true_hps = gt_idx.get(nn_idx, set())
        if len(true_hps) == 0: continue
        total_valid_nn += 1
        
        # Get top K from CSLS
        scores = csls_matrix[nn_idx]
        top10 = np.argsort(scores)[::-1][:10]
        top5 = np.argsort(scores)[::-1][:5]
        
        # Hits
        hits10 = sum(1 for hp in top10 if hp in true_hps)
        hits5 = sum(1 for hp in top5 if hp in true_hps)
        
        total_p10 += hits10 / 10.0
        total_p5 += hits5 / 5.0
        
        # Collect scores for all pairs
        for hp_idx in range(len(hp_idx_to_id)):
            if hp_idx in true_hps:
                pos_scores.append(scores[hp_idx])
            else:
                neg_scores.append(scores[hp_idx])
                
    print(f"=== ĐÁNH GIÁ ĐỘ CHÍNH XÁC (QUANTITATIVE EVALUATION) ===")
    print(f"Số lượng Nghề nghiệp đánh giá: {total_valid_nn}/{len(nn_idx_to_id)}")
    print(f"Precision@5 (Tỷ lệ Top 5 môn gợi ý ĐÚNG có chứa kỹ năng nghề): {total_p5 / total_valid_nn * 100:.2f}%")
    print(f"Precision@10 (Tỷ lệ Top 10 môn gợi ý ĐÚNG có chứa kỹ năng nghề): {total_p10 / total_valid_nn * 100:.2f}%")
    
    mean_pos = np.mean(pos_scores)
    mean_neg = np.mean(neg_scores)
    print(f"\nPhân tích khoảng cách (Margin Analysis):")
    print(f"Điểm CSLS trung bình - Cặp CÓ liên kết (Positive): {mean_pos:.4f}")
    print(f"Điểm CSLS trung bình - Cặp KHÔNG liên kết (Negative): {mean_neg:.4f}")
    print(f"Khoảng cách phân biệt (Margin): {mean_pos - mean_neg:.4f}")

if __name__ == "__main__":
    main()
