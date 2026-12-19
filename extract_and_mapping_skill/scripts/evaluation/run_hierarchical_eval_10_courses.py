import sys
import os
import json
import pandas as pd
import numpy as np
from pathlib import Path
from dotenv import load_dotenv

# UTF-8 for console
sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

ROOT = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill")
PIPELINE_SRC = ROOT / "src" / "transform" / "esco-skill-mapping" / "src"
if str(PIPELINE_SRC) not in sys.path:
    sys.path.insert(0, str(PIPELINE_SRC))

from teaches_skill_pipeline_B.models.schemas import EvidenceUnit, FusedCandidate
from teaches_skill_pipeline_B.layers.layer_04_reranking import TieredCandidate
from teaches_skill_pipeline_B.layers.layer_05_llm_verification import LLMVerificationLayer
from teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig

RUN_DIR = ROOT / 'data' / '03_processed' / 'strict_review_runs' / '20261024_204657_036300'
STAGES_DIR = RUN_DIR / 'pipeline_outputs' / '_stages'
GOLD_FILE = RUN_DIR / 'gold_dataset_final.csv'

COURSE_METADATA = {
    "IT6218": {"title": "Hệ quản trị cơ sở dữ liệu", "type": "SPECIALIZED"},
    "BS6019_BS": {"title": "Nhập môn nghiên cứu khoa học", "type": "FOUNDATIONAL"},
    "BS6042_BS": {"title": "Xác suất thống kê", "type": "FOUNDATIONAL"},
    "IT6204": {"title": "Phân tích và thiết kế hệ thống", "type": "CORE"},
    "SC6013": {"title": "Quản lý dự án công nghệ thông tin", "type": "CORE"},
    "SC6200": {"title": "Mã hóa an toàn", "type": "CORE"},
    "SC6206": {"title": "Cơ sở dữ liệu", "type": "FOUNDATIONAL"},
    "SC6229": {"title": "Hệ quản trị doanh nghiệp điện tử", "type": "CORE"},
    "SC6237": {"title": "Phân tích dữ liệu lớn", "type": "SPECIALIZED"},
    "SC6241": {"title": "Kiểm thử phần mềm", "type": "CORE"},
}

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
    print("=" * 80)
    print("CHẠY ĐÁNH GIÁ 10 HỌC PHẦN VỚI BIỆN PHÁP 3: HIERARCHICAL EVIDENCE CONTEXT")
    print("=" * 80)

    config = PipelineConfig()
    layer_05 = LLMVerificationLayer(config)

    all_verified_rows = []

    for c_code, meta in COURSE_METADATA.items():
        c_title = meta["title"]
        c_type = meta["type"]
        c_dir = STAGES_DIR / c_code

        # Load evidence units
        l005_path = c_dir / 'layer_005_evidence_builder.json'
        with open(l005_path, encoding='utf-8') as f:
            ev_data = json.load(f)['data']
        evidence_units = [EvidenceUnit(**u) for u in ev_data]

        # Load L4 candidates
        l4_path = c_dir / 'layer_04_reranking_decisions.json'
        with open(l4_path, encoding='utf-8') as f:
            l4_data = json.load(f)['data']['accepted_for_verification']

        candidates = [
            TieredCandidate(
                candidate=FusedCandidate(**item['candidate']),
                tier=item['tier'],
                confidence_level=item['confidence_level'],
                decision="ACCEPT"
            )
            for item in l4_data
        ]

        print(f"\n>>> Đang chạy Layer 05 cho {c_code} ({c_title} - {c_type}) | {len(candidates)} candidates...")
        verified = layer_05.run(
            candidates,
            c_title,
            evidence_units,
            course_type=c_type,
        )

        n_accept = sum(1 for c in verified if c.decision == "ACCEPT")
        n_review = sum(1 for c in verified if c.decision == "REVIEW")
        n_reject = sum(1 for c in verified if c.decision == "REJECT")
        print(f"    Kết quả: ACCEPT={n_accept}, REVIEW={n_review}, REJECT={n_reject}")

        for c in verified:
            all_verified_rows.append({
                "course_code": c_code,
                "course_title": c_title,
                "course_type": c_type,
                "esco_label": c.candidate.skill_label,
                "concept_type": c.candidate.concept_type,
                "tier": c.tier,
                "decision": c.decision,
                "reject_reason": c.reject_reason,
                "llm_reasoning": c.llm_reasoning,
            })

    # Save new verified candidates
    df_new = pd.DataFrame(all_verified_rows)
    out_csv = RUN_DIR / "measure_3_hierarchical_predictions.csv"
    df_new.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(f"\n[+] Đã lưu toàn bộ kết quả phân loại mới ra: {out_csv.name}")

    # Evaluate against Ground Truth
    gold = pd.read_csv(GOLD_FILE, encoding="utf-8-sig")
    v_col = "verdict (1=co, 0=khong)"

    # Match df_new with gold
    merged = pd.merge(
        gold,
        df_new[['course_code', 'esco_label', 'decision', 'reject_reason', 'llm_reasoning']],
        on=['course_code', 'esco_label'],
        how='inner'
    )

    y_true = merged[v_col].astype(int).values
    pred_baseline = merged['ai_suggestion'].str.startswith('1').astype(int).values
    pred_measure_3 = (merged['decision'] == 'ACCEPT').astype(int).values

    print("\n" + "=" * 80)
    print("SO SÁNH HIỆU NĂNG: TRƯỚC (BASELINE) VS SAU (BIỆN PHÁP 3 - HIERARCHICAL CONTEXT)")
    print("=" * 80)

    tp_b, fp_b, fn_b, tn_b, p_b, r_b, f1_b, acc_b = calc_metrics(y_true, pred_baseline)
    tp_3, fp_3, fn_3, tn_3, p_3, r_3, f1_3, acc_3 = calc_metrics(y_true, pred_measure_3)

    print(f"{'Chỉ số đánh giá':<30} | {'Trước cải tiến (Baseline)':<25} | {'Sau Biện pháp 3':<25} | {'Mức tăng (Delta)':<15}")
    print("-" * 105)
    print(f"{'True Positives (TP)':<30} | {tp_b:<25} | {tp_3:<25} | {f'{tp_3 - tp_b:+d}':<15}")
    print(f"{'False Positives (FP)':<30} | {fp_b:<25} | {fp_3:<25} | {f'{fp_3 - fp_b:+d}':<15}")
    print(f"{'False Negatives (FN)':<30} | {fn_b:<25} | {fn_3:<25} | {f'{fn_3 - fn_b:+d}':<15}")
    print(f"{'True Negatives (TN)':<30} | {tn_b:<25} | {tn_3:<25} | {f'{tn_3 - tn_b:+d}':<15}")
    print("-" * 105)
    print(f"{'Precision (Độ chính xác)':<30} | {f'{p_b*100:.2f}%':<25} | {f'{p_3*100:.2f}%':<25} | {f'{(p_3 - p_b)*100:+.2f}%':<15}")
    print(f"{'Recall (Độ bao phủ)':<30} | {f'{r_b*100:.2f}%':<25} | {f'{r_3*100:.2f}%':<25} | {f'{(r_3 - r_b)*100:+.2f}%':<15}")
    print(f"{'F1-Score':<30} | {f'{f1_b*100:.2f}%':<25} | {f'{f1_3*100:.2f}%':<25} | {f'{(f1_3 - f1_b)*100:+.2f}%':<15}")
    print(f"{'Accuracy (Độ chính xác)':<30} | {f'{acc_b*100:.2f}%':<25} | {f'{acc_3*100:.2f}%':<25} | {f'{(acc_3 - acc_b)*100:+.2f}%':<15}")

    print("\n" + "=" * 80)
    print("CHI TIẾT HIỆU NĂNG SAU BIỆN PHÁP 3 THEO TỪNG HỌC PHẦN")
    print("=" * 80)
    courses = gold['course_code'].unique()
    rows = []
    for c in courses:
        mask = (merged['course_code'] == c).values
        c_yt = y_true[mask]
        c_yp = pred_measure_3[mask]
        c_name = COURSE_METADATA.get(c, {}).get("title", c)
        c_tp, c_fp, c_fn, c_tn, c_p, c_r, c_f1, c_acc = calc_metrics(c_yt, c_yp)
        rows.append({
            'Mã HP': c,
            'Tên Học Phần': c_name,
            'Mẫu': len(c_yt),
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
