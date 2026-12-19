"""
EXPORT FULL METRICS - NCKH 2026
================================================================================
Xuat toan bo so lieu thuc tu du lieu CSV (mirror Neo4j):
  [A] Pheu du lieu (Data Funnel) - tu 117 mon -> canh chuan tac
  [B] R2/R3 Occupational Coverage & Skill Gap - 30 nghe day du
  [C] TP/FP/FN tat ca cau hinh - Strict Edge & Relaxed Skill + Bootstrap CI
================================================================================
"""
import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd
from collections import defaultdict
from pathlib import Path

BASE   = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill")
KG     = Path(r"d:\NCKH_2026\src\final_kg_export_data")
BENCH  = BASE / "data" / "benchmark"
EMB    = Path(r"d:\NCKH_2026\src\Recommendation_Modules\embedding_module\data\raw")
REPORT = BASE / "docs" / "reports"
REPORT.mkdir(parents=True, exist_ok=True)

COURSES = ["SC6014", "IT6204", "SC6206", "SC6268", "SC6236"]
COURSE_NAMES = {
    "SC6014": "Co so du lieu",
    "IT6204": "Cong nghe phan mem",
    "SC6206": "He quan tri CSDL",
    "SC6268": "Phat trien ung dung Web",
    "SC6236": "Kien truc doanh nghiep HTTT",
}
RELS = ["TEACHES_SKILL", "TEACHES_KNOWLEDGE", "SUPPORTS_SKILL", "SUPPORTS_KNOWLEDGE"]
SEP1 = "=" * 100
SEP2 = "-" * 100

t0 = time.time()
lines = []

def p(*args):
    msg = " ".join(str(a) for a in args)
    print(msg)
    lines.append(msg)

# ==============================================================================
# 0. LOAD CORE DATA
# ==============================================================================
p(SEP1)
p("  EXPORT FULL METRICS - CTDT HE THONG THONG TIN (7480104) - NCKH 2026")
p(SEP1)

df_esco    = pd.read_csv(KG / "KyNangESCO.csv")
uri2lbl    = dict(zip(df_esco["skill_uri"].astype(str), df_esco["preferred_label"].astype(str)))
uri2type   = dict(zip(df_esco["skill_uri"].astype(str), df_esco["skill_type"].fillna("skill/competence").astype(str)))
lbl2type   = dict(zip(df_esco["preferred_label"].astype(str), df_esco["skill_type"].fillna("skill/competence").astype(str)))

df_occ     = pd.read_csv(KG / "NgheNghiepESCO.csv")
if (KG / "rel_REQUIRES_ESSENTIAL.csv").exists() and (KG / "rel_REQUIRES_OPTIONAL.csv").exists():
    df_req_ess = pd.read_csv(KG / "rel_REQUIRES_ESSENTIAL.csv")
    df_req_opt = pd.read_csv(KG / "rel_REQUIRES_OPTIONAL.csv")
else:
    _df_req_all = pd.read_csv(KG / "rel_REQUIRES_SKILL.csv")
    df_req_ess = _df_req_all[_df_req_all["relationType"].astype(str) == "essential"].copy()
    df_req_opt = _df_req_all[_df_req_all["relationType"].astype(str) == "optional"].copy()
df_req     = pd.concat([df_req_ess, df_req_opt], ignore_index=True)  # combined for total count
df_hc      = pd.read_csv(KG / "rel_HAS_COURSE.csv")
df_nhom    = pd.read_csv(KG / "NhomHocPhan.csv")
df_hl      = pd.read_csv(KG / "rel_HAS_LESSON.csv")
df_bai     = pd.read_csv(KG / "Bai.csv")
df_hclo    = pd.read_csv(KG / "rel_HAS_CLO.csv")
df_clo     = pd.read_csv(KG / "CLO.csv")
df_ho      = pd.read_csv(KG / "rel_HAS_OBJECTIVE.csv")
df_obj     = pd.read_csv(KG / "MucTieuHocPhan.csv")
df_hcon    = pd.read_csv(KG / "rel_HAS_CONCEPT.csv")
df_concept = pd.read_csv(KG / "ConceptTag.csv")
df_ev      = pd.read_csv(KG / "rel_EVIDENCE_FOR.csv")
df_bt      = pd.read_csv(KG / "rel_BELONGS_TO.csv")
df_tq      = pd.read_csv(KG / "rel_TIEN_QUYET.csv")
df_ht      = pd.read_csv(KG / "rel_HOC_TRUOC.csv")

