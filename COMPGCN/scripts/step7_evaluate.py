import os
import sys
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, precision_recall_curve, auc
from collections import defaultdict

# Add project root to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src_models.model import CompGCNLinkPredictor

import argparse

# ---- Hyperparameters (must match training) ----
HIDDEN_DIM = 128
NUM_LAYERS = 2
K_FOLDS = 5

# ---- Encoder types to evaluate ----
ENCODER_TYPES = ["hetero_sage", "compgcn", "rgcn"]

if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

TARGET_RELATIONS = [
    ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
    ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO"),
]


def edge_index_dict_for(data, phase):
    """
    phase in ('train', 'val', 'test'):
    - 'train': default background graph + MP edges (data.edge_index_dict)
    - 'val': background graph + all train_pos edges
    - 'test': background graph + all train_pos + val_pos edges
    """
    assert phase in ("train", "val", "test")
    out = {et: data[et].edge_index for et in data.edge_types}
    if phase == "train":
        return out
    key = "mp_val_edge_index" if phase == "val" else "mp_test_edge_index"
    for (s, name, d) in TARGET_RELATIONS:
        rel = (s, name, d)
        if rel in data.edge_types and hasattr(data[rel], key):
            e = getattr(data[rel], key)
            out[rel] = e
            out[(d, f"rev_{name}", s)] = e.flip(0)
    return out


def compute_auc_pr(y_true, y_scores):
    """Compute Area Under the Precision-Recall Curve"""
    if len(np.unique(y_true)) < 2:
        return 0.0
    precision, recall, _ = precision_recall_curve(y_true, y_scores)
    return auc(recall, precision)


def evaluate_ranking_filtered(model, data, rel, device):
    """
    Evaluate MRR and Hits@K (filtered) for a specific relation.
    For each positive test edge (u, v), rank v among all possible destinations v',
    filtering out any v' where (u, v') is a known positive edge in the full graph.
    """
    if not hasattr(data[rel], 'test_edge_label_index'):
        return None

    test_edge_index = data[rel].test_edge_label_index
    test_labels = data[rel].test_edge_label
    
    # Get only positive test edges
    pos_mask = test_labels == 1
    pos_test_edges = test_edge_index[:, pos_mask]
    if pos_test_edges.size(1) == 0:
        return None

    src_type, rel_name, dst_type = rel
    
    # Dictionary mapping u -> set of all true v's (using known_pairs across all 4 relations if available)
    true_v_dict = defaultdict(set)
    if hasattr(data, 'known_pairs'):
        kp = data.known_pairs.cpu().numpy()
        for u, v in zip(kp[0], kp[1]):
            true_v_dict[int(u)].add(int(v))
    else:
        train_pos_edges = data[rel].train_edge_label_index[:, data[rel].train_edge_label == 1]
        all_pos_edges = torch.cat([train_pos_edges, pos_test_edges], dim=1).cpu().numpy()
        for i in range(all_pos_edges.shape[1]):
            true_v_dict[all_pos_edges[0, i]].add(all_pos_edges[1, i])

    # Forward pass to get node embeddings and relation embedding using test MP edges
    model.eval()
    with torch.no_grad():
        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        edge_index_dict_raw = edge_index_dict_for(data, "test")
        edge_index_dict = {k: v.to(device) for k, v in edge_index_dict_raw.items()}
        
        # We need to manually call components to get all-pair scores efficiently
        h_dict = model.encoder(x_dict, edge_index_dict)
        h_src_all = h_dict[src_type]
        h_dst_all = h_dict[dst_type]
        
        # Get relation embedding (source depends on encoder type)
        if model.encoder_type in ("hetero_sage", "rgcn"):
            r_emb = model.rel_embeddings[rel_name]  # [1, hidden_dim]
        else:  # compgcn
            r_emb = model.encoder.get_relation_embedding(rel_name)  # [1, hidden_dim]

        # Calculate scores for all pairs using RotatE logic
        re_s, im_s = torch.chunk(h_src_all, 2, dim=-1)
        re_t, im_t = torch.chunk(h_dst_all, 2, dim=-1)
        
        half_dim = r_emb.size(-1) // 2
        theta = r_emb[..., :half_dim]
        re_r = torch.cos(theta)
        im_r = torch.sin(theta)
        
        # h * r (Complex multiplication)
        re_hr = re_s * re_r - im_s * im_r
        im_hr = re_s * im_r + im_s * re_r
        
        # Calculate all-pair distances using cdist with p=1 (Manhattan distance)
        re_dist = torch.cdist(re_hr, re_t, p=1.0)
        im_dist = torch.cdist(im_hr, im_t, p=1.0)
        
        distance = re_dist + im_dist
        gamma = model.decoder.gamma.item() if hasattr(model.decoder, 'gamma') else 9.0
        all_pair_scores = (gamma - distance).cpu().numpy()

    # Calculate metrics
    mrr_sum = 0.0
    hits_1 = 0
    hits_3 = 0
    hits_10 = 0
    num_queries = pos_test_edges.size(1)
    
    pos_test_edges_np = pos_test_edges.cpu().numpy()
    
    for i in range(num_queries):
        u = pos_test_edges_np[0, i]
        v_true = pos_test_edges_np[1, i]
        
        # Get scores for query u against all v
        scores_u = all_pair_scores[u].copy()
        
        # Filter out other true positives (set their score to -inf)
        for v_other in true_v_dict[u]:
            if v_other != v_true:
                scores_u[v_other] = -np.inf
                
        # Rank v_true
        # Sort indices descending
        ranked_indices = np.argsort(scores_u)[::-1]
        
        # Find rank of v_true (1-based)
        rank = np.where(ranked_indices == v_true)[0][0] + 1
        
        mrr_sum += 1.0 / rank
        if rank <= 1: hits_1 += 1
        if rank <= 3: hits_3 += 1
        if rank <= 10: hits_10 += 1

    return {
        'MRR': mrr_sum / num_queries,
        'Hits@1': hits_1 / num_queries,
        'Hits@3': hits_3 / num_queries,
        'Hits@10': hits_10 / num_queries,
    }


