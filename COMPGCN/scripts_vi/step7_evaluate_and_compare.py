"""
Bước 7: Đánh giá định lượng & Đối chiếu toàn diện 1-1 giữa:
  - Phiên bản Full Tiếng Anh (`data_processed/05_splits` + `checkpoints/`)
  - Phiên bản Full Tiếng Việt (`data_processed_vi/05_splits` + `checkpoints_vi/`)
trên cả 4 mô hình (`SBERT Zero-Shot`, `HeteroSAGE`, `R-GCN`, `CompGCN`),
4 quan hệ mục tiêu, 6 độ đo (`AUC-ROC`, `AUC-PR`, `MRR`, `Hits@1`, `Hits@3`, `Hits@10`)
qua 5-Fold Cross-Validation, kèm phân tích trọng số tàn dư `alpha` và xuất báo cáo khoa học.
"""

import json
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import auc, precision_recall_curve, roc_auc_score

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COMPGCN_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, COMPGCN_DIR)

from schema_vi import RELATION_EN_TO_VI, RELATION_VI_TO_EN, REV_PREFIX_VI, TARGET_RELATIONS_VI
from src_models.model import CompGCNLinkPredictor

HIDDEN_DIM = 128
NUM_LAYERS = 2
K_FOLDS = 5
METRICS = ["AUC-ROC", "AUC-PR", "MRR", "Hits@1", "Hits@3", "Hits@10"]

TARGET_RELATIONS_EN = [
    ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
    ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO"),
]


def compute_auc_pr(y_true, y_scores) -> float:
    try:
        precision, recall, _ = precision_recall_curve(y_true, y_scores)
        return float(auc(recall, precision))
    except Exception:
        return 0.0


def build_test_mp_edges(data, target_relations, rev_prefix: str):
    out = {et: data[et].edge_index for et in data.edge_types}
    for s, name, d in target_relations:
        rel = (s, name, d)
        if rel in data.edge_types and "mp_test_edge_index" in data[rel]:
            e = data[rel]["mp_test_edge_index"]
            out[rel] = e
            out[(d, f"{rev_prefix}{name}", s)] = e.flip(0)
    return out


def get_known_dict(data):
    kp = data.known_pairs.cpu().numpy()
    d = defaultdict(set)
    for u, v in zip(kp[0], kp[1]):
        d[int(u)].add(int(v))
    return d


def evaluate_sbert_zero_shot(splits_dir: str, target_relations, canonical_map=None):
    fold_results = []
    for fold in range(K_FOLDS):
        data = torch.load(os.path.join(splits_dir, f"fold_{fold}.pt"), weights_only=False)
        true_v_dict = get_known_dict(data)
        f_res = {}
        for rel in target_relations:
            src_type, rel_name, dst_type = rel
            canon_rel = canonical_map[rel_name] if canonical_map else rel_name
            test_edge_index = data[rel].test_edge_label_index.numpy()
            test_labels = data[rel].test_edge_label.numpy()

            x_src = data[src_type].x[:, :384].numpy()
            x_dst = data[dst_type].x[:, :384].numpy()
            x_src = x_src / (np.linalg.norm(x_src, axis=1, keepdims=True) + 1e-9)
            x_dst = x_dst / (np.linalg.norm(x_dst, axis=1, keepdims=True) + 1e-9)

            scores = np.sum(x_src[test_edge_index[0]] * x_dst[test_edge_index[1]], axis=1)
            roc = float(roc_auc_score(test_labels, scores)) if len(set(test_labels)) > 1 else 0.5
            pr = compute_auc_pr(test_labels, scores)

            pos_test_edges = test_edge_index[:, test_labels == 1]
            all_pair_scores = np.dot(x_src, x_dst.T)

            mrr_sum, h1, h3, h10 = 0.0, 0, 0, 0
            nq = pos_test_edges.shape[1]
            for i in range(nq):
                u = int(pos_test_edges[0, i])
                v_true = int(pos_test_edges[1, i])
                scores_u = all_pair_scores[u].copy()
                for v_other in true_v_dict[u]:
                    if v_other != v_true:
                        scores_u[v_other] = -np.inf
                ranked = np.argsort(scores_u)[::-1]
                rank = int(np.where(ranked == v_true)[0][0]) + 1
                mrr_sum += 1.0 / rank
                if rank <= 1:
                    h1 += 1
                if rank <= 3:
                    h3 += 1
                if rank <= 10:
                    h10 += 1

            f_res[canon_rel] = {
                "AUC-ROC": roc,
                "AUC-PR": pr,
                "MRR": mrr_sum / nq,
                "Hits@1": h1 / nq,
                "Hits@3": h3 / nq,
                "Hits@10": h10 / nq,
            }
        fold_results.append(f_res)
    return fold_results


