import sys
sys.stdout.reconfigure(encoding="utf-8")
import os
import ast
import json
import numpy as np
import pandas as pd
from collections import defaultdict
from rank_bm25 import BM25Okapi

from pathlib import Path
BASE_DIR = str(Path(__file__).resolve().parents[1])
BENCH_DIR = os.path.join(BASE_DIR, "data", "benchmark")
FINAL_KG_DIR = os.path.join(BASE_DIR, "data", "export", "final_kg_export_legacy_httt")
EMB_DIR = os.path.join(BASE_DIR, "data", "02_intermediate", "embeddings")
GOLD_FILE = os.path.join(BENCH_DIR, "gold_data_updated.csv")
BLIND_FILE = os.path.join(BENCH_DIR, "blind_review_candidates.csv")
SYS_FILE = os.path.join(BASE_DIR, "v2_upgrades", "pooled_internal_with_systems.csv")

COURSES = ["SC6014", "IT6204", "SC6206", "SC6268", "SC6236"]
COURSE_NAMES = {
    "SC6014": "Cơ sở dữ liệu",
    "IT6204": "Công nghệ phần mềm",
    "SC6206": "Hệ quản trị CSDL",
    "SC6268": "Phát triển ứng dụng Web",
    "SC6236": "Kiến trúc doanh nghiệp & HTTT"
}
RELS = ["TEACHES_SKILL", "TEACHES_KNOWLEDGE", "SUPPORTS_SKILL", "SUPPORTS_KNOWLEDGE"]

# 1. Load ESCO Metadata
df_esco = pd.read_csv(os.path.join(FINAL_KG_DIR, "KyNangESCO.csv"))
uri_to_lbl = dict(zip(df_esco["skill_uri"], df_esco["preferred_label"]))
lbl_to_uri = dict(zip(df_esco["preferred_label"], df_esco["skill_uri"]))
lbl_to_type = dict(zip(df_esco["preferred_label"], df_esco["skill_type"].fillna("skill")))
uri_to_type = dict(zip(df_esco["skill_uri"], df_esco["skill_type"].fillna("skill")))

# 2. Canonicalize Existing Gold (106 items)
df_gold = pd.read_csv(GOLD_FILE)
gold_pairs_raw = defaultdict(set)
for _, r in df_gold.iterrows():
    c = str(r["course_code"]).strip()
    lbl = str(r["esco_label"]).strip()
    rel = str(r["relation"]).strip()
    gold_pairs_raw[(c, lbl)].add(rel)

gold_init_canonical = set()
for (c, lbl), rel_set in gold_pairs_raw.items():
    stype = str(lbl_to_type.get(lbl, "skill")).lower()
    has_teaches = any("TEACHES" in r for r in rel_set)
    if has_teaches:
        chosen_rel = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
    else:
        chosen_rel = "SUPPORTS_SKILL" if "skill" in stype else "SUPPORTS_KNOWLEDGE"
    gold_init_canonical.add((c, chosen_rel, lbl))

print(f"[*] Initial Gold Canonical Edges: {len(gold_init_canonical)}")
gold_init_skills = set((c, s) for (c, r, s) in gold_init_canonical)
print(f"[*] Initial Gold Unique Skills:  {len(gold_init_skills)}")

# 3. Ingest User Blind Review Verdicts (19 accepted out of 72)
df_blind = pd.read_csv(BLIND_FILE)
df_sys = pd.read_csv(SYS_FILE)
merged_blind = pd.merge(df_blind, df_sys[["candidate_id", "_internal_systems"]], on="candidate_id")

accepted = merged_blind[merged_blind["user_verdict"] == 1]
rejected = merged_blind[merged_blind["user_verdict"] == 0]
print(f"[*] Blind Review: Total {len(df_blind)} | Accepted {len(accepted)} | Rejected {len(rejected)}")

# 4. Canonicalize Proposed Pipeline v2 Edges (124 items)
pipe_pair_rels = defaultdict(set)
for rel in RELS:
    df_r = pd.read_csv(os.path.join(FINAL_KG_DIR, f"rel_{rel}.csv"))
    df_r = df_r[df_r["source_id"].isin(COURSES)]
    for _, r in df_r.iterrows():
        pipe_pair_rels[(r["source_id"], r["target_id"])].add(rel)

pipe_canonical = set()
for (c, u), rel_set in pipe_pair_rels.items():
    lbl = uri_to_lbl.get(u, "")
    stype = str(uri_to_type.get(u, "skill")).lower()
    has_teaches = any("TEACHES" in r for r in rel_set)
    if has_teaches:
        chosen_rel = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
    else:
        chosen_rel = "SUPPORTS_SKILL" if "skill" in stype else "SUPPORTS_KNOWLEDGE"
    pipe_canonical.add((c, chosen_rel, lbl))