def evaluate_auc(model, data, rel, device):
    """Evaluate AUC-ROC and AUC-PR for a specific relation."""
    if not hasattr(data[rel], 'test_edge_label_index'):
        return None

    model.eval()
    with torch.no_grad():
        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        edge_index_dict_raw = edge_index_dict_for(data, "test")
        edge_index_dict = {k: v.to(device) for k, v in edge_index_dict_raw.items()}
        
        target_dict = {rel: data[rel].test_edge_label_index.to(device)}
        predictions = model(x_dict, edge_index_dict, target_dict)
        
        if rel not in predictions:
            return None
            
        scores = predictions[rel].cpu().numpy()
        labels = data[rel].test_edge_label.cpu().numpy()

    try:
        roc = roc_auc_score(labels, scores)
    except ValueError:
        roc = 0.5
        
    pr = compute_auc_pr(labels, scores)
    return {'AUC-ROC': roc, 'AUC-PR': pr}


def evaluate_zero_shot_baseline(data):
    """
    Zero-Shot Baseline: Dot product of original SBERT embeddings.
    No GNN, no training.
    """
    results = defaultdict(list)
    
    for rel in TARGET_RELATIONS:
        src_type, rel_name, dst_type = rel
        if not hasattr(data[rel], 'test_edge_label_index'):
            continue
            
        test_edge_index = data[rel].test_edge_label_index.numpy()
        test_labels = data[rel].test_edge_label.numpy()
        
        # Original features (assuming first 384 dims are SBERT)
        x_src = data[src_type].x[:, :384].numpy()
        x_dst = data[dst_type].x[:, :384].numpy()
        
        # L2 Normalize for cosine similarity / stable dot product
        x_src = x_src / (np.linalg.norm(x_src, axis=1, keepdims=True) + 1e-9)
        x_dst = x_dst / (np.linalg.norm(x_dst, axis=1, keepdims=True) + 1e-9)
        
        # 1. Evaluate AUC-ROC & AUC-PR
        scores = np.sum(x_src[test_edge_index[0]] * x_dst[test_edge_index[1]], axis=1)
        try:
            roc = roc_auc_score(test_labels, scores)
        except ValueError:
            roc = 0.5
        pr = compute_auc_pr(test_labels, scores)
        
        # 2. Evaluate Ranking (MRR, Hits)
        pos_mask = test_labels == 1
        pos_test_edges = test_edge_index[:, pos_mask]
        
        if pos_test_edges.shape[1] > 0:
            true_v_dict = defaultdict(set)
            if hasattr(data, 'known_pairs'):
                kp = data.known_pairs.cpu().numpy()
                for u, v in zip(kp[0], kp[1]):
                    true_v_dict[int(u)].add(int(v))
            else:
                train_pos_edges = data[rel].train_edge_label_index[:, data[rel].train_edge_label == 1].numpy()
                all_pos_edges = np.concatenate([train_pos_edges, pos_test_edges], axis=1)
                for i in range(all_pos_edges.shape[1]):
                    true_v_dict[all_pos_edges[0, i]].add(all_pos_edges[1, i])
                
            all_pair_scores = np.dot(x_src, x_dst.T)
            
            mrr_sum = 0.0
            hits_1, hits_3, hits_10 = 0, 0, 0
            num_queries = pos_test_edges.shape[1]
            
            for i in range(num_queries):
                u = pos_test_edges[0, i]
                v_true = pos_test_edges[1, i]
                
                scores_u = all_pair_scores[u].copy()
                for v_other in true_v_dict[u]:
                    if v_other != v_true:
                        scores_u[v_other] = -np.inf
                        
                ranked_indices = np.argsort(scores_u)[::-1]
                rank = np.where(ranked_indices == v_true)[0][0] + 1
                
                mrr_sum += 1.0 / rank
                if rank <= 1: hits_1 += 1
                if rank <= 3: hits_3 += 1
                if rank <= 10: hits_10 += 1
                
            results[rel_name] = {
                'AUC-ROC': roc, 'AUC-PR': pr,
                'MRR': mrr_sum/num_queries,
                'Hits@1': hits_1/num_queries,
                'Hits@3': hits_3/num_queries,
                'Hits@10': hits_10/num_queries
            }
            
    return results


