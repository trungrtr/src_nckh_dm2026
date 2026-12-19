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
course_df = pd.read_csv(f'{export_dir}/Course.csv')
course_names = dict(zip(course_df['ma_hoc_phan'], course_df['ten_vi']))

t_all = pd.concat([t_s, t_k])
teaches_skills = set(t_all['target_id'])

all_rels = pd.concat([t_s, t_k, s_s, s_k])
all_skills = set(all_rels['target_id'])

ranked = []
for idx, row in occ_df.iterrows():
    uri = row['occupation_uri']
    lbl = row['preferred_label']
    ess = set(req_ess[req_ess['source_id'] == uri]['target_id'])
    total_ess = len(ess)
    if total_ess == 0:
        continue
    cov_teaches = ess.intersection(teaches_skills)
    cov_all = ess.intersection(all_skills)
    
    pct_t = len(cov_teaches) / total_ess * 100
    pct_all = len(cov_all) / total_ess * 100
    
    # teaching courses
    c_list = t_all[t_all['target_id'].isin(cov_teaches)]['source_id'].unique().tolist()
    c_display = [f"{c} ({course_names.get(c, '')})" for c in sorted(c_list)]
    
    ranked.append({
        'label': lbl,
        'cov_t': len(cov_teaches),
        'total_ess': total_ess,
        'pct_t': pct_t,
        'cov_all': len(cov_all),
        'pct_all': pct_all,
        'gap': total_ess - len(cov_teaches),
        'courses': c_display
    })

ranked.sort(key=lambda x: x['pct_t'], reverse=True)

print("=" * 100)
print(f"{'Hạng':<5} | {'Nghề nghiệp ESCO':<38} | {'Độ phủ TEACHES':<18} | {'Khoảng trống':<14} | {'Độ phủ All (%)'}")
print("-" * 100)
for i, r in enumerate(ranked):
    lbl = r['label']
    cov_str = f"{r['cov_t']}/{r['total_ess']} ({r['pct_t']:.1f}%)"
    gap_str = f"{r['gap']} kỹ năng"
    all_str = f"{r['pct_all']:.1f}%"
    print(f"{i+1:<5} | {lbl:<38} | {cov_str:<18} | {gap_str:<14} | {all_str}")

print("\n" + "=" * 100)
print("CHI TIẾT TOP 8 NGHỀ CÓ ĐỘ PHỦ CAO NHẤT:")
print("=" * 100)
for i, r in enumerate(ranked[:8]):
    print(f"\nTOP {i+1}: {r['label'].upper()}")
    print(f"  + Độ phủ giảng dạy trực tiếp : {r['cov_t']}/{r['total_ess']} ({r['pct_t']:.1f}%)")
    print(f"  + Độ phủ gồm cả kỹ năng bổ trợ: {r['cov_all']}/{r['total_ess']} ({r['pct_all']:.1f}%)")
    print(f"  + Khoảng trống kỹ năng (R3)  : {r['gap']} kỹ năng")
    print(f"  + Học phần chuyên ngành phụ trách ({len(r['courses'])} môn):")
    for c in r['courses'][:5]:
        print(f"      - {c}")
    if len(r['courses']) > 5:
        print(f"      - ... và {len(r['courses']) - 5} học phần khác")