httt_hc = df_hc[df_hc["source_id"].astype(str) == "7480104"]
httt_courses = sorted(set(httt_hc["target_id"].astype(str)))
httt_nhom = df_nhom[df_nhom["ma_ctdt"].astype(str) == "7480104"]
courses_with_syllabus = set(df_hl[df_hl["source_id"].astype(str).isin(httt_courses)]["source_id"].astype(str))
httt_in_pipeline = sorted(set(df_hcon[df_hcon["source_id"].astype(str).isin(httt_courses)]["source_id"].astype(str)))
excluded_by_gate = sorted(courses_with_syllabus - set(httt_in_pipeline))

raw_edges = []
for rel in RELS:
    df_r = pd.read_csv(KG / f"rel_{rel}.csv")
    df_r = df_r[df_r["source_id"].astype(str).isin(httt_courses)]
    for _, row in df_r.iterrows():
        raw_edges.append({
            "source_id": str(row["source_id"]).strip(),
            "target_id": str(row["target_id"]).strip(),
            "is_teaches": "TEACHES" in rel,
            "raw_rel": rel,
        })

grouped = defaultdict(list)
for e in raw_edges:
    grouped[(e["source_id"], e["target_id"])].append(e)

canonical_edges = []
mapped_skills = set()
edge_type_dist = defaultdict(int)

for (src, tgt), elist in grouped.items():
    has_t = any(x["is_teaches"] for x in elist)
    tier = "TEACHES" if has_t else "SUPPORTS"
    stype = str(uri2type.get(tgt, "skill/competence")).lower()
    rel_type = f"{tier}_KNOWLEDGE" if "knowledge" in stype else f"{tier}_SKILL"
    canonical_edges.append({
        "source_id": src, "target_id": tgt,
        "relation": rel_type,
        "tier": "PRIMARY" if has_t else "SECONDARY",
        "label": uri2lbl.get(tgt, tgt),
    })
    mapped_skills.add(tgt)
    edge_type_dist[rel_type] += 1

primary_edges   = [e for e in canonical_edges if e["tier"] == "PRIMARY"]
secondary_edges = [e for e in canonical_edges if e["tier"] == "SECONDARY"]
taught_set = set(e["target_id"] for e in canonical_edges if "TEACHES" in e["relation"])

# Sub-graph counts
httt_bai_ids = set(df_hl[df_hl["source_id"].astype(str).isin(httt_courses)]["target_id"].astype(str))
httt_bai     = df_bai[df_bai["lesson_id"].astype(str).isin(httt_bai_ids)]
httt_hclo_f  = df_hclo[df_hclo["source_id"].astype(str).isin(httt_courses)].drop_duplicates(["source_id", "target_id"])
httt_clo     = df_clo[df_clo["clo_id"].astype(str).isin(set(httt_hclo_f["target_id"].astype(str)))].drop_duplicates("clo_id")
httt_ho_f    = df_ho[df_ho["source_id"].astype(str).isin(httt_courses)]
httt_obj     = df_obj[df_obj["mucTieu_id"].astype(str).isin(set(httt_ho_f["target_id"].astype(str)))].drop_duplicates("mucTieu_id")
httt_hcon_f  = df_hcon[df_hcon["source_id"].astype(str).isin(httt_courses)]
httt_concepts = set(httt_hcon_f["target_id"].astype(str))
httt_cdf     = df_concept[df_concept["normalized"].astype(str).isin(httt_concepts)].drop_duplicates("normalized")
httt_ev_f    = df_ev[df_ev["source_id"].astype(str).isin(httt_concepts)]
httt_bt_f    = df_bt[df_bt["source_id"].astype(str).isin(httt_courses)]
httt_tq_f    = df_tq[df_tq["source_id"].astype(str).isin(httt_courses) & df_tq["target_id"].astype(str).isin(httt_courses)]
httt_ht_f    = df_ht[df_ht["source_id"].astype(str).isin(httt_courses) & df_ht["target_id"].astype(str).isin(httt_courses)]
httt_hl_f    = df_hl[df_hl["source_id"].astype(str).isin(httt_courses)]