def evaluate_encoder(encoder_type, device):
    """Evaluate a trained encoder across all folds. Returns per-fold metrics."""
    splits_dir = "../data_processed/05_splits"
    ckpt_suffix = f"_{NUM_LAYERS}_layers" if NUM_LAYERS != 2 else ""
    checkpoint_dir = f"../checkpoints/{encoder_type}{ckpt_suffix}"
    
    all_fold_results = []
    alpha_log = []  # Only for compgcn
    
    for fold in range(K_FOLDS):
        print(f"\n{'='*50}")
        print(f"Evaluating Fold {fold + 1}/{K_FOLDS} [{encoder_type}]")
        print(f"{'='*50}")
        
        fold_path = os.path.join(splits_dir, f"fold_{fold}.pt")
        data = torch.load(fold_path, weights_only=False)
        
        # Load model
        in_channels_dict = {ntype: data[ntype].x.size(1) for ntype in data.node_types}
        edge_types = list(data.edge_types)
        target_rel_names = [rel[1] for rel in TARGET_RELATIONS]
        
        model = CompGCNLinkPredictor(
            in_channels_dict=in_channels_dict,
            hidden_dim=HIDDEN_DIM,
            num_layers=NUM_LAYERS,
            edge_types=edge_types,
            target_relations=target_rel_names,
            encoder_type=encoder_type,
        ).to(device)
        
        ckpt_path = os.path.join(checkpoint_dir, f"best_model_fold_{fold}.pt")
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=False), strict=False)
        
        fold_metrics = {}
        for rel in TARGET_RELATIONS:
            rel_name = rel[1]
            auc_res = evaluate_auc(model, data, rel, device)
            rank_res = evaluate_ranking_filtered(model, data, rel, device)
            
            if auc_res and rank_res:
                fold_metrics[rel_name] = {**auc_res, **rank_res}
                print(f"  {rel_name}:")
                print(f"    AUC-ROC: {auc_res['AUC-ROC']:.4f} | AUC-PR: {auc_res['AUC-PR']:.4f}")
                print(f"    MRR: {rank_res['MRR']:.4f} | Hits@10: {rank_res['Hits@10']:.4f}")
        
        all_fold_results.append(fold_metrics)
        
        # Log alpha for CompGCN
        if encoder_type == "compgcn":
            alpha_vals = model.encoder.get_alpha_values()
            alpha_log.append(alpha_vals)
    
    return all_fold_results, alpha_log


