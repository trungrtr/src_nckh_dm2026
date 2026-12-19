"""Reproducible Ablation Study runner for Block II.4 HTTT ESCO Skill Mapping.

Runs 100% locally offline (zero LLM API cost):
1. Part A: Layer 02-03 Retrieval Channel Ablation (BM25-only, Dense-only, ESCOXLM-R-only,
   BM25+Dense, 3-Channel Hybrid RRF) + CrossEncoder Reranking on cached Layer 01 mentions
   for the 3 benchmark courses (SC6013, SC6229, SC6237). Computes Recall@K, MRR, and
   downstream Pre-Judge L04 Precision/Recall/F1/Accuracy.
2. Part B: Layer 03-06 Filtering, Guardrails, Scoring, Hard Caps & LLM Verification Ablation
   reconstructed deterministically from saved _stages/ artifacts on:
   - Primary II.4 Benchmark (N = 78 pairs across SC6013, SC6229, SC6237)
   - Extended 8-Course Validation Benchmark (N = 197 pairs from runs/run_1)
   - Full 14 Block II.4 Courses KG Structural Density (#Courses, #ESCO Nodes, #Edges)
3. Part C: Statistical validation (McNemar exact test & 95% Bootstrap CI on Gold78).

Outputs JSON results to data/export/ablation_results/ablation_metrics.json.
"""

from __future__ import annotations

import copy
import dataclasses
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
PIPELINE_PKG_ROOT = ROOT / "src" / "transform" / "esco-skill-mapping"
sys.path.insert(0, str(PIPELINE_PKG_ROOT))

from src.teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig
from src.teaches_skill_pipeline_B.layers.layer_02_retrieval import (
    BM25Matcher,
    DenseMatcher,
    ESCOXLMRMatcher,
    reciprocal_rank_fusion,
)
from src.teaches_skill_pipeline_B.layers.layer_04_reranking import (
    CrossEncoderReranker,
    route_to_tiers,
)
import src.teaches_skill_pipeline_B.layers.layer_04_reranking as l4_mod
from src.teaches_skill_pipeline_B.models.schemas import (
    EvidenceUnit,
    FusedCandidate,
    RawMention,
)


def compute_binary_metrics(
    df_gold: pd.DataFrame,
    pred_set: set[tuple[str, str]],
) -> dict[str, Any]:
    """Compute TP, FP, FN, TN, Precision, Recall, F1, Accuracy and binary prediction vector."""
    tp = fp = fn = tn = 0
    preds: list[int] = []
    labels: list[int] = []
    for _, row in df_gold.iterrows():
        c = str(row["course_code"]).strip()
        lbl = str(row["esco_label"]).strip().lower()
        y = int(row["verdict (1=co, 0=khong)"])
        p = 1 if (c, lbl) in pred_set else 0
        preds.append(p)
        labels.append(y)
        if p == 1 and y == 1:
            tp += 1
        elif p == 1 and y == 0:
            fp += 1
        elif p == 0 and y == 1:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    acc = (tp + tn) / len(df_gold) if len(df_gold) > 0 else 0.0
    return {
        "N": len(df_gold),
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "Precision": round(precision * 100, 2),
        "Recall": round(recall * 100, 2),
        "F1": round(f1 * 100, 2),
        "Accuracy": round(acc * 100, 2),
        "preds": preds,
        "labels": labels,
    }


def mcnemar_exact(preds_a: list[int], preds_b: list[int], labels: list[int]) -> dict[str, Any]:
    """Exact binomial McNemar test comparing correctness of model A vs model B on identical items."""
    n01 = 0  # A wrong, B right
    n10 = 0  # A right, B wrong
    for pa, pb, y in zip(preds_a, preds_b, labels):
        ca = (pa == y)
        cb = (pb == y)
        if (not ca) and cb:
            n01 += 1
        elif ca and (not cb):
            n10 += 1
    n_disc = n01 + n10
    p_val = float(binomtest(min(n01, n10), n_disc, 0.5, alternative="two-sided").pvalue) if n_disc > 0 else 1.0
    return {"A_wrong_B_right": n01, "A_right_B_wrong": n10, "discordant": n_disc, "p_value": round(p_val, 6)}