gap_count    = len(df_esco) - len(mapped_skills)
active_nodes = 1 + len(httt_nhom) + len(httt_courses) + len(httt_bai) + len(httt_clo) + len(httt_obj) + len(httt_cdf) + len(df_occ) + len(mapped_skills)
full_nodes   = active_nodes + gap_count
total_rels   = (len(httt_hc) + len(httt_bt_f) + len(httt_hl_f) + len(httt_hclo_f) +
                len(httt_ho_f) + len(httt_tq_f) + len(httt_ht_f) + len(httt_hcon_f) +
                len(httt_ev_f) + len(df_req_ess) + len(df_req_opt) + len(canonical_edges))

# ==============================================================================
# [A] PHEU DU LIEU
# ==============================================================================
p(f"\n{'[A] PHEU DU LIEU (DATA FUNNEL) - CTDT HTTT 7480104':^100}")
p(SEP2)

funnel = [
    ("Khung CTDT: Tong hoc phan",          len(httt_courses),              "mon"),
    ("Khung CTDT: Nhom hoc phan",           len(httt_nhom),                 "nhom"),
    ("Co de cuong chi tiet",                len(courses_with_syllabus),     "mon (%.1f%%)" % (len(courses_with_syllabus)/len(httt_courses)*100)),
    ("Qua Cong loc Mien (tau=0.55)",         len(httt_in_pipeline),          "mon (%.1f%%)" % (len(httt_in_pipeline)/len(httt_courses)*100)),
    ("Bi Cong chan (ngoai nganh IT)",        len(excluded_by_gate),          "mon"),
    ("  -> Bai hoc (:Bai)",                 len(httt_bai),                  "nodes"),
    ("  -> Chuan dau ra (:CLO)",             len(httt_clo),                  "nodes"),
    ("  -> Muc tieu hoc phan",              len(httt_obj),                  "nodes"),
    ("  -> Khai niem ky thuat (:ConceptTag)",len(httt_cdf),                 "nodes"),
    ("  -> Canh EVIDENCE_FOR",              len(httt_ev_f),                 "triples"),
    ("Canh tho sinh ra (4 loai quan he)",   len(raw_edges),                 "canh"),
    ("Xung dot da quan he phat hien",       sum(1 for v in grouped.values() if len(v) > 1), "cap"),
    ("Canh du triet tieu (Pillar 1)",       len(raw_edges) - len(canonical_edges), "canh du"),
    ("Canh CHUAN TAC (canonical)",          len(canonical_edges),           "canh"),
    ("  -> PRIMARY (TEACHES_*)",            len(primary_edges),             "canh (%.1f%%)" % (len(primary_edges)/len(canonical_edges)*100)),
    ("  -> SECONDARY (SUPPORTS_*)",         len(secondary_edges),           "canh (%.1f%%)" % (len(secondary_edges)/len(canonical_edges)*100)),
    ("Ky nang ESCO duy nhat anh xa",        len(mapped_skills),             "ky nang"),
    ("  -> TEACHES_SKILL",                  edge_type_dist["TEACHES_SKILL"], "canh"),
    ("  -> TEACHES_KNOWLEDGE",              edge_type_dist["TEACHES_KNOWLEDGE"], "canh"),
    ("  -> SUPPORTS_SKILL",                 edge_type_dist["SUPPORTS_SKILL"], "canh"),
    ("  -> SUPPORTS_KNOWLEDGE",             edge_type_dist["SUPPORTS_KNOWLEDGE"], "canh"),
    ("Nghe nghiep ESCO muc tieu",           len(df_occ),                    "vi tri"),
    ("Quan he REQUIRES_ESSENTIAL",         len(df_req_ess),                "canh"),
    ("Quan he REQUIRES_OPTIONAL",          len(df_req_opt),                "canh"),
    ("Khoang trong ky nang (Gap)",          gap_count,                      "ky nang"),
    ("NEO4J: TONG NUT (Full Graph)",        full_nodes,                     "nodes"),
    ("NEO4J: Nut Noi dung hoat dong",       active_nodes,                   "nodes"),
    ("NEO4J: TONG QUAN HE (Relationships)", total_rels,                     "relationships"),
]

