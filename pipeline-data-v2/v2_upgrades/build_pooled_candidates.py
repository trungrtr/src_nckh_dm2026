import sys
sys.stdout.reconfigure(encoding="utf-8")
import os
import ast
import json
import random
import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi

print("=" * 80)
print("     TIẾN HÀNH MULTI-SYSTEM DEPTH-K POOLING (K = 10) TRÊN 5 HỌC PHẦN BENCHMARK")
print("=" * 80)

# Paths
from pathlib import Path
BASE_DIR = str(Path(__file__).resolve().parents[1])
BENCH_DIR = os.path.join(BASE_DIR, "data", "benchmark")
FINAL_KG_DIR = os.path.join(BASE_DIR, "data", "export", "final_kg_export_legacy_httt")
EMB_DIR = os.path.join(BASE_DIR, "data", "02_intermediate", "embeddings")
GOLD_FILE = os.path.join(BENCH_DIR, "gold_data_updated.csv")

COURSES = ["SC6014", "IT6204", "SC6206", "SC6268", "SC6236"]
COURSE_NAMES = {
    "SC6014": "Cơ sở dữ liệu",
    "IT6204": "Công nghệ phần mềm",
    "SC6206": "Hệ quản trị CSDL",
    "SC6268": "Phát triển ứng dụng Web",
    "SC6236": "Kiến trúc doanh nghiệp & HTTT"
}
TOP_K = 10

# 1. Load ESCO Skills & Embeddings
df_esco = pd.read_csv(os.path.join(FINAL_KG_DIR, "KyNangESCO.csv"))
df_esco_emb = pd.read_csv(os.path.join(EMB_DIR, "KyNangESCO.csv"))

uri_to_label = dict(zip(df_esco["skill_uri"], df_esco["preferred_label"]))
label_to_uri = dict(zip(df_esco["preferred_label"], df_esco["skill_uri"]))
uri_to_desc = dict(zip(df_esco["skill_uri"], df_esco["description"].fillna("")))
uri_to_type = dict(zip(df_esco["skill_uri"], df_esco["skill_type"]))

esco_embs = np.array([ast.literal_eval(e) for e in df_esco_emb["embedding"]])
esco_embs_norm = esco_embs / (np.linalg.norm(esco_embs, axis=1, keepdims=True) + 1e-8)

# 2. Build BM25 Index over 692 ESCO Skills
bm25_corpus = []
for _, row in df_esco.iterrows():
    text = f"{row['preferred_label']} {row.get('alternative_labels', '')} {row.get('description', '')}"
    bm25_corpus.append(text.lower().split())
bm25 = BM25Okapi(bm25_corpus)

# 3. Load Precomputed Course Embeddings
df_hp_emb = pd.read_csv(os.path.join(EMB_DIR, "HocPhan.csv"))
hp_embs = {}
for _, r in df_hp_emb.iterrows():
    if pd.notna(r.get("embedding")):
        h = np.array(ast.literal_eval(r["embedding"]))
        hp_embs[r["ma_hoc_phan"]] = h / (np.linalg.norm(h) + 1e-8)

