import sys
sys.path.append('.')
from scoring_interface import CareerScorer
import numpy as np

scorer = CareerScorer()

job_name = "Quản trị viên cơ sở dữ liệu"
hp_name = "Bóng bàn 2"

job_id = [k for k,v in scorer.nn_idx_to_id.items() if job_name.lower() in v.lower()][0]
hp_id = [k for k,v in scorer.hp_idx_to_id.items() if hp_name.lower() in v.lower()][0]

print(f"Job ID: {job_id}, Job Name: {scorer.nn_idx_to_id[job_id]}")
print(f"HP ID: {hp_id}, HP Name: {scorer.hp_idx_to_id[hp_id]}")

# Debug logic inside get_career_scores
nn_idx = scorer.nn_id_to_idx[job_id]
raw_embed = scorer.csls_matrix[nn_idx]
min_e, max_e = np.min(raw_embed), np.max(raw_embed)
norm_embed = (raw_embed - min_e) / (max_e - min_e) * 100.0

path_scores = np.zeros_like(raw_embed)
job_skills = scorer.job_skill_w.get(job_id, {})
for hp_id_str, h_idx in scorer.hp_id_to_idx.items():
    c_skills = scorer.course_skill_w.get(hp_id_str, {})
    score = 0.0
    for s, cw in c_skills.items():
        if s in job_skills:
            score += cw * job_skills[s]
    path_scores[h_idx] = score

max_p = np.max(path_scores)
norm_path = (path_scores / max_p) * 100.0 if max_p > 0 else np.zeros_like(path_scores)

target_hp_idx = scorer.hp_id_to_idx[hp_id]

print(f"\n--- DEBUG {hp_name} ---")
print(f"Raw CSLS: {raw_embed[target_hp_idx]:.4f}")
print(f"Norm Embed: {norm_embed[target_hp_idx]:.4f}")
print(f"Raw Path: {path_scores[target_hp_idx]:.4f}")
print(f"Norm Path: {norm_path[target_hp_idx]:.4f}")
print(f"Final Score: {0.75 * norm_path[target_hp_idx] + 0.25 * norm_embed[target_hp_idx]:.4f}")

print(f"\n--- Top 5 Norm Embed ---")
top5_embed = np.argsort(norm_embed)[::-1][:5]
for idx in top5_embed:
    print(f"{scorer.hp_idx_to_id[idx]}: {norm_embed[idx]:.4f}")
