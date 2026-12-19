import sys
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

export_dir = 'd:/NCKH_2026/src/httt_specialized_mapping/data/export/final_kg_export'

occ_df = pd.read_csv(f'{export_dir}/Occupation.csv')
req_ess = pd.read_csv(f'{export_dir}/rel_REQUIRES_ESSENTIAL.csv')
t_s = pd.read_csv(f'{export_dir}/rel_TEACHES_SKILL.csv')
t_k = pd.read_csv(f'{export_dir}/rel_TEACHES_KNOWLEDGE.csv')
s_s = pd.read_csv(f'{export_dir}/rel_SUPPORTS_SKILL.csv')
s_k = pd.read_csv(f'{export_dir}/rel_SUPPORTS_KNOWLEDGE.csv')
skill_df = pd.read_csv(f'{export_dir}/Skill.csv')
course_df = pd.read_csv(f'{export_dir}/Course.csv')

skill_labels = dict(zip(skill_df['skill_uri'], skill_df['preferred_label']))
course_names = dict(zip(course_df['ma_hoc_phan'], course_df['ten_vi']))

# Direct teaching
t_all = pd.concat([t_s, t_k])
teaches_skills = set(t_all['target_id'])

# Supporting relations
s_all = pd.concat([s_s, s_k])
all_taught_supported = teaches_skills.union(set(s_all['target_id']))

target_occupations = [
    'Software/System Tester',
    'user interface developer',
    'database designer',
    'data analyst',
    'Cloud Engineer',
    'ICT help desk agent'
]

print("=" * 90)
print(f"{'Nghề nghiệp':<26} | {'Kỹ năng bao phủ':<18} | {'Độ phủ (%)':<12} | {'Chưa có bằng chứng':<20}")
print("-" * 90)

for target in target_occupations:
    occ_rows = occ_df[occ_df['preferred_label'].str.lower() == target.lower()]
    if occ_rows.empty:
        continue
    occ_row = occ_rows.iloc[0]
    occ_uri = occ_row['occupation_uri']
    occ_name = occ_row['preferred_label']
    
    ess_rows = req_ess[req_ess['source_id'] == occ_uri]
    total_ess = len(ess_rows)
    ess_skills = set(ess_rows['target_id'])
    
    covered_teaches = ess_skills.intersection(teaches_skills)
    cov_count = len(covered_teaches)
    cov_pct = (cov_count / total_ess * 100) if total_ess > 0 else 0.0
    missing_count = total_ess - cov_count
    
    # Also with supports
    covered_all = ess_skills.intersection(all_taught_supported)
    cov_all_count = len(covered_all)
    cov_all_pct = (cov_all_count / total_ess * 100) if total_ess > 0 else 0.0
    
    print(f"{occ_name:<26} | {cov_count}/{total_ess} ({cov_pct:.1f}%) | {cov_pct:.1f}% | {missing_count} kỹ năng")

print("\n" + "=" * 90)
print("CHI TIẾT TỪNG NGHỀ: CÁC KỸ NĂNG ĐƯỢC BAO PHỦ VÀ HỌC PHẦN GIẢNG DẠY:")
print("=" * 90)

for target in target_occupations:
    occ_rows = occ_df[occ_df['preferred_label'].str.lower() == target.lower()]
    occ_row = occ_rows.iloc[0]
    occ_uri = occ_row['occupation_uri']
    occ_name = occ_row['preferred_label']
    
    ess_rows = req_ess[req_ess['source_id'] == occ_uri]
    total_ess = len(ess_rows)
    ess_skills = set(ess_rows['target_id'])
    covered_teaches = ess_skills.intersection(teaches_skills)
    missing_skills = ess_skills - covered_teaches
    
    # Courses teaching these covered skills
    c_list = t_all[t_all['target_id'].isin(covered_teaches)]['source_id'].unique()
    c_names = [f"{c} ({course_names.get(c, '')})" for c in sorted(c_list)]
    
    cov_pct = (len(covered_teaches) / total_ess * 100) if total_ess > 0 else 0.0
    print(f"\n--- {occ_name.upper()} ---")
    print(f"Tổng số kỹ năng thiết yếu: {total_ess}")
    print(f"Kỹ năng được giảng dạy trực tiếp: {len(covered_teaches)} / {total_ess} ({cov_pct:.1f}%)")
    print(f"Kỹ năng chưa có bằng chứng: {len(missing_skills)}")
    print(f"Các học phần chuyên ngành giảng dạy chính ({len(c_list)} môn):")
    for cn in c_names:
        print(f"   + {cn}")
    print("Danh sách kỹ năng được bao phủ:")
    for sk in sorted(covered_teaches):
        print(f"   * {skill_labels.get(sk, sk)}")
    print("Mẫu một số kỹ năng chưa được bao phủ (Khoảng trống - Gap):")
    for sk in list(missing_skills)[:5]:
        print(f"   - {skill_labels.get(sk, sk)}")