# 4. Load Course Syllabi Text & Evidence Units
course_syllabi = {}
for c in COURSES:
    c_dir = os.path.join(BASE_DIR, f"src/contract/hoc_phan/{c}")
    evidence_snippets = []
    tokens = []
    
    # CLO
    clo_file = os.path.join(c_dir, f"{c}__clo.json")
    if os.path.exists(clo_file):
        with open(clo_file, encoding="utf-8") as f:
            for rec in json.load(f).get("records", []):
                txt_vi = rec.get("noi_dung", "")
                txt_en = rec.get("noi_dung_en", "")
                evidence_snippets.append(f"[CLO {rec.get('ma_cdr_goc', '')}] {txt_vi} (EN: {txt_en})")
                tokens.extend(txt_en.lower().split() + txt_vi.lower().split())
                
    # Lessons
    bai_file = os.path.join(c_dir, f"{c}__bai_hoc.json")
    if os.path.exists(bai_file):
        with open(bai_file, encoding="utf-8") as f:
            for rec in json.load(f).get("records", []):
                txt_vi = rec.get("ten_bai", "")
                txt_en = rec.get("ten_bai_en", "")
                evidence_snippets.append(f"[Bài học] {txt_vi} (EN: {txt_en})")
                tokens.extend(txt_en.lower().split() + txt_vi.lower().split())

    # Objectives
    mt_file = os.path.join(c_dir, f"{c}__muc_tieu.json")
    if os.path.exists(mt_file):
        with open(mt_file, encoding="utf-8") as f:
            for rec in json.load(f).get("records", []):
                txt_vi = rec.get("noi_dung", "")
                evidence_snippets.append(f"[Mục tiêu] {txt_vi}")
                tokens.extend(txt_vi.lower().split())

    course_syllabi[c] = {
        "snippets": evidence_snippets,
        "tokens": tokens
    }

# 5. Load LLM Evidence Connections (ConceptTag -> KyNangESCO)
df_has_c = pd.read_csv(os.path.join(FINAL_KG_DIR, "rel_HAS_CONCEPT.csv"))
df_ev = pd.read_csv(os.path.join(FINAL_KG_DIR, "rel_EVIDENCE_FOR.csv"))

# 6. Load Pipeline v2 Proposed Predictions (124 Canonical Edges)
rels = ["rel_TEACHES_SKILL.csv", "rel_TEACHES_KNOWLEDGE.csv", "rel_SUPPORTS_SKILL.csv", "rel_SUPPORTS_KNOWLEDGE.csv"]
pipe_edges = set()
for r in rels:
    df_r = pd.read_csv(os.path.join(FINAL_KG_DIR, r))
    df_rb = df_r[df_r["source_id"].isin(COURSES)]
    for _, row in df_rb.iterrows():
        lbl = uri_to_label.get(row["target_id"], "")
        if lbl:
            pipe_edges.add((row["source_id"], lbl))

# 7. Load Already Annotated Gold Data
df_gold = pd.read_csv(GOLD_FILE)
already_annotated = set((r["course_code"], r["esco_label"]) for _, r in df_gold.iterrows())
print(f"Số lượng cặp (môn, kỹ năng) đã có nhãn trong Gold hiện tại: {len(already_annotated)}")

# 8. Run 3 Variants & Collect Candidates
system_candidates = {
    "dense_only": set(),
    "bm25_only": set(),
    "llm_only": set(),
    "pipeline_v2": pipe_edges
}

pooled_dict = {} # (c, lbl) -> list of systems found

for c in COURSES:
    # A. Dense-only Top 10
    if c in hp_embs:
        sims = esco_embs_norm @ hp_embs[c]
        top_dense_idx = np.argsort(sims)[::-1][:TOP_K]
        for idx in top_dense_idx:
            lbl = df_esco.iloc[idx]["preferred_label"]
            pair = (c, lbl)
            system_candidates["dense_only"].add(pair)
            pooled_dict.setdefault(pair, []).append("dense_only")

    # B. BM25-only Top 10
    tokens = course_syllabi[c]["tokens"]
    scores = bm25.get_scores(tokens)
    top_bm25_idx = np.argsort(scores)[::-1][:TOP_K]
    for idx in top_bm25_idx:
        lbl = df_esco.iloc[idx]["preferred_label"]
        pair = (c, lbl)
        system_candidates["bm25_only"].add(pair)
        pooled_dict.setdefault(pair, []).append("bm25_only")

    # C. LLM-only (Direct concept evidence frequency) Top 10
    c_concepts = df_has_c[df_has_c["source_id"] == c]["target_id"].unique()
    ev_matches = df_ev[df_ev["source_id"].isin(c_concepts)]
    if len(ev_matches) > 0:
        top_llm_uris = ev_matches["target_id"].value_counts().head(TOP_K).index.tolist()
        for u in top_llm_uris:
            lbl = uri_to_label.get(u, "")
            if lbl:
                pair = (c, lbl)
                system_candidates["llm_only"].add(pair)
                pooled_dict.setdefault(pair, []).append("llm_only")

