import sys, os
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from collections import defaultdict
import v2_upgrades.evaluate_pooled_benchmark as epb

pipe_edges = epb.pipe_canonical
gold_edges = epb.gold_pooled_canonical

tp_set = pipe_edges & gold_edges
fp_set = pipe_edges - gold_edges
fn_set = gold_edges - pipe_edges

pipe_skills = set((c, s) for (c, r, s) in pipe_edges)
gold_skills = set((c, s) for (c, r, s) in gold_edges)

tp_skills = pipe_skills & gold_skills
fp_skills = pipe_skills - gold_skills
fn_skills = gold_skills - pipe_skills

print("=" * 70)
print("     BẢN THẨM ĐỊNH NGUYÊN NHÂN F1 STRICT = 75.50% & RELAXED = 81.93%")
print("=" * 70)
print(f"Tổng số dự đoán:            {len(pipe_edges)}")
print(f"Tổng số nhãn vàng (Gold):   {len(gold_edges)}")
print(f"True Positives (Strict):    {len(tp_set)}")
print(f"False Positives (Strict):   {len(fp_set)}")
print(f"False Negatives (Strict):   {len(fn_set)}")
print(f"Precision Strict:           {len(tp_set)/len(pipe_edges):.2%}")
print(f"Recall Strict:              {len(tp_set)/len(gold_edges):.2%}")
print(f"F1 Strict:                  {2*len(tp_set)/(len(pipe_edges)+len(gold_edges)):.2%}")
print("-" * 70)
print(f"True Positives (Relaxed):   {len(tp_skills)}")
print(f"False Positives (Relaxed):  {len(fp_skills)}")
print(f"False Negatives (Relaxed):  {len(fn_skills)}")
print(f"Precision Relaxed:          {len(tp_skills)/len(pipe_skills):.2%}")
print(f"Recall Relaxed:             {len(tp_skills)/len(gold_skills):.2%}")
print(f"F1 Relaxed:                 {2*len(tp_skills)/(len(pipe_skills)+len(gold_skills)):.2%}")

print("\n" + "=" * 70)
print("1. PHÂN RÃ NGUỒN GỐC 30 FALSE POSITIVES (FP)")
print("=" * 70)
# Group 1: Matches skill, but differs on relation type (TEACHES vs SUPPORTS)
rel_mismatch = []
for c, r, s in fp_set:
    if (c, s) in gold_skills:
        g_rels = [gr for (gc, gr, gs) in gold_edges if gc == c and gs == s]
        rel_mismatch.append((c, s, r, g_rels[0]))

print(f"A. Nhóm lệch nhãn quan hệ (Đúng kỹ năng, nhưng lệch TEACHES <-> SUPPORTS): {len(rel_mismatch)} cạnh")
for c, s, pr, gr in sorted(rel_mismatch):
    print(f"   [{c}] {s}: Dự đoán = {pr} | Gold = {gr}")

pure_fp = []
for c, r, s in fp_set:
    if (c, s) not in gold_skills:
        pure_fp.append((c, r, s))

print(f"\nB. Nhóm kỹ năng ngoài Gold (Pure FP - mô hình đề xuất nhưng chuyên gia không nhận): {len(pure_fp)} cạnh")
for c, r, s in sorted(pure_fp):
    print(f"   [{c}] {r} -> {s}")

print("\n" + "=" * 70)
print("2. PHÂN RÃ NGUỒN GỐC 31 FALSE NEGATIVES (FN - Bị bỏ sót)")
print("=" * 70)
# Group 1: Skill was predicted, but edge missed because relation differed
fn_rel_mismatch = []
for c, r, s in fn_set:
    if (c, s) in pipe_skills:
        p_rels = [pr for (pc, pr, ps) in pipe_edges if pc == c and ps == s]
        fn_rel_mismatch.append((c, s, r, p_rels[0]))

print(f"A. Nhóm bỏ sót do lệch nhãn quan hệ (Strict penalty): {len(fn_rel_mismatch)} cạnh")
for c, s, gr, pr in sorted(fn_rel_mismatch):
    print(f"   [{c}] {s}: Gold = {gr} | Dự đoán = {pr}")

pure_fn = []
for c, r, s in fn_set:
    if (c, s) not in pipe_skills:
        pure_fn.append((c, r, s))

print(f"\nB. Nhóm kỹ năng trong Gold mà Pipeline hoàn toàn không bắt được: {len(pure_fn)} cạnh")
for c, r, s in sorted(pure_fn):
    print(f"   [{c}] {r} -> {s}")
