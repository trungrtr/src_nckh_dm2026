import sys
import json
import pandas as pd
import numpy as np
from pathlib import Path

# UTF-8 encoding for console
sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
DATA_TEACHES = ROOT / "data" / "03_processed" / "data_teaches_B"
GOLD_FILE = ROOT / "data" / "benchmark" / "gold_dataset_httt_specialized.csv"

def calc_metrics(y_true, y_pred):
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())
    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    acc = (tp + tn) / len(y_true) if len(y_true) > 0 else 0.0
    return tp, fp, fn, tn, p, r, f1, acc

def evaluate():
    if not GOLD_FILE.exists():
        print(f"[!] Không tìm thấy file benchmark: {GOLD_FILE}")
        return

    gold = pd.read_csv(GOLD_FILE, encoding="utf-8-sig")
    v_col = "verdict (1=co, 0=khong)"
    
    # Load all accepted skills/knowledges from data_teaches_B
    accepted_map = {} # (course_code, esco_label.lower()) -> bool
    
    if DATA_TEACHES.exists():
        for course_dir in DATA_TEACHES.iterdir():
            if not course_dir.is_dir() or course_dir.name.startswith("_"):
                continue
            ma_hp = course_dir.name
            summary_file = course_dir / "_summary.json"
            if summary_file.exists():
                try:
                    with open(summary_file, encoding='utf-8') as f:
                        data = json.load(f)
                    for item in data.get("skills", []) + data.get("knowledges", []) + data.get("knowledge", []):
                        lbl = item.get("preferred_label", item.get("esco_label", "")).strip().lower()
                        status = str(item.get("decision_status", "")).upper()
                        map_res = item.get("mapping_result", 1 if status == "ACCEPT" else 0)
                        if status == "ACCEPT" or map_res == 1:
                            accepted_map[(ma_hp, lbl)] = True
                except Exception as e:
                    print(f"Error reading {summary_file}: {e}")

    # Evaluate predictions
    y_true = gold[v_col].astype(int).values
    pred_pipeline = []
    
    for _, row in gold.iterrows():
        c_code = row['course_code']
        lbl = str(row['esco_label']).strip().lower()
        is_acc = 1 if accepted_map.get((c_code, lbl), False) else 0
        pred_pipeline.append(is_acc)
        
    pred_pipeline = np.array(pred_pipeline)
    pred_baseline = gold['ai_suggestion'].str.startswith('1').astype(int).values if 'ai_suggestion' in gold.columns else None

    print("=" * 85)
    print("      ĐÁNH GIÁ HIỆU NĂNG TRÊN TẬP HỌC PHẦN CHUYÊN NGÀNH HTTT (BENCHMARK ĐÃ LỌC)")
    print("=" * 85)
    print(f"File Ground Truth : {GOLD_FILE.name}")
    print(f"Số lượng học phần : {gold['course_code'].nunique()} môn chuyên ngành")
    print(f"Danh sách học phần: {sorted(gold['course_code'].unique().tolist())}")
    print(f"Tổng số mẫu       : {len(y_true)} (Dương tính/CÓ: {np.sum(y_true == 1)}, Âm tính/KHÔNG: {np.sum(y_true == 0)})")
    print("-" * 85)
    
    tp, fp, fn, tn, p, r, f1, acc = calc_metrics(y_true, pred_pipeline)
    print(f"Confusion Matrix   : TP={tp}, FP={fp}, FN={fn}, TN={tn}")
    print(f"Precision (Độ chính xác)        : {p*100:.2f}%")
    print(f"Recall (Độ bao phủ)            : {r*100:.2f}%")
    print(f"F1-Score                        : {f1*100:.2f}%")
    print(f"Accuracy (Độ chính xác tổng thể): {acc*100:.2f}%")
    
    if pred_baseline is not None:
        tp_b, fp_b, fn_b, tn_b, p_b, r_b, f1_b, acc_b = calc_metrics(y_true, pred_baseline)
        print("\n" + "=" * 85)
        print("SO SÁNH VỚI BASELINE CŨ TRÊN CÙNG TẬP CHUYÊN NGÀNH:")
        print(f"{'Chỉ số':<25} | {'Baseline':<15} | {'Pipeline V2':<15} | {'Delta':<10}")
        print("-" * 75)
        print(f"{'Precision':<25} | {p_b*100:.2f}%{'':<9} | {p*100:.2f}%{'':<9} | {(p - p_b)*100:+.2f}%")
        print(f"{'Recall':<25} | {r_b*100:.2f}%{'':<9} | {r*100:.2f}%{'':<9} | {(r - r_b)*100:+.2f}%")
        print(f"{'F1-Score':<25} | {f1_b*100:.2f}%{'':<9} | {f1*100:.2f}%{'':<9} | {(f1 - f1_b)*100:+.2f}%")
        print(f"{'Accuracy':<25} | {acc_b*100:.2f}%{'':<9} | {acc*100:.2f}%{'':<9} | {(acc - acc_b)*100:+.2f}%")

    print("\n" + "=" * 85)
    print("CHI TIẾT HIỆU NĂNG THEO TỪNG HỌC PHẦN CHUYÊN NGÀNH:")
    print("=" * 85)
    rows = []
    for c in sorted(gold['course_code'].unique()):
        mask = (gold['course_code'] == c).values
        c_yt = y_true[mask]
        c_yp = pred_pipeline[mask]
        c_name = gold.loc[mask, 'course_name'].iloc[0] if 'course_name' in gold.columns else c
        c_tp, c_fp, c_fn, c_tn, c_p, c_r, c_f1, c_acc = calc_metrics(c_yt, c_yp)
        rows.append({
            'Mã HP': c,
            'Tên Học Phần': c_name[:35],
            'Mẫu': len(c_yt),
            'Gold CÓ': int(np.sum(c_yt == 1)),
            'TP': c_tp,
            'FP': c_fp,
            'FN': c_fn,
            'TN': c_tn,
            'Precision': f"{c_p*100:.1f}%",
            'Recall': f"{c_r*100:.1f}%",
            'F1': f"{c_f1*100:.1f}%",
            'Accuracy': f"{c_acc*100:.1f}%"
        })
    print(pd.DataFrame(rows).to_string(index=False))

if __name__ == "__main__":
    evaluate()