for label, val, unit in funnel:
    p("  %-46s %10s  %s" % (label, "{:,}".format(val), unit))

# ==============================================================================
# [B] R2/R3 - 30 NGHE DAY DU
# ==============================================================================
p("\n\n" + SEP1)
p("  [B] R2/R3 - DO PHU KY NANG & KHOANG TRONG - 30 NGHE NGHIEP ESCO")
p("  Nguong: essential skills (REQUIRES_ESSENTIAL) | Tap ky nang TEACHES: %d" % len(taught_set))
p(SEP2)
p("  %3s  %-50s %7s %7s %8s %7s %7s" % ("#", "Occupation (preferred_label)", "Ess.Req", "Covered", "R2 Cov%", "Gap R3", "Opt.Cov"))
p("  " + "-"*3 + "  " + "-"*50 + " " + "-"*7 + " " + "-"*7 + " " + "-"*8 + " " + "-"*7 + " " + "-"*7)

r2r3_rows = []
for i, (_, occ_row) in enumerate(df_occ.iterrows(), 1):
    occ_uri = str(occ_row["occupation_uri"])
    occ_lbl = str(occ_row["preferred_label"])
    ess = df_req_ess[df_req_ess["source_id"].astype(str) == occ_uri]["target_id"].astype(str).tolist()
    opt = df_req_opt[df_req_opt["source_id"].astype(str) == occ_uri]["target_id"].astype(str).tolist()
    cov_ess = [s for s in ess if s in taught_set]
    cov_opt = [s for s in opt if s in taught_set]
    gap_ess = [s for s in ess if s not in taught_set]
    cov_pct = len(cov_ess) / len(ess) * 100 if ess else 0.0

    r2r3_rows.append({
        "rank": i, "occupation_uri": occ_uri, "preferred_label": occ_lbl,
        "essential_required": len(ess), "essential_covered": len(cov_ess),
        "coverage_pct": cov_pct, "gap_essential": len(gap_ess),
        "optional_required": len(opt), "optional_covered": len(cov_opt),
    })
    p("  %3d  %-50s %7d %7d %7.1f%% %7d %7d" % (i, occ_lbl[:50], len(ess), len(cov_ess), cov_pct, len(gap_ess), len(cov_opt)))

df_r2r3 = pd.DataFrame(r2r3_rows)
avg_cov  = df_r2r3["coverage_pct"].mean()
avg_gap  = df_r2r3["gap_essential"].mean()
p(SEP2)
p("  TRUNG BINH: Ess.Req=%.1f | Covered=%.1f | R2_Coverage=%.1f%% | Gap=%.1f" % (
    df_r2r3["essential_required"].mean(), df_r2r3["essential_covered"].mean(), avg_cov, avg_gap))
p("  Nghe co do phu >= 70%%: %d/%d" % ((df_r2r3["coverage_pct"] >= 70).sum(), len(df_r2r3)))
p("  Nghe co do phu >= 50%%: %d/%d" % ((df_r2r3["coverage_pct"] >= 50).sum(), len(df_r2r3)))
p("  Nghe co do phu <  50%%: %d/%d" % ((df_r2r3["coverage_pct"] < 50).sum(), len(df_r2r3)))