def bootstrap_ci_f1_acc(preds: list[int], labels: list[int], n_boot: int = 5000, seed: int = 42) -> dict[str, list[float]]:
    """Compute stratified-free 95% percentile bootstrap CIs for Precision, Recall, F1, Accuracy."""
    rng = np.random.default_rng(seed)
    p_arr = np.asarray(preds)
    y_arr = np.asarray(labels)
    n = len(y_arr)
    precs, recs, f1s, accs = [], [], [], []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        ps = p_arr[idx]
        ys = y_arr[idx]
        tp = int(np.sum((ps == 1) & (ys == 1)))
        fp = int(np.sum((ps == 1) & (ys == 0)))
        fn = int(np.sum((ps == 0) & (ys == 1)))
        tn = int(np.sum((ps == 0) & (ys == 0)))
        pr = tp / (tp + fp) if (tp + fp) else 0.0
        rc = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * pr * rc / (pr + rc)) if (pr + rc) else 0.0
        ac = (tp + tn) / n
        precs.append(pr * 100)
        recs.append(rc * 100)
        f1s.append(f1 * 100)
        accs.append(ac * 100)
    return {
        "Precision_CI95": [round(float(np.percentile(precs, 2.5)), 2), round(float(np.percentile(precs, 97.5)), 2)],
        "Recall_CI95": [round(float(np.percentile(recs, 2.5)), 2), round(float(np.percentile(recs, 97.5)), 2)],
        "F1_CI95": [round(float(np.percentile(f1s, 2.5)), 2), round(float(np.percentile(f1s, 97.5)), 2)],
        "Accuracy_CI95": [round(float(np.percentile(accs, 2.5)), 2), round(float(np.percentile(accs, 97.5)), 2)],
    }


def compute_retrieval_ranking_metrics(
    ranked_labels_by_course: dict[str, list[str]],
    gold_positives_by_course: dict[str, set[str]],
    ks: tuple[int, ...] = (5, 10, 15, 25, 50, 100),
) -> dict[str, Any]:
    """Compute micro-averaged Recall@K (over all gold positives) and course/item-level MRR."""
    total_gold = sum(len(v) for v in gold_positives_by_course.values())
    hits_at_k = {k: 0 for k in ks}
    course_mrr_list = []
    item_rr_list = []

    for c, gold_set in gold_positives_by_course.items():
        ranked = ranked_labels_by_course.get(c, [])
        first_rank = None
        for idx, lbl in enumerate(ranked, start=1):
            if lbl in gold_set:
                first_rank = idx
                break
        course_mrr_list.append(1.0 / first_rank if first_rank else 0.0)

        rank_map = {}
        for idx, lbl in enumerate(ranked, start=1):
            if lbl not in rank_map:
                rank_map[lbl] = idx
        for g in gold_set:
            item_rr_list.append(1.0 / rank_map[g] if g in rank_map else 0.0)

        for k in ks:
            topk = set(ranked[:k])
            hits_at_k[k] += len(topk & gold_set)

    out: dict[str, Any] = {
        "total_gold_positives": total_gold,
        "MRR_course": round(float(np.mean(course_mrr_list)), 4),
        "Mean_RR_item": round(float(np.mean(item_rr_list)), 4),
    }
    for k in ks:
        out[f"Recall@{k}"] = round(hits_at_k[k] / total_gold, 4) if total_gold else 0.0
        out[f"Hits@{k}"] = hits_at_k[k]
    return out


