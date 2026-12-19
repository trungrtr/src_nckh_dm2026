import sys
sys.stdout.reconfigure(encoding="utf-8")
import os
import ast
import json
import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[1]
# 1. Load ESCO
ESCO_CSV = str(BASE_DIR / "data" / "02_intermediate" / "embeddings" / "KyNangESCO.csv")
HOCPHAN_CSV = str(BASE_DIR / "data" / "02_intermediate" / "embeddings" / "HocPhan.csv")

df_esco = pd.read_csv(ESCO_CSV)
print("Loaded ESCO skills:", len(df_esco))

# 2. Dense Cosine Sim
embs = np.array([ast.literal_eval(e) for e in df_esco["embedding"]])
embs_norm = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-8)

df_hp = pd.read_csv(HOCPHAN_CSV)
hp_embs = {}
for _, r in df_hp.iterrows():
    if pd.notna(r.get("embedding")):
        h = np.array(ast.literal_eval(r["embedding"]))
        hp_embs[r["ma_hoc_phan"]] = h / (np.linalg.norm(h) + 1e-8)

# 3. BM25 Corpus
corpus = []
for _, row in df_esco.iterrows():
    text = f"{row['preferred_label']} {row.get('alternative_labels', '')} {row.get('description', '')}"
    corpus.append(text.lower().split())
bm25 = BM25Okapi(corpus)

courses = ["SC6014", "IT6204", "SC6206", "SC6268", "SC6236"]
course_names = {
    "SC6014": "Cơ sở dữ liệu",
    "IT6204": "Công nghệ phần mềm",
    "SC6206": "Hệ quản trị CSDL",
    "SC6268": "Phát triển ứng dụng Web",
    "SC6236": "Kiến trúc doanh nghiệp & HTTT"
}

for c in courses:
    print("=" * 60)
    print(f"COURSE: {c} - {course_names[c]}")
    
    # Dense Top 5
    if c in hp_embs:
        sims = embs_norm @ hp_embs[c]
        top_dense = np.argsort(sims)[::-1][:5]
        print("--- Top 5 Dense ---")
        for idx in top_dense:
            print(f"  [{sims[idx]:.3f}] {df_esco.iloc[idx]['preferred_label']}")
            
    # Load course contract text for BM25 query
    contract_dir = f"src/contract/hoc_phan/{c}"
    query_tokens = []
    if os.path.exists(f"{contract_dir}/{c}__clo.json"):
        with open(f"{contract_dir}/{c}__clo.json", encoding="utf-8") as f:
            for rec in json.load(f).get("records", []):
                if rec.get("noi_dung_en"):
                    query_tokens.extend(rec["noi_dung_en"].lower().split())
    if os.path.exists(f"{contract_dir}/{c}__bai_hoc.json"):
        with open(f"{contract_dir}/{c}__bai_hoc.json", encoding="utf-8") as f:
            for rec in json.load(f).get("records", []):
                if rec.get("ten_bai_en"):
                    query_tokens.extend(rec["ten_bai_en"].lower().split())
                    
    scores = bm25.get_scores(query_tokens)
    top_bm25 = np.argsort(scores)[::-1][:5]
    print("--- Top 5 BM25 ---")
    for idx in top_bm25:
        print(f"  [{scores[idx]:.3f}] {df_esco.iloc[idx]['preferred_label']}")