p("\n  TOP 5 nghe duoc phu tot nhat:")
for _, row in df_r2r3.sort_values("coverage_pct", ascending=False).head(5).iterrows():
    p("    * %-50s R2=%.1f%% (%d/%d) Gap=%d" % (
        row["preferred_label"][:50], row["coverage_pct"], row["essential_covered"], row["essential_required"], row["gap_essential"]))

p("\n  BOTTOM 5 nghe con thieu hut nhieu nhat:")
for _, row in df_r2r3.sort_values("coverage_pct").head(5).iterrows():
    p("    x %-50s R2=%.1f%% (%d/%d) Gap=%d" % (
        row["preferred_label"][:50], row["coverage_pct"], row["essential_covered"], row["essential_required"], row["gap_essential"]))

# ==============================================================================
# [C] TP/FP/FN - TAT CA CAU HINH
# ==============================================================================
p("\n\n" + SEP1)
p("  [C] TP/FP/FN - DANH GIA TAT CA CAU HINH HE THONG")
p(SEP2)

# Load gold
df_gp = pd.read_csv(BENCH / "gold_data_pooled_125.csv")
gp_strict = set(zip(df_gp["course_code"].astype(str), df_gp["relation"].astype(str), df_gp["esco_label"].astype(str)))
gp_relax  = set((c, s) for (c, r, s) in gp_strict)

df_gu = pd.read_csv(BENCH / "gold_data_updated.csv", encoding="utf-8-sig")
gu_strict = set(zip(df_gu["course_code"].astype(str), df_gu["relation"].astype(str), df_gu["esco_label"].astype(str)))
gu_relax  = set((c, s) for (c, r, s) in gu_strict)

p("  Pooled Gold 125: %d strict edges | %d skill pairs" % (len(gp_strict), len(gp_relax)))
p("  Updated Gold 106: %d strict edges | %d skill pairs" % (len(gu_strict), len(gu_relax)))

# Pipeline v2
pipe_s = set(); pipe_r = set()
for e in canonical_edges:
    if e["source_id"] in COURSES:
        pipe_s.add((e["source_id"], e["relation"], e["label"]))
        pipe_r.add((e["source_id"], e["label"]))

# No LLM Judge
LOCAL_PROC = BASE / "data" / "03_processed" / "data_teaches_B_test"
PROC_ALT   = Path(r"D:\NCKH_2026\src\pipeline-data\data\03_processed\data_teaches_B")
SUM_DIRS   = {
    "SC6014": LOCAL_PROC / "SC6014" / "_summary.json",
    "IT6204": LOCAL_PROC / "IT6204" / "_summary.json",
    "SC6206": PROC_ALT   / "SC6206" / "_summary.json",
    "SC6268": PROC_ALT   / "SC6268" / "_summary.json",
    "SC6236": PROC_ALT   / "SC6236" / "_summary.json",
}
nj_s = set(pipe_s); nj_r = set(pipe_r)
judge_detail = {}

for c, spath in SUM_DIRS.items():
    judge_detail[c] = {"total": 0, "accept": 0, "reject": 0}
    if Path(spath).exists():
        with open(spath, encoding="utf-8") as f:
            data = json.load(f)
        items = data.get("skills", []) + data.get("knowledges", [])
        judge_detail[c]["total"] = len(items)
        for it in items:
            st    = it.get("decision_status", "")
            lbl   = it.get("preferred_label", "")
            stype = str(it.get("skill_type", "")).lower()
            tier  = it.get("tier", "PRIMARY")
            if st == "ACCEPT":
                judge_detail[c]["accept"] += 1
            elif st == "REJECT":
                judge_detail[c]["reject"] += 1
                if "knowledge" in stype:
                    rel = "TEACHES_KNOWLEDGE" if tier == "PRIMARY" else "SUPPORTS_KNOWLEDGE"
                else:
                    rel = "TEACHES_SKILL" if tier == "PRIMARY" else "SUPPORTS_SKILL"
                nj_s.add((c, rel, lbl))
                nj_r.add((c, lbl))

