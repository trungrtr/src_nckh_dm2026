import sys
import pandas as pd
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[2]
# 1. Load Gold Edges
df_gold = pd.read_csv(BASE_DIR / 'data' / 'benchmark' / 'gold_data_local.csv')
gold_edges = set()

for idx, row in df_gold.iterrows():
    c_code = str(row['course_code']).strip()
    relation = str(row['relation']).strip()
    esco = str(row['esco_label']).strip()
    verdict = str(row['verdict']).strip().lower()
    suggestion = str(row['suggestion']).strip()
    
    if suggestion and suggestion != 'nan':
        esco = suggestion # Use suggestion if provided
        
    if verdict == 'keep':
        gold_edges.add((c_code, relation, esco))
    elif 'chuyển sang teaches_knowledge' in verdict:
        gold_edges.add((c_code, 'TEACHES_KNOWLEDGE', esco))
    elif 'chuyển sang supports_knowledge' in verdict or 'chuyển sang supports_*' in verdict:
        gold_edges.add((c_code, 'SUPPORTS_KNOWLEDGE', esco))
    elif 'chuyển sang supports_skill' in verdict:
        gold_edges.add((c_code, 'SUPPORTS_SKILL', esco))
    elif 'chuyển sang' in verdict and 'teaches_skill' in verdict:
        gold_edges.add((c_code, 'TEACHES_SKILL', esco))

# 2. Load Predicted Edges directly from the 4 final edge CSVs
base_dir = str(BASE_DIR / 'data' / 'export' / 'final_kg_export_legacy_httt')

pred_edges = set()
df_esco = pd.read_csv(f'{base_dir}\KyNangESCO.csv')
esco_dict = dict(zip(df_esco['skill_uri'], df_esco['preferred_label']))

courses = ['SC6014', 'IT6204', 'SC6206', 'SC6268', 'SC6236']

rels = ['TEACHES_SKILL', 'TEACHES_KNOWLEDGE', 'SUPPORTS_SKILL', 'SUPPORTS_KNOWLEDGE']
for rel in rels:
    df_rel = pd.read_csv(f'{base_dir}\\rel_{rel}.csv')
    df_rel = df_rel[df_rel['source_id'].isin(courses)]
    for idx, row in df_rel.iterrows():
        c_code = row['source_id']
        esco_uri = row['target_id']
        esco_label = esco_dict.get(esco_uri, esco_uri)
        pred_edges.add((c_code, rel, esco_label))

tp_set = pred_edges.intersection(gold_edges)
fp_set = pred_edges - gold_edges
fn_set = gold_edges - pred_edges

tp = len(tp_set)
fp = len(fp_set)
fn = len(fn_set)

precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

print("=== KẾT QUẢ ĐÁNH GIÁ ĐỘ LỚP CẠNH (EDGE-LEVEL) PIPELINE B6 ===")
print(f"Tổng số Gold Edges: {len(gold_edges)}")
print(f"Tổng số Predicted Edges: {len(pred_edges)}")
print(f"True Positives (Bắt đúng): {tp}")
print(f"False Positives (Bắt lố): {fp}")
print(f"False Negatives (Bỏ sót): {fn}")
print("-" * 40)
print(f"Precision: {precision:.2%}")
print(f"Recall: {recall:.2%}")
print(f"F1-Score: {f1:.2%}")