# D. Add pipeline_v2
for pair in pipe_edges:
    pooled_dict.setdefault(pair, []).append("pipeline_v2")

all_pooled_pairs = set(pooled_dict.keys())
new_pairs = all_pooled_pairs - already_annotated

print("\n--- THỐNG KÊ KẾT QUẢ MULTI-SYSTEM POOLING ---")
print(f"Top-k mỗi biến thể:                          k = {TOP_K}")
print(f"Tổng ứng viên từ Dense-only:                  {len(system_candidates['dense_only'])} cặp")
print(f"Tổng ứng viên từ BM25-only:                   {len(system_candidates['bm25_only'])} cặp")
print(f"Tổng ứng viên từ LLM-only:                    {len(system_candidates['llm_only'])} cặp")
print(f"Tổng ứng viên từ Pipeline v2:                 {len(system_candidates['pipeline_v2'])} cặp")
print(f"Tổng số ứng viên trong 'Bể gộp' duy nhất:     {len(all_pooled_pairs)} cặp")
print(f"Số ứng viên trùng với Gold đã duyệt:         {len(all_pooled_pairs & already_annotated)} cặp")
print(f"==> SỐ ỨNG VIÊN MỚI CẦN THẨM ĐỊNH MÙ:         {len(new_pairs)} CẶP")

# 9. Create Blind Review Dataset for the New Pairs
blind_rows = []
for c, lbl in new_pairs:
    u = label_to_uri.get(lbl, "")
    desc = uri_to_desc.get(u, "")
    stype = uri_to_type.get(u, "skill")
    
    # Find closest syllabus snippet
    snippets = course_syllabi[c]["snippets"]
    lbl_words = set(lbl.lower().split())
    best_snip = ""
    best_overlap = -1
    for snip in snippets:
        snip_words = set(snip.lower().split())
        overlap = len(lbl_words & snip_words)
        if overlap > best_overlap:
            best_overlap = overlap
            best_snip = snip
            
    if not best_snip and len(snippets) > 0:
        best_snip = snippets[0]
        
    blind_rows.append({
        "course_code": c,
        "course_name": COURSE_NAMES[c],
        "esco_label": lbl,
        "esco_type": stype,
        "esco_description": desc,
        "syllabus_evidence_snippet": best_snip,
        "user_verdict": "",  # To be filled: 1 (Accepted) or 0 (Rejected)
        "user_note": "",     # Optional comment
        "_internal_systems": ";".join(pooled_dict.get((c, lbl), [])) # Hidden
    })

# Shuffle to ensure blind evaluation
random.seed(42)
random.shuffle(blind_rows)

for i, r in enumerate(blind_rows, start=1):
    r["candidate_id"] = f"CAND_{i:03d}"

# Reorder columns
df_blind = pd.DataFrame(blind_rows)
cols = [
    "candidate_id",
    "course_code",
    "course_name",
    "esco_label",
    "esco_type",
    "esco_description",
    "syllabus_evidence_snippet",
    "user_verdict",
    "user_note"
]

out_csv = os.path.join(BASE_DIR, "blind_review_candidates.csv")
df_blind[cols].to_csv(out_csv, index=False, encoding="utf-8-sig")

# Also save full internal file with hidden systems
internal_csv = os.path.join(BASE_DIR, "v2_upgrades", "pooled_internal_with_systems.csv")
df_blind.to_csv(internal_csv, index=False, encoding="utf-8-sig")

print(f"\n[HOÀN TẤT] Đã tạo file đánh giá mù: {out_csv}")
print(f"Tổng cộng có {len(df_blind)} ứng viên cần người thẩm định tick (1 hoặc 0).")
print("=" * 80)
