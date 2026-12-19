import pandas as pd
import sys
from pathlib import Path

# Đảm bảo in tiếng Việt chuẩn trên terminal Windows
sys.stdout.reconfigure(encoding='utf-8')

def run_evaluation():
    bench_dir = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\data\benchmark")
    gold_file = bench_dir / "gold_data_local.csv"
    review_file = bench_dir / "review_fp_187.csv"
    updated_gold_file = bench_dir / "gold_data_updated.csv"

    print("=" * 65)
    print("      HỆ THỐNG CẬP NHẬT GÁN NHÃN HẬU KIỂM & ĐÁNH GIÁ LẠI")
    print("=" * 65)

    # 1. Load Base Gold
    df_gold = pd.read_csv(gold_file)
    gold_rows = []
    gold_edges = set()

    for idx, row in df_gold.iterrows():
        c_code = str(row['course_code']).strip()
        c_name = str(row['course_name']).strip()
        relation = str(row['relation']).strip()
        concept = str(row['concept']).strip()
        esco = str(row['esco_label']).strip()
        verdict = str(row['verdict']).strip().lower()
        note = str(row.get('note', '')).strip()
        suggestion = str(row['suggestion']).strip()
        
        # Sửa lỗi: chỉ nhận suggestion nếu là nhãn tiếng Anh thực thụ
        if suggestion and suggestion != 'nan' and not any(w in suggestion.lower() for w in ['chuyển', 'bỏ', 'hoặc', 'khỏi']):
            esco = suggestion
            
        if 'bỏ' in verdict or 'bỏ' in suggestion.lower():
            continue
            
        if 'chuyển sang teaches_knowledge' in verdict:
            relation = 'TEACHES_KNOWLEDGE'
        elif 'chuyển sang supports_knowledge' in verdict:
            relation = 'SUPPORTS_KNOWLEDGE'
        elif 'chuyển sang supports_skill' in verdict:
            relation = 'SUPPORTS_SKILL'
        elif 'chuyển sang teaches_skill' in verdict:
            relation = 'TEACHES_SKILL'

        gold_edges.add((c_code, relation, esco))
        gold_rows.append({
            'course_code': c_code,
            'course_name': c_name,
            'relation': relation,
            'concept': concept,
            'esco_label': esco,
            'verdict': 'KEEP',
            'note': note,
            'suggestion': ''
        })

    print(f"[*] Số cạnh Gold gốc (sau khi chuẩn hóa nhãn): {len(gold_edges)}")

    # 2. Đọc file review_fp_187.csv do người dùng chấm
    num_approved = 0
    num_rejected = 0
    if review_file.exists():
        df_rev = pd.read_csv(review_file, encoding='utf-8-sig')
        for idx, row in df_rev.iterrows():
            v = str(row.get('verdict', '')).strip().lower()
            s = str(row.get('ai_suggestion', '')).strip().lower()

            # Nhận diện ý định duyệt của người dùng (hỗ trợ cả cột verdict lẫn ai_suggestion):
            # Nếu người dùng sửa thành 0 -> REJECT
            if s.startswith('0') or v.startswith('0') or 'bỏ' in v or 'reject' in v:
                num_rejected += 1
                continue

            # Nếu người dùng sửa hoặc để nguyên 1 -> ACCEPT
            is_approved = False
            if s.startswith('1') or v.startswith('1') or v in ['keep', 'tk', 'ts', 'sk', 'ss']:
                is_approved = True

            if not is_approved:
                num_rejected += 1
                continue

            c_code = str(row['course_code']).strip()
            c_name = str(row['course_name']).strip()
            relation = str(row['relation']).strip()
            esco = str(row['esco_label']).strip()
            matched = str(row.get('matched_concepts', '')).strip()

            # Hỗ trợ đổi nhãn quan hệ nếu người dùng chỉ định
            if v == 'tk':
                relation = 'TEACHES_KNOWLEDGE'
            elif v == 'ts':
                relation = 'TEACHES_SKILL'
            elif v == 'sk':
                relation = 'SUPPORTS_KNOWLEDGE'
            elif v == 'ss':
                relation = 'SUPPORTS_SKILL'

            edge = (c_code, relation, esco)
            if edge not in gold_edges:
                gold_edges.add(edge)
                num_approved += 1
                gold_rows.append({
                    'course_code': c_code,
                    'course_name': c_name,
                    'relation': relation,
                    'concept': matched,
                    'esco_label': esco,
                    'verdict': 'KEEP_POSTHOC',
                    'note': str(row.get('user_notes', '')),
                    'suggestion': ''
                })

    print(f"[*] Kết quả đọc file review_fp_187.csv:")
    print(f"    - Số cạnh bạn CHẤP THUẬN (Accept): {num_approved}")
    print(f"    - Số cạnh bạn BÁC BỎ (Reject):     {num_rejected}")
    print(f"[*] Tổng số Gold Edges cập nhật:       {len(gold_edges)}")

    # Lưu lại bộ Gold đã cập nhật
    df_updated_gold = pd.DataFrame(gold_rows)
    df_updated_gold.to_csv(updated_gold_file, index=False, encoding='utf-8-sig')
    print(f"[*] Đã xuất tập hậu kiểm dùng cho phát triển: {updated_gold_file.name}")
    print("[!] Không dùng tập này để báo cáo benchmark: các nhãn được tạo từ ứng viên đầu ra pipeline.")
    print("[!] Chấm benchmark cố định bằng scripts/run_benchmarks_e2e.py.")

if __name__ == "__main__":
    run_evaluation()
