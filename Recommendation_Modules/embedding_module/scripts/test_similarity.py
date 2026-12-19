import os
import sys
import json
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

# Fix unicode error in Windows terminal
sys.stdout.reconfigure(encoding='utf-8')

def main():
    emb_dir = "../data/embeddings"
    raw_dir = "../data/raw"
    
    print("Loading embeddings...")
    hp_emb = np.load(os.path.join(emb_dir, "hocphan_embeddings.npy"))
    nn_emb = np.load(os.path.join(emb_dir, "nghenghiepesco_embeddings.npy"))
    
    with open(os.path.join(emb_dir, "node_id_map.json"), "r", encoding="utf-8") as f:
        id_map = json.load(f)
        
    df_hp = pd.read_csv(os.path.join(raw_dir, "HocPhan.csv"))
    df_nn = pd.read_csv(os.path.join(raw_dir, "NgheNghiepESCO.csv"))
    
    # Reverse maps (Index -> ID)
    hp_idx_to_id = {v: k for k, v in id_map["HocPhan"].items()}
    nn_idx_to_id = {v: k for k, v in id_map["NgheNghiepESCO"].items()}
    
    # Quick name lookup maps
    hp_id_to_name = dict(zip(df_hp['ma_hoc_phan'].astype(str), df_hp['ten_vi']))
    nn_id_to_name = dict(zip(df_nn['occupation_uri'].astype(str), df_nn['preferred_label']))
    
    print("\n=== TEST COSINE SIMILARITY: NGHỀ NGHIỆP <-> HỌC PHẦN ===\n")
    
    # Tính ma trận độ tương đồng Cosine Similarity thuần túy
    # Kết quả là ma trận [Số lượng Nghề nghiệp, Số lượng Môn học]
    sim_matrix = cosine_similarity(nn_emb, hp_emb)
    
    # --- ÁP DỤNG CHIẾN LƯỢC 1: CSLS (Cross-Domain Similarity Local Scaling) ---
    K = 10 # Tính trung bình 10 lân cận gần nhất
    # Điểm trung bình của một Nghề tới 10 Môn học gần nhất
    nn_topK_mean = np.sort(sim_matrix, axis=1)[:, -K:].mean(axis=1) # [N_nn]
    # Điểm trung bình của một Môn học tới 10 Nghề nghiệp gần nhất
    hp_topK_mean = np.sort(sim_matrix, axis=0)[-K:, :].mean(axis=0) # [N_hp]
    
    # Hiệu chỉnh lại ma trận điểm (Công thức CSLS)
    # Nếu một Môn Học (như Thể dục) quá gần với mọi Nghề, hp_topK_mean của nó sẽ rất cao -> CSLS sẽ trừ đi và triệt tiêu nó.
    csls_matrix = 2 * sim_matrix - nn_topK_mean[:, None] - hp_topK_mean[None, :]
    # -------------------------------------------------------------------------
    
    # Tìm các nghề nghiệp liên quan đến Data Engineer / Data
    target_keywords = ["data engineer", "data analyst", "data scientist", "database", "data"]
    test_indices = []
    for idx, orig_id in nn_idx_to_id.items():
        name = nn_id_to_name.get(orig_id, "").lower()
        if any(kw in name for kw in target_keywords):
            test_indices.append(idx)
            
    if not test_indices:
        print("Không tìm thấy nghề Data Engineer trong database! Lấy random thay thế...")
        np.random.seed(42)
        test_indices = np.random.choice(len(nn_idx_to_id), 3, replace=False)
    
    for nn_idx in test_indices:
        nn_id = nn_idx_to_id.get(nn_idx)
        nn_name = nn_id_to_name.get(nn_id, "Unknown Occupation")
        
        print(f"📌 Nghề nghiệp: {nn_name}")
        
        # Lấy mảng điểm CSLS của nghề này với tất cả môn học
        scores = csls_matrix[nn_idx]
        
        # Sort lấy Top 5 Môn học có score cao nhất (từ cao xuống thấp)
        top5_idx = np.argsort(scores)[::-1][:5]
        
        print(">> Top 5 Môn học phù hợp nhất (Đã lọc nhiễu bằng CSLS):")
        for rank, hp_idx in enumerate(top5_idx, 1):
            hp_id = hp_idx_to_id.get(hp_idx)
            hp_name = hp_id_to_name.get(hp_id, "Unknown Course")
            score = scores[hp_idx]
            raw_cosine = sim_matrix[nn_idx][hp_idx]
            print(f"  {rank}. [CSLS: {score:.4f} | Raw: {raw_cosine:.4f}] {hp_name}")
        print("-" * 60)

if __name__ == "__main__":
    main()
