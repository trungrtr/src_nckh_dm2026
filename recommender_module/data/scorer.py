import os
import json
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from typing import Dict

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
    Scoring Interface - Contract API giữa Phase 2 (Embedding) và Phase 3 (Knapsack/Sequencing).
    
    Implement thuật toán IWSPS (Importance-Weighted Semantic Path Scoring):
    Final Score = 0.75 * Path_Score + 0.25 * Embed_Score
    """
    def __init__(self, emb_dir="d:/NCKH_2026/src/embedding_module/data/embeddings", raw_dir="d:/NCKH_2026/src/embedding_module/data/raw", csls_k=2):
        self.csls_k = csls_k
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
        
        # 2. Precompute components
        self._precompute_csls()
        self._precompute_paths()
        
    def _precompute_csls(self):
        sim_matrix = cosine_similarity(self.nn_emb, self.hp_emb)
        nn_topK_mean = np.sort(sim_matrix, axis=1)[:, -self.csls_k:].mean(axis=1)
        hp_topK_mean = np.sort(sim_matrix, axis=0)[-self.csls_k:, :].mean(axis=0)
        self.csls_matrix = 2 * sim_matrix - nn_topK_mean[:, None] - hp_topK_mean[None, :]
        
    def _precompute_paths(self):
        df_t = pd.read_csv(os.path.join(self.raw_dir, "rel_TEACHES_SKILL.csv"))
        df_s = pd.read_csv(os.path.join(self.raw_dir, "rel_SUPPORTS_SKILL.csv"))
        df_r = pd.read_csv(os.path.join(self.raw_dir, "rel_REQUIRES_SKILL.csv"))
        
        self.course_skill_w = {}
        for _, row in df_t.iterrows():
            c, s = str(row['source_id']), str(row['target_id'])
            if c not in self.course_skill_w: self.course_skill_w[c] = {}
            self.course_skill_w[c][s] = max(self.course_skill_w[c].get(s, 0.0), 1.0)
            
        for _, row in df_s.iterrows():
            c, s = str(row['source_id']), str(row['target_id'])
            if c not in self.course_skill_w: self.course_skill_w[c] = {}
            self.course_skill_w[c][s] = max(self.course_skill_w[c].get(s, 0.0), 0.6)
            
        self.job_skill_w = {}
        self.job_total_w = {}
        for _, row in df_r.iterrows():
            j, s = str(row['source_id']), str(row['target_id'])
            rel_f = 1.0 if str(row.get('relationType', '')).lower() == 'essential' else 0.5
            skill_f = 1.0 if str(row.get('skillType', '')).lower() == 'skill/competence' else 0.7
            
            if j not in self.job_skill_w: self.job_skill_w[j] = {}
            self.job_skill_w[j][s] = max(self.job_skill_w[j].get(s, 0.0), rel_f * skill_f)
            
        for j, skills in self.job_skill_w.items():
            self.job_total_w[j] = sum(skills.values())
            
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
            
    def get_career_scores(self, occupation_id: str, w_path: float = 0.75, w_embed: float = 0.25) -> Dict[str, float]:
        str_id = str(occupation_id)
        if str_id not in self.nn_id_to_idx:
            raise ValueError(f"Occupation ID {str_id} not found in embeddings.")
            
        nn_idx = self.nn_id_to_idx[str_id]
        
        # 1. CSLS
        raw_embed = self.csls_matrix[nn_idx]
        min_e = np.min(raw_embed)
        shifted_embed = raw_embed - min_e
        max_e = np.max(shifted_embed)
        norm_embed = (shifted_embed / max_e) * 100.0 if max_e > 0 else np.zeros_like(shifted_embed)
        
        # 2. Path Score
        path_scores = np.zeros_like(raw_embed)
        job_skills = self.job_skill_w.get(str_id, {})
        
        for hp_id_str, hp_idx in self.hp_id_to_idx.items():
            c_skills = self.course_skill_w.get(hp_id_str, {})
            path_weights = [cw * job_skills[s] for s, cw in c_skills.items() if s in job_skills]
            if path_weights:
                path_weights.sort(reverse=True)
                score = sum(w * (0.85 ** i) for i, w in enumerate(path_weights))
            else:
                score = 0.0
            path_scores[hp_idx] = score
            
        log_path = np.log1p(path_scores)
        log_p95 = np.log1p(self.global_path_p95)
        norm_path = np.clip(log_path / (log_p95 + 1e-8), 0, 1) * 100.0
                
        # Surface penalty
        occ_name = self.occ_names.get(str_id, "")
        for hp_id_str, hp_idx in self.hp_id_to_idx.items():
            hp_name = self.hp_names.get(hp_id_str, "")
            penalty = surface_overlap_penalty(hp_name, occ_name)
            norm_embed[hp_idx] *= penalty
            
        # Final
        final_scores = w_path * norm_path + w_embed * norm_embed
        
        score_dict = {}
        for hp_idx, score in enumerate(final_scores):
            hp_id = self.hp_idx_to_id[hp_idx]
            score_dict[hp_id] = round(float(score), 2)
            
        return score_dict

# Khởi tạo singleton instance để cache (nếu import module này)
_SCORER_INSTANCE = None

def get_score_matrix(
    use_csv: bool = True,
    csv_path: str = "",
    target_career_id: str = "",
    emb_dir: str = "d:/NCKH_2026/src/embedding_module/data/embeddings",
    raw_dir: str = "d:/NCKH_2026/src/embedding_module/data/raw"
) -> Dict[str, float]:
    """
    Wrapper function để không làm ảnh hưởng đến hệ thống hiện tại.
    """
    global _SCORER_INSTANCE
    
    if use_csv:
        from .parser import load_score_matrix_csv
        return load_score_matrix_csv(csv_path)
    else:
        if _SCORER_INSTANCE is None:
            _SCORER_INSTANCE = CareerScorer(emb_dir=emb_dir, raw_dir=raw_dir)
        return _SCORER_INSTANCE.get_career_scores(target_career_id)
