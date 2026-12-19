import pandas as pd, json, sys
sys.stdout.reconfigure(encoding="utf-8")

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[2]
GOLD_FILE  = str(BASE_DIR / "data" / "benchmark" / "gold_data_updated.csv")
EXPORT_DIR = str(BASE_DIR / "data" / "export" / "final_kg_export_legacy_httt")
COURSES    = ["SC6014","IT6204","SC6206","SC6268","SC6236"]
RELS       = ["TEACHES_SKILL","TEACHES_KNOWLEDGE","SUPPORTS_SKILL","SUPPORTS_KNOWLEDGE"]

LOCAL_PROCESSED_DIR = str(BASE_DIR / "data" / "03_processed" / "data_teaches_B_legacy_httt")
SUMMARY_DIRS = {
    c: f"{LOCAL_PROCESSED_DIR}\\{c}\\_summary.json" for c in COURSES
}

# 1. Gold OWA
df_gold = pd.read_csv(GOLD_FILE, encoding="utf-8-sig")
gold_edges = set()
for _, r in df_gold.iterrows():
    gold_edges.add((str(r["course_code"]).strip(), str(r["relation"]).strip(), str(r["esco_label"]).strip()))
print(f"[GOLD] {len(gold_edges)} edges (OWA)")

# 2. ESCO map
df_esco   = pd.read_csv(f"{EXPORT_DIR}/KyNangESCO.csv")
esco_dict = dict(zip(df_esco["skill_uri"], df_esco["preferred_label"]))

# 3. Full pipeline (sau LLM Judge) = final_kg_export
pred_full = set()
for rel in RELS:
    df_rel = pd.read_csv(f"{EXPORT_DIR}/rel_{rel}.csv")
    df_rel = df_rel[df_rel["source_id"].isin(COURSES)]
    for _, r in df_rel.iterrows():
        label = esco_dict.get(r["target_id"], r["target_id"])
        pred_full.add((r["source_id"], rel, label))

# 4. No-Judge = Full + phuc hoi REJECTED edges tu summary.json
pred_no_judge = set(pred_full)
reject_detail = {}

for course, path in SUMMARY_DIRS.items():
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    items = data.get("skills", []) + data.get("knowledges", [])
    reject_detail[course] = {"accept": 0, "reject": 0, "total": len(items), "rejected_labels": []}
    
    for item in items:
        status = item.get("decision_status", "")
        label  = item.get("preferred_label", "")
        skill_type = str(item.get("skill_type", "")).lower()
        
        if status == "ACCEPT":
            reject_detail[course]["accept"] += 1
        elif status == "REJECT":
            reject_detail[course]["reject"] += 1
            reject_detail[course]["rejected_labels"].append(label)
            # Them lai vao No-Judge predicted set
            # Xac dinh relation type tu tier + skill_type
            tier = item.get("tier", "PRIMARY")
            if "knowledge" in skill_type:
                rel = "TEACHES_KNOWLEDGE" if tier == "PRIMARY" else "SUPPORTS_KNOWLEDGE"
            else:
                rel = "TEACHES_SKILL" if tier == "PRIMARY" else "SUPPORTS_SKILL"
            pred_no_judge.add((course, rel, label))

# 5. Metrics
def metrics(pred, gold):
    tp = len(pred & gold)
    fp = len(pred - gold)
    fn = len(gold - pred)
    p  = tp/(tp+fp) if (tp+fp)>0 else 0.0
    r  = tp/(tp+fn) if (tp+fn)>0 else 0.0
    f1 = 2*p*r/(p+r) if (p+r)>0 else 0.0
    ps = {(c,s) for (c,rel,s) in pred}
    gs = {(c,s) for (c,rel,s) in gold}
    tp_s=len(ps&gs); fp_s=len(ps-gs); fn_s=len(gs-ps)
    p_s=tp_s/(tp_s+fp_s) if (tp_s+fp_s)>0 else 0.0
    r_s=tp_s/(tp_s+fn_s) if (tp_s+fn_s)>0 else 0.0
    f1_s=2*p_s*r_s/(p_s+r_s) if (p_s+r_s)>0 else 0.0
    return dict(pred=len(pred),tp=tp,fp=fp,fn=fn,p=p,r=r,f1=f1,p_s=p_s,r_s=r_s,f1_s=f1_s)