def run_retrieval_ablation(cfg: PipelineConfig, gold78: pd.DataFrame) -> dict[str, Any]:
    """Run live Layer 02-03 channel ablations + Layer 04 Reranker on SC6013, SC6229, SC6237."""
    print("\n=== PART A: Running Live Layer 02-03 Retrieval Channel Ablation (0 API cost) ===")
    t_start = time.time()
    bm25_path = ROOT / "data/02_intermediate/esco_filtered/v1/bm25/bm25_corpus.pkl"
    faiss_path = ROOT / "data/02_intermediate/esco_filtered/v1/faiss/esco_full.index"
    meta_path = ROOT / "data/02_intermediate/esco_filtered/v1/faiss/esco_metadata.json"

    bm25_matcher = BM25Matcher(bm25_path, meta_path)
    dense_matcher = DenseMatcher(faiss_path, meta_path, cfg.retrieval.embedding_model)
    escoxlmr_matcher = ESCOXLMRMatcher(
        meta_path,
        getattr(cfg.retrieval, "escoxlmr_model", "jjzha/escoxlmr_skill_extraction"),
    )
    reranker = CrossEncoderReranker(cfg)

    stages_root = ROOT / "data/03_processed/data_teaches_B/_stages"
    courses_3 = ["SC6013", "SC6229", "SC6237"]
    gold_pos_by_course: dict[str, set[str]] = {c: set() for c in courses_3}
    for _, row in gold78[gold78["verdict (1=co, 0=khong)"] == 1].iterrows():
        gold_pos_by_course[row["course_code"]].add(str(row["esco_label"]).strip().lower())

    channel_configs = {
        "BM25_only": ["bm25"],
        "Dense_MPNet_only": ["dense"],
        "ESCOXLMR_only": ["esco_extract"],
        "BM25_plus_Dense": ["bm25", "dense"],
        "Hybrid_3Ch_RRF": ["bm25", "dense", "esco_extract"],
    }

    per_course_raw: dict[str, dict[str, Any]] = {}
    for c in courses_3:
        t0 = time.time()
        sc = stages_root / c
        l00 = json.loads((sc / "layer_00_ingestion.json").read_text(encoding="utf-8"))["data"]
        course_title = l00["course_data"]["hoc_phan"].get("ten_en") or l00["course_data"]["hoc_phan"].get("ten_vi") or c
        evidence_units = [EvidenceUnit(**e) for e in json.loads((sc / "layer_005_evidence_builder.json").read_text(encoding="utf-8"))["data"]]
        mentions = [RawMention(**m) for m in json.loads((sc / "layer_01_extraction.json").read_text(encoding="utf-8"))["data"]]

        bm25_cands = bm25_matcher.match(mentions, top_k=cfg.retrieval.top_k)
        dense_cands = dense_matcher.match(mentions, top_k=cfg.retrieval.top_k)
        esco_cands = escoxlmr_matcher.match(mentions, top_k=cfg.retrieval.top_k)

        per_course_raw[c] = {
            "title": course_title,
            "evidence": evidence_units,
            "all_channels": {
                "bm25": bm25_cands,
                "dense": dense_cands,
                "esco_extract": esco_cands,
            },
        }
        print(f"  Retrieved channels for {c} ({len(mentions)} mentions) in {time.time() - t0:.2f}s")

    results: dict[str, Any] = {}
    for name, ch_list in channel_configs.items():
        t0 = time.time()
        ranked_rrf: dict[str, list[str]] = {}
        ranked_reranked: dict[str, list[str]] = {}
        pred_l4_set: set[tuple[str, str]] = set()
        l4_acc_count = 0

        for c in courses_3:
            info = per_course_raw[c]
            ch_dict = {k: info["all_channels"][k] for k in ch_list}
            # Extract larger top-150 for ranking Recall@100 check, and top-100 for L04 parity
            fused_100 = reciprocal_rank_fusion(
                channel_results=ch_dict,
                direct_candidates=[],
                rrf_k=cfg.retrieval.rrf_k,
                top_k=cfg.retrieval.top_k_per_channel,
            )
            ranked_rrf[c] = [fc.skill_label.strip().lower() for fc in fused_100]

            # Rerank with UniSkill CrossEncoder (top-75) + route_to_tiers
            fused_copy = copy.deepcopy(fused_100)
            reranked = reranker.rerank(fused_copy, info["title"])
            rerank_sorted = sorted(
                reranked,
                key=lambda fc: (fc.combined_score if fc.score_rerank is not None else -1.0, fc.score_rrf),
                reverse=True,
            )
            ranked_reranked[c] = [fc.skill_label.strip().lower() for fc in rerank_sorted]

            for ct in ("skill", "knowledge"):
                sub = [x for x in reranked if x.concept_type == ct]
                acc, _ = route_to_tiers(
                    sub, ct, "SPECIALIZED", cfg.threshold, cfg.hard_cap,
                    c, info["title"], info["evidence"], False, cfg,
                )
                l4_acc_count += len(acc)
                for tc in acc:
                    pred_l4_set.add((c, tc.candidate.skill_label.strip().lower()))

        ret_metrics_rrf = compute_retrieval_ranking_metrics(ranked_rrf, gold_pos_by_course)
        ret_metrics_rerank = compute_retrieval_ranking_metrics(ranked_reranked, gold_pos_by_course, ks=(5, 10, 15, 25, 50))
        l4_eval = compute_binary_metrics(gold78, pred_l4_set)
        l4_eval_clean = {k: v for k, v in l4_eval.items() if k not in ("preds", "labels")}
        results[name] = {
            "retrieval_rrf": ret_metrics_rrf,
            "after_rerank": ret_metrics_rerank,
            "downstream_L4_3courses_count": l4_acc_count,
            "downstream_L4_gold78": l4_eval_clean,
            "preds_l4": l4_eval["preds"],
        }
        print(
            f"  [{name:18s}] R@5={ret_metrics_rrf['Recall@5']:.4f} R@10={ret_metrics_rrf['Recall@10']:.4f} "
            f"R@25={ret_metrics_rrf['Recall@25']:.4f} R@50={ret_metrics_rrf['Recall@50']:.4f} "
            f"R@100={ret_metrics_rrf['Recall@100']:.4f} MRR_item={ret_metrics_rrf['Mean_RR_item']:.4f} | "
            f"L4 F1={l4_eval_clean['F1']:.2f}% (P={l4_eval_clean['Precision']:.2f}%, R={l4_eval_clean['Recall']:.2f}%) "
            f"in {time.time() - t0:.2f}s"
        )

    print(f"PART A finished in {time.time() - t_start:.2f}s")
    return results