def evaluate_gnn_encoder(
    encoder_type: str,
    splits_dir: str,
    ckpt_dir: str,
    target_relations,
    rev_prefix: str,
    device,
    canonical_map=None,
):
    fold_results = []
    alpha_logs = []

    for fold in range(K_FOLDS):
        data = torch.load(os.path.join(splits_dir, f"fold_{fold}.pt"), weights_only=False)
        in_channels_dict = {ntype: data[ntype].x.size(1) for ntype in data.node_types}
        edge_types = list(data.edge_types)
        target_rel_names = [r[1] for r in target_relations]

        model = CompGCNLinkPredictor(
            in_channels_dict=in_channels_dict,
            hidden_dim=HIDDEN_DIM,
            num_layers=NUM_LAYERS,
            edge_types=edge_types,
            target_relations=target_rel_names,
            encoder_type=encoder_type,
        ).to(device)

        ckpt_path = os.path.join(ckpt_dir, f"best_model_fold_{fold}.pt")
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=False), strict=False)
        model.eval()

        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        mp_edge_dict = {k: v.to(device) for k, v in build_test_mp_edges(data, target_relations, rev_prefix).items()}
        true_v_dict = get_known_dict(data)

        f_res = {}
        with torch.no_grad():
            node_embs = model.encoder(x_dict, mp_edge_dict)

            for rel in target_relations:
                src_type, rel_name, dst_type = rel
                canon_rel = canonical_map[rel_name] if canonical_map else rel_name

                # 1. AUC-ROC & AUC-PR
                test_idx_t = data[rel].test_edge_label_index.to(device)
                preds = model(x_dict, mp_edge_dict, {rel: test_idx_t})[rel]
                scores = torch.sigmoid(preds).cpu().numpy()
                labels = data[rel].test_edge_label.cpu().numpy()
                roc = float(roc_auc_score(labels, scores)) if len(set(labels)) > 1 else 0.5
                pr = compute_auc_pr(labels, scores)

                # 2. Filtered Ranking (MRR, Hits@1, Hits@3, Hits@10)
                test_edge_index = data[rel].test_edge_label_index
                test_labels = data[rel].test_edge_label
                pos_test_edges = test_edge_index[:, test_labels == 1]

                if model.encoder_type in ("hetero_sage", "rgcn"):
                    rel_emb = model.rel_embeddings[rel_name]
                else:
                    rel_emb = model.encoder.get_relation_embedding(rel_name)

                num_dst = data[dst_type].num_nodes
                dst_all_embs = node_embs[dst_type]
                nq = pos_test_edges.size(1)
                mrr_sum, h1, h3, h10 = 0.0, 0, 0, 0

                for i in range(nq):
                    u = pos_test_edges[0, i].item()
                    v_true = pos_test_edges[1, i].item()
                    u_emb_rep = node_embs[src_type][u].unsqueeze(0).repeat(num_dst, 1)
                    rel_rep = rel_emb.repeat(num_dst, 1)
                    all_scores = model.decoder(u_emb_rep, rel_rep, dst_all_embs).cpu().numpy()

                    for v_other in true_v_dict[u]:
                        if v_other != v_true:
                            all_scores[v_other] = -np.inf

                    ranked = np.argsort(all_scores)[::-1]
                    rank = int(np.where(ranked == v_true)[0][0]) + 1
                    mrr_sum += 1.0 / rank
                    if rank <= 1:
                        h1 += 1
                    if rank <= 3:
                        h3 += 1
                    if rank <= 10:
                        h10 += 1

                f_res[canon_rel] = {
                    "AUC-ROC": roc,
                    "AUC-PR": pr,
                    "MRR": mrr_sum / nq,
                    "Hits@1": h1 / nq,
                    "Hits@3": h3 / nq,
                    "Hits@10": h10 / nq,
                }

        fold_results.append(f_res)
        if encoder_type == "compgcn":
            alpha_logs.append(model.encoder.get_alpha_values())

    return fold_results, alpha_logs


