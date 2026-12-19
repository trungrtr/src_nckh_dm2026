import pandas as pd
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
DIR_RUN1 = ROOT / "runs" / "run_1" / "final_kg_export"
DIR_RUN2 = ROOT / "data" / "export" / "final_kg_export"

def compare_runs(dir1: Path, dir2: Path):
    print("=" * 95)
    print("           BÁO CÁO ĐO LƯỜNG ĐỘ LỆCH (VARIANCE & DIVERGENCE) GIỮA CÁC LẦN CHẠY")
    print("=" * 95)
    print(f"Bản chạy 1 (Run 1): {dir1}")
    print(f"Bản chạy 2 (Run 2): {dir2}")
    print("-" * 95)
    
    rel_files = sorted(dir1.glob("rel_*.csv"))
    
    total_r1_all = 0
    total_r2_all = 0
    total_matched_all = 0
    total_diff_all = 0
    
    print(f"{'Tên quan hệ (Relationship)':<28} | {'Run 1':<7} | {'Run 2':<7} | {'Khớp':<7} | {'Lệch R1':<7} | {'Lệch R2':<7} | {'Độ trùng lặp':<12} | {'Độ lệch %':<10}")
    print("-" * 95)
    
    rows = []
    for f1 in rel_files:
        f2 = dir2 / f1.name
        if not f2.exists():
            print(f"[!] Thiếu file {f1.name} ở Run 2!")
            continue
            
        df1 = pd.read_csv(f1)
        df2 = pd.read_csv(f2)
        
        # Build set of tuples (source_id, target_id, type)
        s1 = set(zip(df1['source_id'].astype(str), df1['target_id'].astype(str), df1['type'].astype(str)))
        s2 = set(zip(df2['source_id'].astype(str), df2['target_id'].astype(str), df2['type'].astype(str)))
        
        n1 = len(s1)
        n2 = len(s2)
        intersection = len(s1.intersection(s2))
        union = len(s1.union(s2))
        only_s1 = len(s1 - s2)
        only_s2 = len(s2 - s1)
        diff = only_s1 + only_s2
        
        jaccard = (intersection / union * 100.0) if union > 0 else 100.0
        divergence = (diff / union * 100.0) if union > 0 else 0.0
        
        total_r1_all += n1
        total_r2_all += n2
        total_matched_all += intersection
        total_diff_all += diff
        
        rel_name = f1.stem.replace('rel_', '')
        print(f"{rel_name:<28} | {n1:<7} | {n2:<7} | {intersection:<7} | {only_s1:<7} | {only_s2:<7} | {jaccard:>10.2f}% | {divergence:>8.2f}%")
        rows.append({
            'relation': rel_name,
            'run1': n1,
            'run2': n2,
            'matched': intersection,
            'diff_r1': only_s1,
            'diff_r2': only_s2,
            'jaccard': jaccard,
            'divergence': divergence
        })

    print("-" * 95)
    total_union = total_matched_all + total_diff_all
    total_jaccard = (total_matched_all / total_union * 100.0) if total_union > 0 else 100.0
    total_divergence = (total_diff_all / total_union * 100.0) if total_union > 0 else 0.0
    
    print(f"{'TỔNG CỘNG TẤT CẢ QUAN HỆ':<28} | {total_r1_all:<7} | {total_r2_all:<7} | {total_matched_all:<7} | {total_diff_all:<16} | {total_jaccard:>10.2f}% | {total_divergence:>8.2f}%")
    print("=" * 95)

if __name__ == "__main__":
    compare_runs(DIR_RUN1, DIR_RUN2)

