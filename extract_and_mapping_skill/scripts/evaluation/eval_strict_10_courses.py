import sys
import pandas as pd
import numpy as np
from pathlib import Path

# Đảm bảo hiển thị UTF-8 trên console Windows
sys.stdout.reconfigure(encoding='utf-8')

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

def main():
    run_dir = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\data\03_processed\strict_review_runs\20261024_204657_036300")
    gold_file = run_dir / "gold_dataset_final.csv"

    if not gold_file.exists():
        print("[!] Không tìm thấy file gold_dataset_final.csv")
        return

    gold = pd.read_csv(gold_file, encoding="utf-8-sig")
    v_col = "verdict (1=co, 0=khong)"
    
    y_gold = gold[v_col].astype(int).values
    pred_ai = gold['ai_suggestion'].str.startswith('1').astype(int).values

    print("=" * 80)
    print("      ĐÁNH GIÁ HIỆU NĂNG MÔ HÌNH AI TRÊN TẬP 10 HỌC PHẦN BENCHMARK")
    print("=" * 80)
    
    tp, fp, fn, tn, p, r, f1, acc = calc_metrics(y_gold, pred_ai)
    print(f"Tổng số mẫu đánh giá : {len(y_gold)} (CÓ: {np.sum(y_gold == 1)}, KHÔNG: {np.sum(y_gold == 0)})")
    print(f"Confusion Matrix     : TP={tp}, FP={fp}, FN={fn}, TN={tn}")
    print(f"Precision (Độ chính xác) : {p*100:.2f}%")
    print(f"Recall (Độ bao phủ)     : {r*100:.2f}%")
    print(f"F1-Score                 : {f1*100:.2f}%")
    print(f"Accuracy (Độ chính xác tổng thể): {acc*100:.2f}%")

    print("\n" + "=" * 80)
    print("      CHI TIẾT HIỆU NĂNG THEO TỪNG HỌC PHẦN")
    print("=" * 80)
    courses = gold['course_code'].unique()
    rows = []
    for c in courses:
        mask = (gold['course_code'] == c).values
        c_yt = y_gold[mask]
        c_yp = pred_ai[mask]
        c_name = gold.loc[mask, 'course_name'].iloc[0]
        c_tp, c_fp, c_fn, c_tn, c_p, c_r, c_f1, c_acc = calc_metrics(c_yt, c_yp)
        rows.append({
            'Mã HP': c,
            'Tên Học Phần': c_name,
            'Số mẫu': len(c_yt),
            'Gold Pos': int(np.sum(c_yt == 1)),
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
    main()