m_full  = metrics(pred_full, gold_edges)
m_no_j  = metrics(pred_no_judge, gold_edges)

SEP = "=" * 64
print(f"\n{'PER-COURSE DECISION SUMMARY (LLM Judge)':^64}")
print(SEP)
print(f"{'Course':<10} {'Total':>7} {'ACCEPT':>8} {'REJECT':>8} {'Reject%':>9}")
print("-" * 64)
total_c, total_a, total_r = 0, 0, 0
for c in COURSES:
    d = reject_detail[c]
    pct = d["reject"]/d["total"]*100 if d["total"] else 0
    print(f"{c:<10} {d['total']:>7} {d['accept']:>8} {d['reject']:>8} {pct:>8.1f}%")
    total_c += d["total"]; total_a += d["accept"]; total_r += d["reject"]
print("-" * 64)
pct_t = total_r/total_c*100 if total_c else 0
print(f"{'TOTAL':<10} {total_c:>7} {total_a:>8} {total_r:>8} {pct_t:>8.1f}%")

print(f"\n{'ABLATION RESULTS':^64}")
print(SEP)
print(f"{'Metric':<28} {'Full Pipeline':>16} {'No LLM Judge':>16}")
print("-" * 64)
print(f"{'Predicted Edges':<28} {m_full['pred']:>16} {m_no_j['pred']:>16}")
print(f"{'True Positives':<28} {m_full['tp']:>16} {m_no_j['tp']:>16}")
print(f"{'False Positives':<28} {m_full['fp']:>16} {m_no_j['fp']:>16}")
print(f"{'False Negatives':<28} {m_full['fn']:>16} {m_no_j['fn']:>16}")
print("-" * 64)
print(f"{'Precision [Strict Edge]':<28} {m_full['p']:>15.2%} {m_no_j['p']:>15.2%}")
print(f"{'Recall    [Strict Edge]':<28} {m_full['r']:>15.2%} {m_no_j['r']:>15.2%}")
print(f"{'F1-Score  [Strict Edge]':<28} {m_full['f1']:>15.2%} {m_no_j['f1']:>15.2%}")
print("-" * 64)
print(f"{'Precision [Relaxed Skill]':<28} {m_full['p_s']:>15.2%} {m_no_j['p_s']:>15.2%}")
print(f"{'Recall    [Relaxed Skill]':<28} {m_full['r_s']:>15.2%} {m_no_j['r_s']:>15.2%}")
print(f"{'F1-Score  [Relaxed Skill]':<28} {m_full['f1_s']:>15.2%} {m_no_j['f1_s']:>15.2%}")
print(SEP)

delta_p  = (m_full['p']   - m_no_j['p'])   * 100
delta_r  = (m_full['r']   - m_no_j['r'])   * 100
delta_f1 = (m_full['f1']  - m_no_j['f1'])  * 100
delta_f1s= (m_full['f1_s']- m_no_j['f1_s'])* 100
print(f"\nDELTA (Full - No-Judge):")
print(f"  DeltaPrecision  [Strict] : {delta_p:+.2f}%")
print(f"  DeltaRecall     [Strict] : {delta_r:+.2f}%")
print(f"  DeltaF1         [Strict] : {delta_f1:+.2f}%")
print(f"  DeltaF1         [Relaxed]: {delta_f1s:+.2f}%")
gain = "CAI THIEN" if delta_f1 > 0 else "KHONG CAI THIEN"
print(f"\n  => LLM Judge {gain} Precision: {delta_p:+.2f}% | F1: {delta_f1:+.2f}%")