def summarize_folds(fold_results):
    summary = {}
    rels = list(fold_results[0].keys())
    for r in rels:
        summary[r] = {}
        for m in METRICS:
            vals = [fr[r][m] for fr in fold_results]
            summary[r][m] = {
                "mean": float(np.mean(vals)),
                "std": float(np.std(vals)),
                "folds": [float(v) for v in vals],
            }
    # Macro-average across all 4 target relations
    summary["MACRO_AVG"] = {}
    for m in METRICS:
        fold_macros = [float(np.mean([fr[r][m] for r in rels])) for fr in fold_results]
        summary["MACRO_AVG"][m] = {
            "mean": float(np.mean(fold_macros)),
            "std": float(np.std(fold_macros)),
            "folds": fold_macros,
        }
    return summary


def main():
    results_dir = os.path.join(COMPGCN_DIR, "results_vi")
    os.makedirs(results_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== ĐÁNH GIÁ ĐỐI CHIẾU ANH - VIỆT TRÊN {device} ===")

    en_splits = os.path.join(COMPGCN_DIR, "data_processed", "05_splits")
    vi_splits = os.path.join(COMPGCN_DIR, "data_processed_vi", "05_splits")

    models = ["sbert_zs", "hetero_sage", "rgcn", "compgcn"]
    all_en = {}
    all_vi = {}
    alpha_en, alpha_vi = [], []

    print("\n1. Đang đánh giá Phiên bản Full Tiếng Anh (Baseline gốc)...")
    all_en["sbert_zs"] = summarize_folds(evaluate_sbert_zero_shot(en_splits, TARGET_RELATIONS_EN))
    for enc in ["hetero_sage", "rgcn", "compgcn"]:
        ckpt_dir = os.path.join(COMPGCN_DIR, "checkpoints", enc)
        fr, al = evaluate_gnn_encoder(enc, en_splits, ckpt_dir, TARGET_RELATIONS_EN, "rev_", device)
        all_en[enc] = summarize_folds(fr)
        if enc == "compgcn":
            alpha_en = al

    print("2. Đang đánh giá Phiên bản Full Tiếng Việt (ESCO dịch + Schema Tiếng Việt)...")
    all_vi["sbert_zs"] = summarize_folds(
        evaluate_sbert_zero_shot(vi_splits, TARGET_RELATIONS_VI, canonical_map=RELATION_VI_TO_EN)
    )
    for enc in ["hetero_sage", "rgcn", "compgcn"]:
        ckpt_dir = os.path.join(COMPGCN_DIR, "checkpoints_vi", enc)
        fr, al = evaluate_gnn_encoder(
            enc, vi_splits, ckpt_dir, TARGET_RELATIONS_VI, REV_PREFIX_VI, device, canonical_map=RELATION_VI_TO_EN
        )
        all_vi[enc] = summarize_folds(fr)
        if enc == "compgcn":
            alpha_vi = al

    with open(os.path.join(results_dir, "metrics_en.json"), "w", encoding="utf-8") as f:
        json.dump({"summaries": all_en, "compgcn_alpha": alpha_en}, f, ensure_ascii=False, indent=2)
    with open(os.path.join(results_dir, "metrics_vi.json"), "w", encoding="utf-8") as f:
        json.dump({"summaries": all_vi, "compgcn_alpha": alpha_vi}, f, ensure_ascii=False, indent=2)

    # Xuất bảng CSV đối chiếu chi tiết
    rows = []
    rel_order = ["TEACHES_SKILL", "TEACHES_KNOWLEDGE", "SUPPORTS_SKILL", "SUPPORTS_KNOWLEDGE", "MACRO_AVG"]
    for mod in models:
        for rel_en in rel_order:
            rel_vi = RELATION_EN_TO_VI.get(rel_en, "TRUNG_BINH_VI_MO")
            for m in METRICS:
                en_m = all_en[mod][rel_en][m]["mean"]
                en_s = all_en[mod][rel_en][m]["std"]
                vi_m = all_vi[mod][rel_en][m]["mean"]
                vi_s = all_vi[mod][rel_en][m]["std"]
                diff = vi_m - en_m
                rel_pct = ((vi_m - en_m) / en_m * 100.0) if en_m > 1e-9 else 0.0
                rows.append({
                    "model": mod,
                    "relation_en": rel_en,
                    "relation_vi": rel_vi,
                    "metric": m,
                    "en_mean": round(en_m, 4),
                    "en_std": round(en_s, 4),
                    "vi_mean": round(vi_m, 4),
                    "vi_std": round(vi_s, 4),
                    "delta_vi_minus_en": round(diff, 4),
                    "relative_change_pct": round(rel_pct, 2),
                })

    df_cmp = pd.DataFrame(rows)
    csv_path = os.path.join(results_dir, "comparison_en_vs_vi.csv")
    df_cmp.to_csv(csv_path, index=False, encoding="utf-8")

    # In bảng tổng hợp ra console
    print("\n" + "=" * 105)
    print("SO SÁNH TRỰC TIẾP COMPGCN: FULL TIẾNG ANH vs. FULL TIẾNG VIỆT (5-FOLD MEAN ± STD)")
    print("=" * 105)
    for rel_en in rel_order:
        rel_vi = RELATION_EN_TO_VI.get(rel_en, "TRUNG_BINH_4_QUAN_HE")
        print(f"\n  Quan hệ: {rel_en}  <-->  {rel_vi}")
        print(f"  {'Metric':<10s} | {'CompGCN (EN)':>17s} | {'CompGCN (VI)':>17s} | {'Delta (VI-EN)':>14s} | {'SBERT-ZS (EN)':>17s} | {'SBERT-ZS (VI)':>17s}")
        print(f"  {'-'*10}-+-{'-'*17}-+-{'-'*17}-+-{'-'*14}-+-{'-'*17}-+-{'-'*17}")
        for m in METRICS:
            c_en = all_en["compgcn"][rel_en][m]
            c_vi = all_vi["compgcn"][rel_en][m]
            s_en = all_en["sbert_zs"][rel_en][m]
            s_vi = all_vi["sbert_zs"][rel_en][m]
            delta = c_vi["mean"] - c_en["mean"]
            sign = "+" if delta >= 0 else ""
            print(
                f"  {m:<10s} | {c_en['mean']:.4f} ± {c_en['std']:.4f} | "
                f"{c_vi['mean']:.4f} ± {c_vi['std']:.4f} | {sign}{delta:+.4f}        | "
                f"{s_en['mean']:.4f} ± {s_en['std']:.4f} | {s_vi['mean']:.4f} ± {s_vi['std']:.4f}"
            )

    print("\n  [Learned Residual Alpha - CompGCN]")
    print("    EN Fold 1..5 mean:", {k: round(float(np.mean([a[k] for a in alpha_en])), 4) for k in alpha_en[0]})
    print("    VI Fold 1..5 mean:", {k: round(float(np.mean([a[k] for a in alpha_vi])), 4) for k in alpha_vi[0]})
    print(f"\nĐã lưu toàn bộ kết quả so sánh tại: {csv_path}")


if __name__ == "__main__":
    main()
