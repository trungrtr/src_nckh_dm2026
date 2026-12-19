import os
import json
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

NOISE_WORDS = {"nhập", "môn", "đại", "cương", "cơ", "sở", "ứng", "dụng", "nguyên", "lý", "và", "kỹ", "thuật"}

def surface_overlap_penalty(course_name: str, career_name: str) -> float:
    """Trả về penalty [0.5, 1.0] — 1.0 = không bị penalty"""
    if not isinstance(course_name, str) or not isinstance(career_name, str):
        return 1.0
    course_tokens = set(course_name.lower().split()) - NOISE_WORDS
    career_tokens = set(career_name.lower().split()) - NOISE_WORDS
    overlap = len(course_tokens & career_tokens) / (len(career_tokens) + 1e-8)
    if overlap > 0.4 and "nhập môn" in course_name.lower():
        return 0.5
    return 1.0

class CareerScorer:
    """
    Scoring Interface - Contract API giữa Phase 2 (Embedding) và Phase 3 (Knapsack).
    
    Implement thuật toán IWSPS (Importance-Weighted Semantic Path Scoring):
    Final Score = 0.75 * Path_Score + 0.25 * Embed_Score
    """
    def __init__(self, emb_dir="../data/embeddings", raw_dir="../data/raw", csls_k=2):
        self.csls_k = csls_k # Giảm K xuống 2 (vì chỉ có 30 nghề, K=5 tương đương 17% là quá lớn)
        self.raw_dir = raw_dir
        
        # 1. Load Embeddings & ID Maps
        self.hp_emb = np.load(os.path.join(emb_dir, "hocphan_embeddings.npy"))
        self.nn_emb = np.load(os.path.join(emb_dir, "nghenghiepesco_embeddings.npy"))
        
        with open(os.path.join(emb_dir, "node_id_map.json"), "r", encoding="utf-8") as f:
            id_map = json.load(f)
            
        self.hp_idx_to_id = {v: k for k, v in id_map["HocPhan"].items()}
        self.nn_idx_to_id = {v: k for k, v in id_map["NgheNghiepESCO"].items()}
        self.hp_id_to_idx = {str(k): int(v) for k, v in id_map["HocPhan"].items()}
        self.nn_id_to_idx = {str(k): int(v) for k, v in id_map["NgheNghiepESCO"].items()}
        
        # Load names for surface penalty
        df_hp = pd.read_csv(os.path.join(raw_dir, "HocPhan.csv"))
        self.hp_names = dict(zip(df_hp['ma_hoc_phan'].astype(str), df_hp['ten_vi']))
        df_occ = pd.read_csv(os.path.join(raw_dir, "NgheNghiepESCO.csv"))
        self.occ_names = dict(zip(df_occ['occupation_uri'].astype(str), df_occ['job_title_vi']))
        
        # 2. Precompute components (Load 1 lần lên RAM để $O(1)$ query)
        self._precompute_csls()
        self._precompute_paths()
        
    def _precompute_csls(self):
        sim_matrix = cosine_similarity(self.nn_emb, self.hp_emb)
        nn_topK_mean = np.sort(sim_matrix, axis=1)[:, -self.csls_k:].mean(axis=1)
        hp_topK_mean = np.sort(sim_matrix, axis=0)[-self.csls_k:, :].mean(axis=0)
        self.csls_matrix = 2 * sim_matrix - nn_topK_mean[:, None] - hp_topK_mean[None, :]
        
    def _precompute_paths(self):
        """
        Tính toán tường minh trọng số đường đi (Path weight) sử dụng Pandas.
        Áp dụng thuật toán Union-based (Max) để chống double-count nếu có duplicate edges.
        """
        df_t = pd.read_csv(os.path.join(self.raw_dir, "rel_TEACHES_SKILL.csv"))
        df_s = pd.read_csv(os.path.join(self.raw_dir, "rel_SUPPORTS_SKILL.csv"))
        df_r = pd.read_csv(os.path.join(self.raw_dir, "rel_REQUIRES_SKILL.csv"))
        
        self.course_skill_w = {}
        # Xử lý TEACHES (Weight = 1.0)
        for _, row in df_t.iterrows():
            c, s = str(row['source_id']), str(row['target_id'])
            if c not in self.course_skill_w: self.course_skill_w[c] = {}
            # Lấy MAX để phòng hờ duplicate
            self.course_skill_w[c][s] = max(self.course_skill_w[c].get(s, 0.0), 1.0)
            
        # Xử lý SUPPORTS (Weight = 0.6)
        for _, row in df_s.iterrows():
            c, s = str(row['source_id']), str(row['target_id'])
            if c not in self.course_skill_w: self.course_skill_w[c] = {}
            self.course_skill_w[c][s] = max(self.course_skill_w[c].get(s, 0.0), 0.6)
            
        self.job_skill_w = {}
        self.job_total_w = {}
        # Xử lý REQUIRES_SKILL
        # Fix: Đọc đúng cột relationType (essential/optional) thay vì skillType (knowledge/skill)
        for _, row in df_r.iterrows():
            j, s = str(row['source_id']), str(row['target_id'])
            # relationType: essential=1.0, optional=0.5
            rel_f = 1.0 if str(row.get('relationType', '')).lower() == 'essential' else 0.5
            # skillType: skill/competence=1.0, knowledge=0.7
            skill_f = 1.0 if str(row.get('skillType', '')).lower() == 'skill/competence' else 0.7
            
            if j not in self.job_skill_w: self.job_skill_w[j] = {}
            self.job_skill_w[j][s] = max(self.job_skill_w[j].get(s, 0.0), rel_f * skill_f)
            
        # Tiền tính toán (Precompute) tổng trọng số tối đa (total_occ_weight) của từng Job
        for j, skills in self.job_skill_w.items():
            self.job_total_w[j] = sum(skills.values())
            
        # Tính Global P95 Path Score để Normalization (B1 + B2 + B3)
        all_path_scores = []
        for j, job_skills in self.job_skill_w.items():
            for c, c_skills in self.course_skill_w.items():
                path_weights = [cw * job_skills[s] for s, cw in c_skills.items() if s in job_skills]
                if path_weights:
                    path_weights.sort(reverse=True)
                    score = sum(w * (0.85 ** i) for i, w in enumerate(path_weights))
                    all_path_scores.append(score)
                    
        if all_path_scores:
            self.global_path_p95 = np.percentile(all_path_scores, 95)
        else:
            self.global_path_p95 = 1.0
            
    def get_career_scores(self, occupation_id, w_path=0.75, w_embed=0.25):
        str_id = str(occupation_id)
        if str_id not in self.nn_id_to_idx:
            raise ValueError(f"Occupation ID {str_id} not found in embeddings.")
            
        nn_idx = self.nn_id_to_idx[str_id]
        
        # 1. Tính Normalized Embed Score (CSLS) -> MinMax Scaling [0-100]
        # Fix: Thay vì dùng ReLU để clip toàn bộ giá trị âm về 0 (làm chết 25% score),
        # ta shift toàn bộ điểm CSLS về [0, +∞] rồi chuẩn hóa.
        raw_embed = self.csls_matrix[nn_idx]
        min_e = np.min(raw_embed)
        shifted_embed = raw_embed - min_e
        max_e = np.max(shifted_embed)
        norm_embed = (shifted_embed / max_e) * 100.0 if max_e > 0 else np.zeros_like(shifted_embed)
        
        # 2. Tính Explicit Path Score (Sử dụng Total_Occ_Weight Normalization)
        path_scores = np.zeros_like(raw_embed)
        job_skills = self.job_skill_w.get(str_id, {})
        total_occ_w = self.job_total_w.get(str_id, 0.0)
        
        for hp_id_str, hp_idx in self.hp_id_to_idx.items():
            c_skills = self.course_skill_w.get(hp_id_str, {})
            path_weights = [cw * job_skills[s] for s, cw in c_skills.items() if s in job_skills]
            if path_weights:
                path_weights.sort(reverse=True)
                score = sum(w * (0.85 ** i) for i, w in enumerate(path_weights))
            else:
                score = 0.0
                    
            # Thay vì Normalize Path Score = raw_score / total_occ_weight * 100
            # Ta KHÔNG CHIA cho total_occ_w để tránh bị đè bẹp Scale.
            path_scores[hp_idx] = score
            
        # B1 & B2: Chuẩn hóa Path Score theo Global P95 và Log-Scaling
        log_path = np.log1p(path_scores)
        log_p95 = np.log1p(self.global_path_p95)
        norm_path = np.clip(log_path / (log_p95 + 1e-8), 0, 1) * 100.0
                
        # D1: Surface Overlap Penalty cho Embed Score
        occ_name = self.occ_names.get(str_id, "")
        for hp_id_str, hp_idx in self.hp_id_to_idx.items():
            hp_name = self.hp_names.get(hp_id_str, "")
            penalty = surface_overlap_penalty(hp_name, occ_name)
            norm_embed[hp_idx] *= penalty
            
        # 3. Tính Final Hybrid Score (IWSPS)
        final_scores = w_path * norm_path + w_embed * norm_embed
        
        # Format output
        score_dict = {}
        for hp_idx, score in enumerate(final_scores):
            hp_id = self.hp_idx_to_id[hp_idx]
            score_dict[hp_id] = float(score)
            
        return score_dict

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    scorer = CareerScorer()
    test_id = list(scorer.nn_id_to_idx.keys())[0]
    scores = scorer.get_career_scores(test_id)
    print("Test IWSPS Hybrid Scoring Interface (Update 3 Rules) chạy thành công!")