def eval_stage_ablation_for_benchmark(
    cfg: PipelineConfig,
    df_gold: pd.DataFrame,
    stages_root: Path,
    courses_all: list[str],
    courses_bench: list[str],
    exp_dir: Path | None = None,
) -> dict[str, Any]:
    """Evaluate Layer 03-06 ablations on a benchmark set + full course set graph metrics."""
    variants = [
        "RRF_Top15",
        "RRF_Top25",
        "CE_Threshold_Only",
        "wo_RRF_Weight",
        "wo_Guardrails",
        "wo_Hard_Caps",
        "wo_CLO_Anchor",
        "wo_LLM_Judge_L4_Full",
        "Full_Pipeline_M4_L5",
    ]

    out: dict[str, Any] = {}
    for vname in variants:
        pred_bench: set[tuple[str, str]] = set()
        graph_edges: set[tuple[str, str]] = set()
        graph_prim = 0
        graph_sec = 0

        for c in courses_all:
            sc = stages_root / c
            l05 = [EvidenceUnit(**e) for e in json.loads((sc / "layer_005_evidence_builder.json").read_text(encoding="utf-8"))["data"]]
            l23 = json.loads((sc / "layer_02_03_retrieval_fusion.json").read_text(encoding="utf-8"))["data"]
            l4d = json.loads((sc / "layer_04_reranking_decisions.json").read_text(encoding="utf-8"))["data"]
            l5d = json.loads((sc / "layer_05_llm_verification.json").read_text(encoding="utf-8"))["data"]["verified_candidates"]

            in_bench = c in courses_bench
            if vname == "RRF_Top15":
                for x in l23[:15]:
                    graph_edges.add((c, x["skill_uri"]))
                    if in_bench:
                        pred_bench.add((c, x["skill_label"].strip().lower()))
                continue
            if vname == "RRF_Top25":
                for x in l23[:25]:
                    graph_edges.add((c, x["skill_uri"]))
                    if in_bench:
                        pred_bench.add((c, x["skill_label"].strip().lower()))
                continue

            raw_cands = [FusedCandidate(**x["candidate"]) for x in (l4d["accepted_for_verification"] + l4d["rejected_or_review"])]

            if vname == "CE_Threshold_Only":
                for cand in raw_cands:
                    th = cfg.threshold.skill_secondary if cand.concept_type == "skill" else cfg.threshold.knowledge_secondary
                    if cand.score_rerank is not None and cand.score_rerank >= th:
                        graph_edges.add((c, cand.skill_uri))
                        if in_bench:
                            pred_bench.add((c, cand.skill_label.strip().lower()))
                continue

            if vname == "wo_LLM_Judge_L4_Full":
                for x in l4d["accepted_for_verification"]:
                    graph_edges.add((c, x["candidate"]["skill_uri"]))
                    if x.get("tier") == "PRIMARY":
                        graph_prim += 1
                    else:
                        graph_sec += 1
                    if in_bench:
                        pred_bench.add((c, x["candidate"]["skill_label"].strip().lower()))
                continue

            if vname == "Full_Pipeline_M4_L5":
                for x in l5d:
                    if x.get("decision") == "ACCEPT":
                        graph_edges.add((c, x["candidate"]["skill_uri"]))
                        if x.get("tier") == "PRIMARY":
                            graph_prim += 1
                        else:
                            graph_sec += 1
                        if in_bench:
                            pred_bench.add((c, x["candidate"]["skill_label"].strip().lower()))
                continue

            # Deterministic Layer 04 ablation re-simulation
            c_cfg = copy.deepcopy(cfg)
            cands = copy.deepcopy(raw_cands)
            ev_list = l05

            if vname == "wo_Hard_Caps":
                for field in c_cfg.hard_cap.__class__.model_fields:
                    setattr(c_cfg.hard_cap, field, 9999)
            elif vname == "wo_RRF_Weight":
                for cand in cands:
                    if cand.score_rerank is not None:
                        cand.combined_score = cand.score_rerank
            elif vname == "wo_CLO_Anchor":
                ev_list = [dataclasses.replace(eu, source_type="CLO", is_boilerplate=False) for eu in l05]

            orig_sec = l4_mod.is_security_drift
            orig_fw = l4_mod.requires_explicit_framework_evidence
            orig_dom_uri = l4_mod.is_domain_blocked_by_uri
            orig_dom_kw = l4_mod.is_domain_blocked_by_keyword
            try:
                if vname == "wo_Guardrails":
                    l4_mod.is_security_drift = lambda *a, **k: False
                    l4_mod.requires_explicit_framework_evidence = lambda *a, **k: False
                    l4_mod.is_domain_blocked_by_uri = lambda *a, **k: False
                    l4_mod.is_domain_blocked_by_keyword = lambda *a, **k: False
                for ct in ("skill", "knowledge"):
                    sub = [x for x in cands if x.concept_type == ct]
                    acc, _ = route_to_tiers(sub, ct, "SPECIALIZED", c_cfg.threshold, c_cfg.hard_cap, c, "", ev_list, False, c_cfg)
                    for tc in acc:
                        graph_edges.add((c, tc.candidate.skill_uri))
                        if tc.tier == "PRIMARY":
                            graph_prim += 1
                        else:
                            graph_sec += 1
                        if in_bench:
                            pred_bench.add((c, tc.candidate.skill_label.strip().lower()))
            finally:
                l4_mod.is_security_drift = orig_sec
                l4_mod.requires_explicit_framework_evidence = orig_fw
                l4_mod.is_domain_blocked_by_uri = orig_dom_uri
                l4_mod.is_domain_blocked_by_keyword = orig_dom_kw

        metrics = compute_binary_metrics(df_gold, pred_bench)
        ci = bootstrap_ci_f1_acc(metrics["preds"], metrics["labels"])
        out[vname] = {
            "metrics": {k: v for k, v in metrics.items() if k not in ("preds", "labels")},
            "bootstrap_ci95": ci,
            "graph_stats": {
                "courses": len(courses_all),
                "unique_esco_nodes": len({u for _, u in graph_edges}),
                "edges": len(graph_edges),
                "primary": graph_prim,
                "secondary": graph_sec,
            },
            "preds": metrics["preds"],
            "labels": metrics["labels"],
        }

    # Optional: Final KG Export M4+M5 vs TEACHES only
    if exp_dir is not None and exp_dir.exists():
        skills_df = pd.read_csv(exp_dir / "Skill.csv", encoding="utf-8-sig")
        uri_to_lbl = dict(zip(skills_df["skill_uri"], skills_df["preferred_label"].str.strip().str.lower()))

        for label_key, files in [
            ("Final_KG_TEACHES_Only", ["rel_TEACHES_SKILL.csv", "rel_TEACHES_KNOWLEDGE.csv"]),
            ("Final_KG_Canonical_M4_M5", ["rel_TEACHES_SKILL.csv", "rel_TEACHES_KNOWLEDGE.csv", "rel_SUPPORTS_SKILL.csv", "rel_SUPPORTS_KNOWLEDGE.csv"]),
        ]:
            pred_kg = set()
            kg_edges = []
            for fn in files:
                df_r = pd.read_csv(exp_dir / fn, encoding="utf-8-sig")
                for _, r in df_r.iterrows():
                    kg_edges.append((r["source_id"], r["target_id"]))
                    if r["source_id"] in courses_bench:
                        pred_kg.add((r["source_id"], uri_to_lbl.get(r["target_id"], "")))
            m_kg = compute_binary_metrics(df_gold, pred_kg)
            ci_kg = bootstrap_ci_f1_acc(m_kg["preds"], m_kg["labels"])
            out[label_key] = {
                "metrics": {k: v for k, v in m_kg.items() if k not in ("preds", "labels")},
                "bootstrap_ci95": ci_kg,
                "graph_stats": {
                    "courses": len(courses_all),
                    "unique_esco_nodes": len({u for _, u in kg_edges}),
                    "edges": len(kg_edges),
                },
                "preds": m_kg["preds"],
                "labels": m_kg["labels"],
            }

    return out


