"""S8 — Evaluation Metrics (Mục 7.3)."""
import math
from typing import Dict, List


def dcg_at_k(relevance: List[int], k: int) -> float:
    """Tính DCG@k."""
    relevance = relevance[:k]
    return sum(rel / math.log2(idx + 2) for idx, rel in enumerate(relevance))


def ndcg_at_k(relevance: List[int], k: int) -> float:
    """Tính nDCG@k."""
    dcg = dcg_at_k(relevance, k)
    if not dcg:
        return 0.0
    ideal_relevance = sorted(relevance, reverse=True)
    idcg = dcg_at_k(ideal_relevance, k)
    return dcg / idcg if idcg > 0 else 0.0


def hit_rate_at_k(relevance: List[int], k: int, threshold: int = 1) -> float:
    """Tính Hit@k (có ít nhất 1 mục đạt mức relevance >= threshold)."""
    return 1.0 if any(r >= threshold for r in relevance[:k]) else 0.0


def precision_at_k(relevance: List[int], k: int, threshold: int = 1) -> float:
    """Tính Precision@k."""
    if not k:
        return 0.0
    hits = sum(1 for r in relevance[:k] if r >= threshold)
    return hits / k


def evaluate_ranking(recommended_ids: List[str], ground_truth: Dict[str, int], k: int = 10) -> dict:
    """Đánh giá 1 danh sách gợi ý.
    
    Args:
        recommended_ids: Danh sách mã học phần gợi ý, đã xếp hạng.
        ground_truth: Dictionary ánh xạ mã HP -> điểm relevance (0-3).
        k: Top-K để đánh giá.
    """
    relevance = [ground_truth.get(course_id, 0) for course_id in recommended_ids]
    
    return {
        f"ndcg@{k}": round(ndcg_at_k(relevance, k), 4),
        f"hit@{k}": round(hit_rate_at_k(relevance, k, threshold=1), 4),
        f"precision@{k}": round(precision_at_k(relevance, k, threshold=1), 4),
    }

def evaluate_system(recommendations_by_career: Dict[str, List[str]], 
                    ground_truth_by_career: Dict[str, Dict[str, int]], 
                    k_list: List[int] = [5, 10]) -> dict:
    """Đánh giá toàn hệ thống (trung bình macro qua các nghề)."""
    metrics = {f"ndcg@{k}": [] for k in k_list}
    metrics.update({f"hit@{k}": [] for k in k_list})
    metrics.update({f"precision@{k}": [] for k in k_list})
    
    for career_id, recs in recommendations_by_career.items():
        if career_id not in ground_truth_by_career:
            continue
        gt = ground_truth_by_career[career_id]
        
        for k in k_list:
            res = evaluate_ranking(recs, gt, k)
            metrics[f"ndcg@{k}"].append(res[f"ndcg@{k}"])
            metrics[f"hit@{k}"].append(res[f"hit@{k}"])
            metrics[f"precision@{k}"].append(res[f"precision@{k}"])
            
    # Tính trung bình
    avg_metrics = {}
    for key, vals in metrics.items():
        avg_metrics[key] = round(sum(vals) / len(vals), 4) if vals else 0.0
        
    return avg_metrics