pipe_skills = set((c, s) for (c, r, s) in pipe_canonical)
pipe_rel_lookup = {(c, s): r for (c, r, s) in pipe_canonical}

# 5. Build Unified Pooled Gold
gold_pooled_canonical = set(gold_init_canonical)
new_accepted_canonical = set()

for _, r in accepted.iterrows():
    c = str(r["course_code"]).strip()
    lbl = str(r["esco_label"]).strip()
    stype = str(lbl_to_type.get(lbl, r.get("esco_type", "skill"))).lower()
    
    # If predicted by pipeline, adopt its canonical relation; otherwise assign based on skill_type
    if (c, lbl) in pipe_rel_lookup:
        chosen_rel = pipe_rel_lookup[(c, lbl)]
    else:
        chosen_rel = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
        
    edge = (c, chosen_rel, lbl)
    new_accepted_canonical.add(edge)
    gold_pooled_canonical.add(edge)

gold_pooled_skills = set((c, s) for (c, r, s) in gold_pooled_canonical)
print(f"[*] New Accepted Added:          {len(new_accepted_canonical)}")
print(f"[*] Unified Pooled Gold Edges:   {len(gold_pooled_canonical)}")
print(f"[*] Unified Pooled Gold Skills:  {len(gold_pooled_skills)}")

# 6. Retrieve Predictions for All Baselines
# A. Base Pipeline (No LLM Judge / Cross-Encoder only)
# Derived from the 190 raw pairs that Cross-Encoder scored before Judge rejection
SUMMARY_DIRS = {
    "SC6014": os.path.join(BASE_DIR, r"data/03_processed/data_teaches_B/SC6014/_summary.json"),
    "IT6204": os.path.join(BASE_DIR, r"data/03_processed/data_teaches_B/IT6204/_summary.json"),
    "SC6206": os.path.join(BASE_DIR, r"data/03_processed/data_teaches_B/SC6206/_summary.json"),
    "SC6268": os.path.join(BASE_DIR, r"data/03_processed/data_teaches_B/SC6268/_summary.json"),
    "SC6236": os.path.join(BASE_DIR, r"data/03_processed/data_teaches_B/SC6236/_summary.json"),
}

base_pairs = defaultdict(set)
for (c, u), rel_set in pipe_pair_rels.items():
    lbl = uri_to_lbl.get(u, "")
    base_pairs[(c, lbl)].update(rel_set)

for c, path in SUMMARY_DIRS.items():
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for it in data.get("skills", []) + data.get("knowledges", []):
            if it.get("decision_status") == "REJECT":
                lbl = it.get("preferred_label")
                tier = it.get("tier", "PRIMARY")
                stype = str(it.get("skill_type", "")).lower()
                rel = ("TEACHES_KNOWLEDGE" if tier == "PRIMARY" else "SUPPORTS_KNOWLEDGE") if "knowledge" in stype else ("TEACHES_SKILL" if tier == "PRIMARY" else "SUPPORTS_SKILL")
                base_pairs[(c, lbl)].add(rel)

base_canonical = set()
for (c, lbl), rel_set in base_pairs.items():
    stype = str(lbl_to_type.get(lbl, "skill")).lower()
    has_teaches = any("TEACHES" in r for r in rel_set)
    if has_teaches:
        chosen_rel = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
    else:
        chosen_rel = "SUPPORTS_SKILL" if "skill" in stype else "SUPPORTS_KNOWLEDGE"
    base_canonical.add((c, chosen_rel, lbl))

# B. Dense-only (Top 10 per course)
df_esco_emb = pd.read_csv(os.path.join(EMB_DIR, "KyNangESCO.csv"))
df_hp_emb = pd.read_csv(os.path.join(EMB_DIR, "HocPhan.csv"))
esco_embs = np.array([ast.literal_eval(e) for e in df_esco_emb["embedding"]])
esco_embs_norm = esco_embs / (np.linalg.norm(esco_embs, axis=1, keepdims=True) + 1e-8)
hp_embs = {}
for _, r in df_hp_emb.iterrows():
    if pd.notna(r.get("embedding")):
        h = np.array(ast.literal_eval(r["embedding"]))
        hp_embs[r["ma_hoc_phan"]] = h / (np.linalg.norm(h) + 1e-8)

dense_canonical = set()
for c in COURSES:
    if c in hp_embs:
        sims = esco_embs_norm @ hp_embs[c]
        top_idx = np.argsort(sims)[::-1][:10]
        for idx in top_idx:
            lbl = df_esco.iloc[idx]["preferred_label"]
            stype = str(lbl_to_type.get(lbl, "skill")).lower()
            rel = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
            dense_canonical.add((c, rel, lbl))

