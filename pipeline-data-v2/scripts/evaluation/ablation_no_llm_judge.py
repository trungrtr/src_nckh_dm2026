"""
Ablation Study: Full Pipeline (voi LLM Judge) vs No-LLM-Judge
Danh gia tren bo Gold OWA da tham dinh hau kiem (gold_data_updated.csv)
"""
import pandas as pd
import sys
sys.stdout.reconfigure(encoding="utf-8")

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[2]
GOLD_FILE  = str(BASE_DIR / "data" / "benchmark" / "gold_data_updated.csv")
EXPORT_DIR = str(BASE_DIR / "data" / "export" / "final_kg_export_legacy_httt")
REVIEW_FILE= str(BASE_DIR / "data" / "benchmark" / "review_fp_187.csv")
COURSES    = ["SC6014","IT6204","SC6206","SC6268","SC6236"]
RELS       = ["TEACHES_SKILL","TEACHES_KNOWLEDGE","SUPPORTS_SKILL","SUPPORTS_KNOWLEDGE"]

# 1. Load Gold OWA (164 edges)
df_gold = pd.read_csv(GOLD_FILE, encoding="utf-8-sig")
gold_edges = set()
for _, row in df_gold.iterrows():
    gold_edges.add((str(row["course_code"]).strip(), str(row["relation"]).strip(), str(row["esco_label"]).strip()))
print(f"[GOLD] Tong so Gold Edges (OWA): {len(gold_edges)}")

# 2. ESCO label map
df_esco   = pd.read_csv(f"{EXPORT_DIR}\\KyNangESCO.csv")
esco_dict = dict(zip(df_esco["skill_uri"], df_esco["preferred_label"]))

# 3. Full pipeline predicted (da qua Layer 05 LLM Judge)
pred_full = set()
for rel in RELS:
    df_rel = pd.read_csv(f"{EXPORT_DIR}\\rel_{rel}.csv")
    df_rel = df_rel[df_rel["source_id"].isin(COURSES)]
    for _, row in df_rel.iterrows():
        label = esco_dict.get(row["target_id"], row["target_id"])
        pred_full.add((row["source_id"], rel, label))
print(f"[FULL] Predicted edges (sau LLM Judge): {len(pred_full)}")

# 4. No-LLM-Judge = full edges + phuc hoi cac edges trong review_fp_187
# review_fp_187 = tap cac canh model predict nhung khong co trong gold goc CWA
# = cac canh Cross-Encoder accept nhung chua qua / bi filter boi LLM Judge
pred_no_judge = set(pred_full)
restored = 0
df_rev = pd.read_csv(REVIEW_FILE, encoding="utf-8-sig")
for _, row in df_rev.iterrows():
    edge = (str(row["course_code"]).strip(), str(row["relation"]).strip(), str(row["esco_label"]).strip())
    if edge not in pred_full:
        pred_no_judge.add(edge)
        restored += 1
print(f"[NO-JUDGE] Phuc hoi them tu review_fp_187: {restored} edges")
print(f"[NO-JUDGE] Tong No-Judge predicted edges:  {len(pred_no_judge)}")

# 5. Tinh metrics
def calc(pred, gold, label):
    tp_set = pred & gold
    fp_set = pred - gold
    fn_set = gold - pred
    tp, fp, fn = len(tp_set), len(fp_set), len(fn_set)
    prec = tp/(tp+fp) if (tp+fp)>0 else 0.0
    rec  = tp/(tp+fn) if (tp+fn)>0 else 0.0
    f1   = 2*prec*rec/(prec+rec) if (prec+rec)>0 else 0.0
    pred_s = {(c,s) for (c,r,s) in pred}
    gold_s = {(c,s) for (c,r,s) in gold}
    tp_s=len(pred_s&gold_s); fp_s=len(pred_s-gold_s); fn_s=len(gold_s-pred_s)
    p_s = tp_s/(tp_s+fp_s) if (tp_s+fp_s)>0 else 0.0
    r_s = tp_s/(tp_s+fn_s) if (tp_s+fn_s)>0 else 0.0
    f1_s= 2*p_s*r_s/(p_s+r_s) if (p_s+r_s)>0 else 0.0
    print(f"\n{'='*62}")
    print(f"  VARIANT: {label}")
    print(f"{'='*62}")
    print(f"  Predicted edges       : {len(pred):>5}")
    print(f"  Gold edges (OWA)      : {len(gold):>5}")
    print(f"  True Positives  (TP)  : {tp:>5}")
    print(f"  False Positives (FP)  : {fp:>5}")
    print(f"  False Negatives (FN)  : {fn:>5}")
    print(f"  -------------------------------------------")
    print(f"  Precision [Strict]    : {prec:.4f}  ({prec:.2%})")
    print(f"  Recall    [Strict]    : {rec:.4f}  ({rec:.2%})")
    print(f"  F1-Score  [Strict]    : {f1:.4f}  ({f1:.2%})")
    print(f"  -------------------------------------------")
    print(f"  Precision [Relaxed]   : {p_s:.4f}  ({p_s:.2%})")
    print(f"  Recall    [Relaxed]   : {r_s:.4f}  ({r_s:.2%})")
    print(f"  F1-Score  [Relaxed]   : {f1_s:.4f}  ({f1_s:.2%})")
    return dict(predicted=len(pred),gold=len(gold),tp=tp,fp=fp,fn=fn,
                prec=prec,rec=rec,f1=f1,p_s=p_s,r_s=r_s,f1_s=f1_s)

r_full     = calc(pred_full,     gold_edges, "FULL PIPELINE  (co LLM Judge - Layer 05)")
r_no_judge = calc(pred_no_judge, gold_edges, "NO LLM JUDGE   (chi Cross-Encoder - Layer 04)")

# 6. Delta
print(f"\n{'='*62}")
print(f"  DELTA: Full Pipeline - No LLM Judge")
print(f"{'='*62}")
print(f"  DeltaPredicted     : {r_full['predicted']-r_no_judge['predicted']:+d}")
print(f"  DeltaTP            : {r_full['tp']-r_no_judge['tp']:+d}")
print(f"  DeltaFP            : {r_full['fp']-r_no_judge['fp']:+d}")
print(f"  DeltaPrecision     : {(r_full['prec']-r_no_judge['prec'])*100:+.2f}%")
print(f"  DeltaRecall        : {(r_full['rec']-r_no_judge['rec'])*100:+.2f}%")
print(f"  DeltaF1 (Strict)   : {(r_full['f1']-r_no_judge['f1'])*100:+.2f}%")
print(f"  DeltaF1 (Relaxed)  : {(r_full['f1_s']-r_no_judge['f1_s'])*100:+.2f}%")
note = "CAI THIEN" if r_full["f1"] > r_no_judge["f1"] else "KHONG CAI THIEN"
print(f"\n  Ket luan: LLM Judge {note} F1 so voi chi dung Cross-Encoder")
print(f"{'='*62}")