# LLM-only (Mention Top-10)
llm_s = set(); llm_r = set()
for c in COURSES:
    c_concepts = set(df_hcon[df_hcon["source_id"].astype(str) == c]["target_id"].astype(str))
    ev_m = df_ev[df_ev["source_id"].astype(str).isin(c_concepts)]
    if len(ev_m) > 0:
        for u in ev_m["target_id"].astype(str).value_counts().head(10).index:
            lbl = uri2lbl.get(u, "")
            if lbl:
                stype = str(lbl2type.get(lbl, "skill")).lower()
                rel   = "TEACHES_SKILL" if "skill" in stype else "TEACHES_KNOWLEDGE"
                llm_s.add((c, rel, lbl))
                llm_r.add((c, lbl))

# Metrics functions
def mets(ps, pr, gs, gr):
    tp  = len(ps & gs);  fp  = len(ps - gs);  fn  = len(gs - ps)
    P   = tp / (tp + fp) if tp + fp > 0 else 0.0
    R   = tp / (tp + fn) if tp + fn > 0 else 0.0
    F   = 2 * P * R / (P + R) if P + R > 0 else 0.0
    tp2 = len(pr & gr);  fp2 = len(pr - gr);  fn2 = len(gr - pr)
    P2  = tp2 / (tp2 + fp2) if tp2 + fp2 > 0 else 0.0
    R2  = tp2 / (tp2 + fn2) if tp2 + fn2 > 0 else 0.0
    F2  = 2 * P2 * R2 / (P2 + R2) if P2 + R2 > 0 else 0.0
    return dict(pred=len(ps), tp=tp, fp=fp, fn=fn, P=P, R=R, F=F,
                tp2=tp2, fp2=fp2, fn2=fn2, P2=P2, R2=R2, F2=F2)

def bsci(ps, gs, n=2000, seed=42):
    np.random.seed(seed)
    union = list(ps | gs)
    N = len(union)
    f1s = []
    for _ in range(n):
        samp = set(union[i] for i in np.random.choice(N, N, replace=True))
        tp   = len(ps & samp & gs)
        pp   = len(ps & samp)
        pg   = len(gs & samp)
        p_   = tp / pp if pp > 0 else 0.0
        r_   = tp / pg if pg > 0 else 0.0
        f1s.append(2 * p_ * r_ / (p_ + r_) if p_ + r_ > 0 else 0.0)
    return np.percentile(f1s, 2.5), np.percentile(f1s, 97.5)

systems_pred = [
    ("LLM-only (Mention Top-10)",    llm_s,  llm_r),
    ("No LLM Judge (CE only)",       nj_s,   nj_r),
    ("Pipeline v2 (Full)",           pipe_s, pipe_r),
]

for gname, (gs, gr) in [("Pooled Gold 125", (gp_strict, gp_relax)), ("Updated Gold 106", (gu_strict, gu_relax))]:
    p("\n  -- Danh gia tren %s (%d strict, %d skill pairs) --" % (gname, len(gs), len(gr)))
    p("  %-35s %5s %4s %4s %4s | %6s %6s %7s | %6s %6s %7s | %6s %6s" % (
        "System", "Pred", "TP", "FP", "FN", "P_str", "R_str", "F1_str", "P_rel", "R_rel", "F1_rel", "CI_lo", "CI_hi"))
    p("  " + "-" * 115)
    for name, ps, pr in systems_pred:
        m = mets(ps, pr, gs, gr)
        lo, hi = bsci(ps, gs)
        p("  %-35s %5d %4d %4d %4d | %5.1f%% %5.1f%% %6.1f%% | %5.1f%% %5.1f%% %6.1f%% | %5.1f%% %5.1f%%" % (
            name, m["pred"], m["tp"], m["fp"], m["fn"],
            m["P"]*100, m["R"]*100, m["F"]*100,
            m["P2"]*100, m["R2"]*100, m["F2"]*100,
            lo*100, hi*100))
    p("\n  Bootstrap 95%% CI (F1 Strict) on %s:" % gname)
    for name, ps, pr in systems_pred:
        m = mets(ps, pr, gs, gr)
        lo, hi = bsci(ps, gs)
        p("    %-35s  F1=%.2f%%  [%.2f%%, %.2f%%]" % (name, m["F"]*100, lo*100, hi*100))