# C. BM25-only (Top 10 per course)
bm25_corpus = []
for _, row in df_esco.iterrows():
    text = f"{row['preferred_label']} {row.get('alternative_labels', '')} {row.get('description', '')}"
    bm25_corpus.append(text.lower().split())
bm25 = BM25Okapi(bm25_corpus)

bm25_canonical = set()
for c in COURSES:
    c_dir = os.path.join(BASE_DIR, f"src/contract/hoc_phan/{c}")
    tokens = []
    for f_name, k_txt in [(f"{c}__clo.json", ["noi_dung_en", "noi_dung"]),
                          (f"{c}__bai_hoc.json", ["ten_bai_en", "ten_bai"]),
                          (f"{c}__muc_tieu.json", ["noi_dung"])]:
        f_path = os.path.join(c_dir, f_name)
        if os.path.exists(f_path):
            with open(f_path, encoding="utf-8") as f:
                for rec in json.load(f).get("records", []):
                    for k in k_txt:
                        if rec.get(k):
                            tokens.extend(rec[k].lower().split())
    scores = bm25.get_scores(tokens)
    top_idx = np.argsort(scores)[::-1][:10]
    for idx in top_idx:
        lbl = df_esco.iloc[idx]["preferred_label"]
        stype = str(lbl_to_type.get(lbl, "skill")).lower()
        rel = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
        bm25_canonical.add((c, rel, lbl))

# D. LLM-only (Direct Mention Frequency Top 10 per course)
df_has_c = pd.read_csv(os.path.join(FINAL_KG_DIR, "rel_HAS_CONCEPT.csv"))
df_ev = pd.read_csv(os.path.join(FINAL_KG_DIR, "rel_EVIDENCE_FOR.csv"))

llm_canonical = set()
for c in COURSES:
    c_concepts = df_has_c[df_has_c["source_id"] == c]["target_id"].unique()
    ev_matches = df_ev[df_ev["source_id"].isin(c_concepts)]
    if len(ev_matches) > 0:
        top_uris = ev_matches["target_id"].value_counts().head(10).index.tolist()
        for u in top_uris:
            lbl = uri_to_lbl.get(u, "")
            if lbl:
                stype = str(lbl_to_type.get(lbl, "skill")).lower()
                rel = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
                llm_canonical.add((c, rel, lbl))

systems = {
    "BM25-only (Top 10)": bm25_canonical,
    "Dense-only (MPNet Top 10)": dense_canonical,
    "LLM-only (Direct Mention Top 10)": llm_canonical,
    "Base Pipeline (Cross-Encoder only)": base_canonical,
    "Hệ thống Đề xuất (Pipeline v2)": pipe_canonical
}

# 7. Evaluation & Bootstrap Function
def evaluate_metrics(pred_set, gold_set):
    # Strict Edge
    tp = len(pred_set & gold_set)
    fp = len(pred_set - gold_set)
    fn = len(gold_set - pred_set)
    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    
    # Relaxed Skill
    pred_s = set((c, s) for (c, r, s) in pred_set)
    gold_s = set((c, s) for (c, r, s) in gold_set)
    tp_s = len(pred_s & gold_s)
    fp_s = len(pred_s - gold_s)
    fn_s = len(gold_s - pred_s)
    p_s = tp_s / (tp_s + fp_s) if (tp_s + fp_s) > 0 else 0.0
    r_s = tp_s / (tp_s + fn_s) if (tp_s + fn_s) > 0 else 0.0
    f1_s = 2 * p_s * r_s / (p_s + r_s) if (p_s + r_s) > 0 else 0.0
    
    return {
        "pred": len(pred_set), "gold": len(gold_set),
        "tp": tp, "fp": fp, "fn": fn, "p": p, "r": r, "f1": f1,
        "tp_s": tp_s, "fp_s": fp_s, "fn_s": fn_s, "p_s": p_s, "r_s": r_s, "f1_s": f1_s
    }

