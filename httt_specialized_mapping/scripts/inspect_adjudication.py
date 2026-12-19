import pandas as pd
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding='utf-8')

p = Path(r"d:\NCKH_2026\src\httt_specialized_mapping\data\benchmark\gold_dataset_httt_specialized.csv")
df = pd.read_csv(p)

hc = df[df['consensus_type'].str.contains('HỘI CHẨN', na=False)]
print(f"Tổng số trường hợp HỘI CHẨN: {len(hc)}")

for idx, r in hc.iterrows():
    v = r['verdict (1=co, 0=khong)']
    cid = r['id']
    code = r['course_code']
    notes = r['user_notes']
    print(f"ID {cid:>3} | {code} | Final Verdict: {v} | Notes: {notes}")