# Per-course breakdown - Pipeline v2
p("\n\n  -- PER-COURSE BREAKDOWN (Pipeline v2 vs Pooled Gold 125) --")
p("  %-10s %5s %4s %4s %4s | %6s %6s %7s  Course Name" % ("Course", "Pred", "TP", "FP", "FN", "P_str", "R_str", "F1_str"))
p("  " + "-" * 80)
for c in COURSES:
    cp = set((cc, r, s) for (cc, r, s) in pipe_s if cc == c)
    cg = set((cc, r, s) for (cc, r, s) in gp_strict if cc == c)
    m  = mets(cp, set((cc, s) for (cc, r, s) in cp), cg, set((cc, s) for (cc, r, s) in cg))
    p("  %-10s %5d %4d %4d %4d | %5.1f%% %5.1f%% %6.1f%%  %s" % (
        c, m["pred"], m["tp"], m["fp"], m["fn"],
        m["P"]*100, m["R"]*100, m["F"]*100,
        COURSE_NAMES.get(c, "")))

# LLM Judge per-course
p("\n\n  -- LLM JUDGE DECISION PER COURSE --")
p("  %-10s %7s %8s %8s %9s" % ("Course", "Total", "ACCEPT", "REJECT", "Reject%"))
p("  " + "-" * 50)
tt = ta = tr = 0
for c in COURSES:
    d = judge_detail.get(c, {"total": 0, "accept": 0, "reject": 0})
    pct = d["reject"] / d["total"] * 100 if d["total"] > 0 else 0
    p("  %-10s %7d %8d %8d %8.1f%%" % (c, d["total"], d["accept"], d["reject"], pct))
    tt += d["total"]; ta += d["accept"]; tr += d["reject"]
pct_t = tr / tt * 100 if tt else 0
p("  %-10s %7d %8d %8d %8.1f%%" % ("TOTAL", tt, ta, tr, pct_t))

m_f  = mets(pipe_s, pipe_r, gp_strict, gp_relax)
m_nj = mets(nj_s,   nj_r,   gp_strict, gp_relax)
p("\n  Delta LLM Judge (Full Pipeline vs No-Judge) on Pooled Gold 125:")
p("    DeltaPrecision  [Strict]: %+.2f%%" % ((m_f["P"]  - m_nj["P"])  * 100))
p("    DeltaRecall     [Strict]: %+.2f%%" % ((m_f["R"]  - m_nj["R"])  * 100))
p("    DeltaF1         [Strict]: %+.2f%%" % ((m_f["F"]  - m_nj["F"])  * 100))
p("    DeltaF1         [Relaxed]: %+.2f%%" % ((m_f["F2"] - m_nj["F2"]) * 100))

# ==============================================================================
# SAVE FILES
# ==============================================================================
elapsed = time.time() - t0
p("\n" + SEP1)
p("  HOAN THANH TRONG %.2fs" % elapsed)
p(SEP1)

rpt = REPORT / "FULL_METRICS_REPORT.txt"
with open(rpt, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
p("  SAVED: %s" % rpt)

df_r2r3.to_csv(REPORT / "r2r3_coverage_30_occupations.csv", index=False, encoding="utf-8-sig")
p("  SAVED: %s" % (REPORT / "r2r3_coverage_30_occupations.csv"))

funnel_rows = [{"chi_so": l, "gia_tri": v, "don_vi": u} for l, v, u in funnel]
pd.DataFrame(funnel_rows).to_csv(REPORT / "data_funnel.csv", index=False, encoding="utf-8-sig")
p("  SAVED: %s" % (REPORT / "data_funnel.csv"))