def bootstrap_ci(pred_set, gold_set, n_boot=2000, seed=42):
    np.random.seed(seed)
    gold_list = list(gold_set)
    pred_list = list(pred_set)
    n_gold = len(gold_list)
    n_pred = len(pred_list)
    
    # We sample instances from the union to compute empirical bootstrap CI
    union_items = list(gold_set | pred_set)
    n_total = len(union_items)
    
    boot_p, boot_r, boot_f1 = [], [], []
    boot_ps, boot_rs, boot_f1s = [], [], []
    
    for _ in range(n_boot):
        sample_idx = np.random.choice(n_total, size=n_total, replace=True)
        sample_universe = set(union_items[i] for i in sample_idx)
        
        # In bootstrap sample:
        sub_gold = gold_set & sample_universe
        sub_pred = pred_set & sample_universe
        
        # Strict
        tp = len(sub_pred & sub_gold)
        p = tp / len(sub_pred) if len(sub_pred) > 0 else 0.0
        r = tp / len(sub_gold) if len(sub_gold) > 0 else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
        boot_p.append(p)
        boot_r.append(r)
        boot_f1.append(f1)
        
        # Relaxed
        sub_gold_s = set((c, s) for (c, r, s) in sub_gold)
        sub_pred_s = set((c, s) for (c, r, s) in sub_pred)
        tp_s = len(sub_pred_s & sub_gold_s)
        ps = tp_s / len(sub_pred_s) if len(sub_pred_s) > 0 else 0.0
        rs = tp_s / len(sub_gold_s) if len(sub_gold_s) > 0 else 0.0
        f1s = 2 * ps * rs / (ps + rs) if (ps + rs) > 0 else 0.0
        boot_ps.append(ps)
        boot_rs.append(rs)
        boot_f1s.append(f1s)
        
    return {
        "p_ci": (np.percentile(boot_p, 2.5), np.percentile(boot_p, 97.5)),
        "r_ci": (np.percentile(boot_r, 2.5), np.percentile(boot_r, 97.5)),
        "f1_ci": (np.percentile(boot_f1, 2.5), np.percentile(boot_f1, 97.5)),
        "ps_ci": (np.percentile(boot_ps, 2.5), np.percentile(boot_ps, 97.5)),
        "rs_ci": (np.percentile(boot_rs, 2.5), np.percentile(boot_rs, 97.5)),
        "f1s_ci": (np.percentile(boot_f1s, 2.5), np.percentile(boot_f1s, 97.5)),
    }

print("\n" + "=" * 90)
print("     ĐÁNH GIÁ TRÊN BỘ NHÃN VÀNG GỘP ĐA HỆ THỐNG (UNIFIED MULTI-SYSTEM POOLED GOLD - 125 ITEMS)")
print("=" * 90)

table_rows = []
for name, p_set in systems.items():
    m = evaluate_metrics(p_set, gold_pooled_canonical)
    ci = bootstrap_ci(p_set, gold_pooled_canonical, n_boot=2000)
    table_rows.append({
        "System": name,
        "Pred": m["pred"],
        "TP_strict": m["tp"],
        "FP_strict": m["fp"],
        "FN_strict": m["fn"],
        "P_strict": m["p"],
        "R_strict": m["r"],
        "F1_strict": m["f1"],
        "F1_CI": ci["f1_ci"],
        "TP_relax": m["tp_s"],
        "P_relax": m["p_s"],
        "R_relax": m["r_s"],
        "F1_relax": m["f1_s"],
        "F1s_CI": ci["f1s_ci"]
    })

df_res = pd.DataFrame(table_rows)
print(f"{'Hệ thống':<35} | {'Dự đoán':>7} | {'TP':>4} | {'P [Strict]':>10} | {'R [Strict]':>10} | {'F1 [Strict]':>11} | {'F1 [Relaxed]':>12}")
print("-" * 105)
for _, r in df_res.iterrows():
    print(f"{r['System']:<35} | {r['Pred']:>7} | {r['TP_strict']:>4} | {r['P_strict']:>9.2%} | {r['R_strict']:>9.2%} | {r['F1_strict']:>10.2%} | {r['F1_relax']:>11.2%}")

print("\n" + "=" * 90)
print("     KHOẢNG TIN CẬY 95% BOOTSTRAP (N = 2,000) TRÊN POOLED GOLD")
print("=" * 90)
for _, r in df_res.iterrows():
    f1_l, f1_u = r["F1_CI"]
    f1s_l, f1s_u = r["F1s_CI"]
    print(f"{r['System']:<35} | F1 Strict: {r['F1_strict']:.2%} [{f1_l:.2%}, {f1_u:.2%}] | F1 Relaxed: {r['F1_relax']:.2%} [{f1s_l:.2%}, {f1s_u:.2%}]")

# Save detailed results to CSV for record
df_res.to_csv(os.path.join(BASE_DIR, "v2_upgrades", "pooled_benchmark_evaluation_results.csv"), index=False, encoding="utf-8-sig")
print(f"\n[OK] Đã lưu bảng kết quả hoàn chỉnh vào: v2_upgrades/pooled_benchmark_evaluation_results.csv")
