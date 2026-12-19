import json
import pandas as pd
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
DATA_TEACHES = ROOT / "data" / "03_processed" / "data_teaches_B"
GOLD_FILE = ROOT / "data" / "benchmark" / "gold_dataset_httt_specialized.csv"

gold = pd.read_csv(GOLD_FILE, encoding="utf-8-sig")
v_col = "verdict (1=co, 0=khong)"

accepted_details = {}
for course_dir in DATA_TEACHES.iterdir():
    if not course_dir.is_dir() or course_dir.name.startswith("_"):
        continue
    ma_hp = course_dir.name
    summary_file = course_dir / "_summary.json"
    if summary_file.exists():
        with open(summary_file, encoding='utf-8') as f:
            data = json.load(f)
        for item in data.get("skills", []) + data.get("knowledges", []) + data.get("knowledge", []):
            lbl = item.get("preferred_label", item.get("esco_label", "")).strip().lower()
            status = str(item.get("decision_status", "")).upper()
            map_res = item.get("mapping_result", 1 if status == "ACCEPT" else 0)
            if status == "ACCEPT" or map_res == 1:
                accepted_details[(ma_hp, lbl)] = item

print("=" * 85)
print("CHI TIẾT 12 MẪU FALSE POSITIVE (FP): Pipeline đoán CÓ (1), nhưng Ground Truth là KHÔNG (0)")
print("=" * 85)

fp_count = 0
for idx, row in gold.iterrows():
    c_code = row['course_code']
    c_name = row['course_name']
    lbl = str(row['esco_label']).strip().lower()
    y_true = int(row[v_col])
    
    is_pred = 1 if (c_code, lbl) in accepted_details else 0
    if is_pred == 1 and y_true == 0:
        fp_count += 1
        detail = accepted_details.get((c_code, lbl), {})
        reason = detail.get("llm_reasoning", "")
        quote = detail.get("llm_evidence_quote", "")
        score = detail.get("final_score", detail.get("confidence", ""))
        ai_base = row.get("ai_suggestion", "N/A")
        notes = row.get("Ghi chu", row.get("Ghi chú", ""))
        print(f"[{fp_count}] Môn: {c_code} - {c_name}")
        print(f"    - ESCO Skill      : {row['esco_label']}")
        print(f"    - Baseline cũ đoán: {ai_base}")
        print(f"    - Ghi chú chuyên gia: {notes}")
        print(f"    - Bằng chứng quote: \"{quote}\"")
        print(f"    - LLM Reasoning   : {reason}")
        print("-" * 85)

