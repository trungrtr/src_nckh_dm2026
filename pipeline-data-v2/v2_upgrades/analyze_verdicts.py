import pandas as pd
from collections import Counter

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[1]
df_blind = pd.read_csv(BASE_DIR / "data" / "benchmark" / "blind_review_candidates.csv")
df_sys = pd.read_csv(BASE_DIR / "v2_upgrades" / "pooled_internal_with_systems.csv")

merged = pd.merge(df_blind, df_sys[['candidate_id', '_internal_systems']], on='candidate_id', how='left')
accepted = merged[merged['user_verdict'] == 1]
rejected = merged[merged['user_verdict'] == 0]

print(f"Total blind reviewed: {len(df_blind)}")
print(f"Total accepted (1): {len(accepted)} ({len(accepted)/len(df_blind)*100:.2f}%)")
print(f"Total rejected (0): {len(rejected)} ({len(rejected)/len(df_blind)*100:.2f}%)")

print("\n--- Accepted Candidates by Course ---")
print(accepted['course_code'].value_counts())

print("\n--- Accepted Candidates List ---")
for idx, r in accepted.iterrows():
    print(f"[{r['course_code']}] {r['esco_label']} <-- Proposed by: {r['_internal_systems']}")

print("\n--- System Contribution to Accepted Candidates ---")
counts = Counter()
for s in accepted['_internal_systems']:
    for sys_name in str(s).split(', '):
        counts[sys_name.strip()] += 1
for k, v in counts.most_common():
    print(f"  {k}: {v}/{len(accepted)} ({v/len(accepted)*100:.1f}%)")

print("\n--- System Breakdown for ALL 72 Candidates ---")
all_counts = Counter()
for s in merged['_internal_systems']:
    for sys_name in str(s).split(', '):
        all_counts[sys_name.strip()] += 1
for k, v in all_counts.most_common():
    acc_k = counts[k]
    print(f"  {k}: Total proposed {v}, Accepted {acc_k} (Precision: {acc_k/v*100:.1f}%)")