def compute_summary(all_fold_results):
    """Compute mean ± std across folds for each relation and metric."""
    summary = {}
    metrics = ['AUC-ROC', 'AUC-PR', 'MRR', 'Hits@1', 'Hits@3', 'Hits@10']
    
    for rel in TARGET_RELATIONS:
        rel_name = rel[1]
        summary[rel_name] = {}
        for m in metrics:
            values = [fold_res[rel_name][m] for fold_res in all_fold_results if rel_name in fold_res]
            if values:
                summary[rel_name][m] = {'mean': np.mean(values), 'std': np.std(values)}
            else:
                summary[rel_name][m] = {'mean': 0.0, 'std': 0.0}
    
    return summary


def print_comparison(sbert_summary, all_summaries):
    """Print the full N-way comparison table.
    
    Args:
        sbert_summary: {rel_name: {metric: {'mean': ..., 'std': ...}}} for SBERT.
        all_summaries: {encoder_type: {rel_name: {metric: {'mean': ..., 'std': ...}}}}
    """
    metrics = ['AUC-ROC', 'AUC-PR', 'MRR', 'Hits@1', 'Hits@3', 'Hits@10']
    encoder_names = list(all_summaries.keys())
    col_labels = ['SBERT (ZS)'] + [e.upper().replace('HETERO_SAGE', 'HeteroSAGE') for e in encoder_names]
    
    n_encoders = len(col_labels)
    title_parts = ' vs '.join(col_labels)
    print(f"\n{'='*100}")
    print(f"{n_encoders}-WAY COMPARISON: {title_parts}")
    print(f"{'='*100}")
    
    for rel in TARGET_RELATIONS:
        rel_name = rel[1]
        print(f"\n  Relation: {rel_name}")
        
        # Header
        header = f"  {'Metric':<12s}"
        sep_line = f"  {'-'*12}"
        for label in col_labels:
            header += f" | {label:>16s}"
            sep_line += f"-+-{'-'*16}"
        print(header)
        print(sep_line)
        
        for m in metrics:
            # Gather values from SBERT + all encoders
            vals_mean = []
            val_strings = []
            
            # SBERT
            sb_mean = sbert_summary.get(rel_name, {}).get(m, {}).get('mean', 0.0)
            sb_std = sbert_summary.get(rel_name, {}).get(m, {}).get('std', 0.0)
            vals_mean.append(sb_mean)
            val_strings.append(f"{sb_mean:.4f}±{sb_std:.4f}")
            
            # Each encoder
            for enc in encoder_names:
                enc_mean = all_summaries[enc].get(rel_name, {}).get(m, {}).get('mean', 0.0)
                enc_std = all_summaries[enc].get(rel_name, {}).get(m, {}).get('std', 0.0)
                vals_mean.append(enc_mean)
                val_strings.append(f"{enc_mean:.4f}±{enc_std:.4f}")
            
            # Mark best with *
            best_idx = int(np.argmax(vals_mean))
            val_strings[best_idx] = '*' + val_strings[best_idx]
            
            row = f"  {m:<12s}"
            for s in val_strings:
                row += f" | {s:>16s}"
            print(row)


