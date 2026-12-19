import pandas as pd
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
GOLD_FILE = ROOT / "data" / "benchmark" / "gold_dataset_httt_specialized.csv"
gold = pd.read_csv(GOLD_FILE, encoding="utf-8-sig")

print("Columns in benchmark:", gold.columns.tolist())

print("\n--- Tất cả 23 mẫu của môn SC6241 (Kiểm thử phần mềm) trong Ground Truth: ---")
sc6241 = gold[gold['course_code'] == 'SC6241']
for idx, r in sc6241.iterrows():
    v = r['verdict (1=co, 0=khong)']
    ai = r.get('ai_suggestion', '')
    cols = [f"{c}={r[c]}" for c in gold.columns if c not in ['course_code', 'course_name', 'esco_label', 'verdict (1=co, 0=khong)', 'ai_suggestion'] and pd.notna(r[c])]
    extra = " | ".join(cols)
    print(f"  • {r['esco_label']:<40} | Verdict: {v} | AI_old: {ai} | {extra}")