def main() -> None:
    cfg = PipelineConfig()
    gold78 = pd.read_csv(ROOT / "data/benchmark/gold_dataset_httt_specialized.csv", encoding="utf-8-sig")
    gold197 = pd.read_csv(ROOT / "data/benchmark/gold_dataset_httt_specialized_backup_8courses.csv", encoding="utf-8-sig")

    # Part A: Live Retrieval Channel Ablation on 3 II.4 benchmark courses
    part_a = run_retrieval_ablation(cfg, gold78)

    # Part B: Stage 03-06 Ablations on Gold78 (14 II.4 courses) & Gold197 (8 backup courses)
    print("\n=== PART B: Stage 03-06 Ablation on Gold78 (N=78, 14 II.4 courses) ===")
    stages_14 = ROOT / "data/03_processed/data_teaches_B/_stages"
    courses_14 = sorted([p.name for p in stages_14.iterdir() if p.is_dir()])
    part_b_78 = eval_stage_ablation_for_benchmark(
        cfg, gold78, stages_14, courses_14, ["SC6013", "SC6229", "SC6237"],
        exp_dir=ROOT / "data/export/final_kg_export",
    )
    for k, v in part_b_78.items():
        m = v["metrics"]
        gs = v["graph_stats"]
        ci = v["bootstrap_ci95"]
        print(
            f"  {k:26s} | TP={m['TP']:2d} FP={m['FP']:2d} FN={m['FN']:2d} TN={m['TN']:2d} | "
            f"P={m['Precision']:6.2f}% R={m['Recall']:6.2f}% F1={m['F1']:6.2f}% {ci['F1_CI95']} Acc={m['Accuracy']:6.2f}% | "
            f"KG: {gs['unique_esco_nodes']:3d} nodes, {gs['edges']:3d} edges"
        )

    print("\n=== PART B2: Validation on 8-Course Backup Benchmark (N=197, 36 HTTT courses) ===")
    stages_36 = ROOT / "runs/run_1/data_teaches_B/_stages"
    courses_36 = sorted([p.name for p in stages_36.iterdir() if p.is_dir()])
    courses_8 = sorted(gold197["course_code"].unique().tolist())
    part_b_197 = eval_stage_ablation_for_benchmark(cfg, gold197, stages_36, courses_36, courses_8, exp_dir=None)
    for k, v in part_b_197.items():
        m = v["metrics"]
        gs = v["graph_stats"]
        print(
            f"  {k:26s} | TP={m['TP']:3d} FP={m['FP']:2d} FN={m['FN']:2d} TN={m['TN']:2d} | "
            f"P={m['Precision']:6.2f}% R={m['Recall']:6.2f}% F1={m['F1']:6.2f}% Acc={m['Accuracy']:6.2f}% | "
            f"36-KG: {gs['unique_esco_nodes']:3d} nodes, {gs['edges']:3d} edges"
        )

    # Part C: McNemar tests on Gold78 & Gold197
    labels78 = part_b_78["Full_Pipeline_M4_L5"]["labels"]
    p_full78 = part_b_78["Full_Pipeline_M4_L5"]["preds"]
    p_l4_78 = part_b_78["wo_LLM_Judge_L4_Full"]["preds"]
    p_rrf15_78 = part_b_78["RRF_Top15"]["preds"]
    p_norrfw_78 = part_b_78["wo_RRF_Weight"]["preds"]
    p_ai78 = [1 if str(r.get("ai_suggestion", "")).strip().startswith("1") else 0 for _, r in gold78.iterrows()]
    m_ai78 = compute_binary_metrics(gold78, {
        (r["course_code"], str(r["esco_label"]).strip().lower())
        for _, r in gold78.iterrows() if str(r.get("ai_suggestion", "")).strip().startswith("1")
    })

    mcnemar_results = {
        "Gold78_woJudge_vs_Full": mcnemar_exact(p_l4_78, p_full78, labels78),
        "Gold78_RRFTop15_vs_Full": mcnemar_exact(p_rrf15_78, p_full78, labels78),
        "Gold78_woRRFWeight_vs_Full": mcnemar_exact(p_norrfw_78, p_full78, labels78),
        "Gold78_aiSuggestion_vs_Full": mcnemar_exact(p_ai78, p_full78, labels78),
        "Gold197_woJudge_vs_Full": mcnemar_exact(
            part_b_197["wo_LLM_Judge_L4_Full"]["preds"],
            part_b_197["Full_Pipeline_M4_L5"]["preds"],
            part_b_197["Full_Pipeline_M4_L5"]["labels"],
        ),
        "Gold197_RRFTop15_vs_Full": mcnemar_exact(
            part_b_197["RRF_Top15"]["preds"],
            part_b_197["Full_Pipeline_M4_L5"]["preds"],
            part_b_197["Full_Pipeline_M4_L5"]["labels"],
        ),
    }
    print("\n=== PART C: Exact McNemar Significance Tests ===")
    for k, v in mcnemar_results.items():
        print(f"  {k:32s}: {v}")

    # Baseline ai_suggestion summary
    ai_summary = {k: v for k, v in m_ai78.items() if k not in ("preds", "labels")}
    ai_summary["bootstrap_ci95"] = bootstrap_ci_f1_acc(m_ai78["preds"], m_ai78["labels"])

    # Strip large binary vectors before JSON dump
    def strip_vecs(d: dict[str, Any]) -> dict[str, Any]:
        return {k: {ik: iv for ik, iv in v.items() if ik not in ("preds", "labels", "preds_l4")} for k, v in d.items()}

    out_dir = ROOT / "data/export/ablation_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "retrieval_channel_ablation_gold78": strip_vecs(part_a),
        "pipeline_stage_ablation_gold78_14courses": strip_vecs(part_b_78),
        "pipeline_stage_ablation_gold197_36courses": strip_vecs(part_b_197),
        "baseline_ai_suggestion_gold78": ai_summary,
        "mcnemar_tests": mcnemar_results,
    }
    out_path = out_dir / "ablation_metrics.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved full ablation metrics to {out_path}")


if __name__ == "__main__":
    main()