def main():
    class TeeLogger:
        def __init__(self, filename):
            self.terminal = sys.stdout
            self.log = open(filename, "w", encoding="utf-8")
        def write(self, message):
            self.terminal.write(message)
            self.log.write(message)
        def flush(self):
            self.terminal.flush()
            self.log.flush()
            
    # Ghi log tự động ra file evaluate_output.txt
    log_path = os.path.join(os.path.dirname(__file__), '..', 'evaluate_output.txt')
    sys.stdout = TeeLogger(log_path)
    
    global NUM_LAYERS, ENCODER_TYPES
    parser = argparse.ArgumentParser(description="Evaluate Graph Link Prediction Models")
    parser.add_argument('--num_layers', type=int, default=2, help='Number of GNN layers')
    parser.add_argument('--encoder_types', type=str, nargs='+', default=["hetero_sage", "compgcn", "rgcn"], help='List of encoders to evaluate')
    args = parser.parse_args()

    NUM_LAYERS = args.num_layers
    ENCODER_TYPES = args.encoder_types

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    print(f"Config: num_layers={NUM_LAYERS}, encoders={ENCODER_TYPES}")
    
    # 1. Evaluate SBERT Zero-Shot (all 5 folds for fair mean±std comparison)
    print(f"\n{'#'*60}")
    print(f"# EVALUATING: SBERT ZERO-SHOT BASELINE (5 folds)")
    print(f"{'#'*60}")
    splits_dir = "../data_processed/05_splits"
    
    sbert_all_fold_results = []
    for fold in range(K_FOLDS):
        data_fold = torch.load(os.path.join(splits_dir, f"fold_{fold}.pt"), weights_only=False)
        sbert_fold = evaluate_zero_shot_baseline(data_fold)
        sbert_all_fold_results.append(sbert_fold)
        print(f"  Fold {fold+1} done.")
    
    # Compute SBERT summary (mean ± std across folds)
    sbert_summary = {}
    sbert_metrics = ['AUC-ROC', 'AUC-PR', 'MRR', 'Hits@1', 'Hits@3', 'Hits@10']
    for rel in TARGET_RELATIONS:
        rel_name = rel[1]
        sbert_summary[rel_name] = {}
        for m in sbert_metrics:
            values = [fr[rel_name][m] for fr in sbert_all_fold_results if rel_name in fr]
            if values:
                sbert_summary[rel_name][m] = {'mean': np.mean(values), 'std': np.std(values)}
            else:
                sbert_summary[rel_name][m] = {'mean': 0.0, 'std': 0.0}
    
    # Print SBERT summary
    print(f"\n  SBERT Zero-Shot Summary (Mean ± Std over {K_FOLDS} folds):")
    for rel_name, mdict in sbert_summary.items():
        print(f"    {rel_name}:")
        for m in sbert_metrics:
            print(f"      {m}: {mdict[m]['mean']:.4f} ± {mdict[m]['std']:.4f}")
    
    # 2. Evaluate each encoder type
    all_summaries = {}
    all_alpha_logs = {}
    
    for encoder_type in ENCODER_TYPES:
        print(f"\n{'#'*60}")
        print(f"# EVALUATING: {encoder_type.upper()}")
        print(f"{'#'*60}")
        
        fold_results, alpha_log = evaluate_encoder(encoder_type, device)
        summary = compute_summary(fold_results)
        all_summaries[encoder_type] = summary
        
        if alpha_log:
            all_alpha_logs[encoder_type] = alpha_log
        
        # Print per-encoder summary
        print(f"\n{'='*50}")
        print(f"{encoder_type.upper()} SUMMARY (Mean ± Std over {K_FOLDS} folds)")
        print(f"{'='*50}")
        metrics = ['AUC-ROC', 'AUC-PR', 'MRR', 'Hits@1', 'Hits@3', 'Hits@10']
        for rel in TARGET_RELATIONS:
            rel_name = rel[1]
            print(f"\n  Relation: {rel_name}")
            for m in metrics:
                mean_val = summary[rel_name][m]['mean']
                std_val = summary[rel_name][m]['std']
                print(f"    {m:10s}: {mean_val:.4f} ± {std_val:.4f}")
    
    # 3. Print N-way comparison
    print_comparison(sbert_summary, all_summaries)
    
    # 4. Print CompGCN alpha values
    if "compgcn" in all_alpha_logs:
        print(f"\n{'='*60}")
        print(f"COMPGCN LEARNED ALPHA (Residual Weight, after sigmoid)")
        print(f"{'='*60}")
        for fold_idx, alpha_vals in enumerate(all_alpha_logs["compgcn"]):
            alpha_str = " | ".join([f"{k}: {v:.4f}" for k, v in alpha_vals.items()])
            print(f"  Fold {fold_idx+1}: {alpha_str}")
        
        # Compute mean alpha per node type
        node_types = list(all_alpha_logs["compgcn"][0].keys())
        print(f"\n  Mean alpha across folds:")
        for ntype in node_types:
            vals = [a[ntype] for a in all_alpha_logs["compgcn"]]
            print(f"    {ntype}: {np.mean(vals):.4f} ± {np.std(vals):.4f}")


if __name__ == "__main__":
    main()
