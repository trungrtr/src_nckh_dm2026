import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Set
from sklearn.metrics import cohen_kappa_score
from scipy.stats import bootstrap

def compute_cohen_kappa(annotator1_labels: List[int], annotator2_labels: List[int]) -> float:
    """
    Tính chỉ số Cohen's Kappa để đánh giá độ đồng thuận giữa 2 người gán nhãn.
    Input: Danh sách nhãn (ví dụ 1=khớp, 0=không khớp) của 2 annotators trên cùng tập cặp (Môn học - Kỹ năng).
    """
    return cohen_kappa_score(annotator1_labels, annotator2_labels)

def compute_retrieval_metrics(predictions: Dict[str, List[str]], gold_standards: Dict[str, Set[str]], k_values: List[int] = [5, 10, 50]) -> dict:
    """
    Tính Recall@K và MRR cho tầng Retrieval/Ranking.
    predictions: dict map từ query_id (Course/Evidence) -> danh sách ứng viên (ESCO URIs) đã rank.
    gold_standards: dict map từ query_id -> tập hợp các ESCO URIs đúng.
    """
    results = {}
    
    # MRR
    mrr_sum = 0.0
    valid_queries = 0
    
    for qid, pred_list in predictions.items():
        if qid not in gold_standards or not gold_standards[qid]:
            continue
        valid_queries += 1
        golds = gold_standards[qid]
        
        # Tìm rank của item đúng đầu tiên
        for rank, p in enumerate(pred_list, 1):
            if p in golds:
                mrr_sum += 1.0 / rank
                break
                
    results['MRR'] = mrr_sum / valid_queries if valid_queries > 0 else 0.0
    
    # Recall@K
    for k in k_values:
        recall_sum = 0.0
        for qid, pred_list in predictions.items():
            if qid not in gold_standards or not gold_standards[qid]:
                continue
            golds = gold_standards[qid]
            top_k_preds = set(pred_list[:k])
            
            # Recall = số lượng đoán đúng trong top K / tổng số nhãn đúng
            hits = len(top_k_preds.intersection(golds))
            recall_sum += hits / len(golds)
            
        results[f'Recall@{k}'] = recall_sum / valid_queries if valid_queries > 0 else 0.0
        
    return results

def compute_edge_metrics(pred_edges: Set[Tuple[str, str]], gold_edges: Set[Tuple[str, str]]) -> dict:
    """
    Tính Precision, Recall, F1 ở mức cạnh (Edge-level) cho đồ thị tri thức.
    Mỗi edge là một tuple (Course_ID, ESCO_URI) hoặc (Evidence_ID, ESCO_URI).
    """
    tp = len(pred_edges.intersection(gold_edges))
    fp = len(pred_edges - gold_edges)
    fn = len(gold_edges - pred_edges)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    
    return {
        'Precision': precision,
        'Recall': recall,
        'F1_Score': f1,
        'TP': tp,
        'FP': fp,
        'FN': fn
    }

def compute_bootstrap_ci(data: np.ndarray, statistic_func, n_resamples: int = 1000) -> Tuple[float, float]:
    """
    Tính khoảng tin cậy (Bootstrap CI) 95% cho một độ đo.
    data: mảng numpy 1D chứa dữ liệu (ví dụ: mảng điểm F1 của từng môn học).
    """
    res = bootstrap((data,), statistic_func, confidence_level=0.95, n_resamples=n_resamples, method='percentile')
    return res.confidence_interval.low, res.confidence_interval.high

# --- Ví dụ hàm tính ngưỡng (Threshold Tuning) ---
def tune_threshold_on_dev(dev_scores: List[float], dev_labels: List[int], thresholds: np.ndarray) -> float:
    """
    Tìm ngưỡng (threshold) tốt nhất trên tập Dev dựa trên F1-Score.
    dev_scores: Điểm confidence (ví dụ từ CrossEncoder) của các cặp ứng viên.
    dev_labels: Nhãn đúng (1) hoặc sai (0).
    """
    best_f1 = 0.0
    best_thresh = 0.0
    
    for th in thresholds:
        preds = [1 if s >= th else 0 for s in dev_scores]
        
        tp = sum(1 for p, l in zip(preds, dev_labels) if p == 1 and l == 1)
        fp = sum(1 for p, l in zip(preds, dev_labels) if p == 1 and l == 0)
        fn = sum(1 for p, l in zip(preds, dev_labels) if p == 0 and l == 1)
        
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
        
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = th
            
    return best_thresh
