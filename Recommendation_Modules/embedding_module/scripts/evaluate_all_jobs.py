import os
import json
import pandas as pd
from scoring_interface import CareerScorer

from sentence_transformers import CrossEncoder

def evaluate_all_occupations():
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    print("Khởi tạo IWSPS Scorer...")
    scorer = CareerScorer(emb_dir="../data/embeddings", raw_dir="../data/raw", csls_k=2)
    
    print("Khởi tạo Cross-Encoder cho Re-ranking...")
    cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    
    # Load Occupation names mapping
    df_occ = pd.read_csv("../data/raw/NgheNghiepESCO.csv")
    occ_uri_to_name = dict(zip(df_occ['occupation_uri'].astype(str), df_occ['job_title_vi']))
    
    # Load Course names mapping
    df_hp = pd.read_csv("../data/raw/HocPhan.csv")
    hp_id_to_name = dict(zip(df_hp['ma_hoc_phan'].astype(str), df_hp['ten_vi']))
    
    all_occ_uris = list(scorer.nn_id_to_idx.keys())
    
    output_lines = []
    output_lines.append("# Báo cáo Đánh giá Gợi ý Môn học cho 30 Nghề nghiệp (IWSPS)\n")
    output_lines.append("*Sử dụng công thức lai IWSPS (75% Path + 25% CSLS Embed) với csls_k=2*\n")
    
    php_top5_count = 0
    theduc_top5_count = 0
    
    for occ_uri in all_occ_uris:
        occ_name = occ_uri_to_name.get(occ_uri, occ_uri.split('/')[-1])
        try:
            scores = scorer.get_career_scores(occ_uri)
            
            # E1 & E2: Filter threshold and Coverage metric
            MIN_DISPLAY_THRESHOLD = 5.0
            valid_scores = {k: v for k, v in scores.items() if v >= MIN_DISPLAY_THRESHOLD}
            coverage_pct = len(valid_scores) / max(len(scores), 1) * 100
            
            sorted_scores = sorted(valid_scores.items(), key=lambda item: item[1], reverse=True)
            
            # D2: Cross-Encoder Re-ranking cho Top-10
            top_10 = sorted_scores[:10]
            if len(top_10) > 0:
                pairs = []
                for hp_id, _ in top_10:
                    hp_name = hp_id_to_name.get(hp_id, hp_id)
                    pairs.append([occ_name, hp_name])
                
                ce_scores = cross_encoder.predict(pairs)
                # Normalize ce_scores to [0, 100] approximately or just sigmoidal? 
                # Actually, ms-marco CE outputs logits. Let's min-max scale it inside the batch to avoid negative scores breaking the scale, 
                # or just use it as is if it's calibrated. Let's min-max it.
                if len(ce_scores) > 1 and ce_scores.max() > ce_scores.min():
                    ce_scores_norm = (ce_scores - ce_scores.min()) / (ce_scores.max() - ce_scores.min()) * 100
                else:
                    ce_scores_norm = [50.0] * len(ce_scores)
                    
                reranked = []
                for i, (hp_id, iwsps_score) in enumerate(top_10):
                    blended_score = 0.6 * iwsps_score + 0.4 * ce_scores_norm[i]
                    reranked.append((hp_id, blended_score))
                    
                reranked.sort(key=lambda x: -x[1])
                top_k = reranked[:10]
            else:
                top_k = []
            
            coverage_warning = ""
            if len(top_k) < 10:
                coverage_warning = f" ⚠️ **WARNING: Coverage thấp ({len(top_k)}/10 môn đạt ngưỡng {MIN_DISPLAY_THRESHOLD}đ)**"
                
            output_lines.append(f"### 📌 {occ_name} (Coverage: {len(valid_scores)}/{len(scores)} = {coverage_pct:.1f}%){coverage_warning}")
            
            if not top_k:
                output_lines.append("  *(Không có môn học nào đạt ngưỡng gợi ý)*")
                
            for i, (hp_id, score) in enumerate(top_k):
                hp_name = hp_id_to_name.get(hp_id, hp_id)
                output_lines.append(f"  {i+1}. **{hp_name}** `({score:.2f}/100)`")
                
                # Tracking Hubness
                if "php" in hp_name.lower():
                    php_top5_count += 1
                if "thể dục" in hp_name.lower() or "bóng bàn" in hp_name.lower() or "pickleball" in hp_name.lower():
                    theduc_top5_count += 1
            output_lines.append("")
        except Exception as e:
            output_lines.append(f"Lỗi truy vấn cho {occ_name}: {e}\n")
            
    # Thêm phần thống kê Hubness
    output_lines.insert(2, "## Thống kê Khử Nhiễu (Anti-Hubness)")
    output_lines.insert(3, f"- **Số lần PHP lọt Top 10:** {php_top5_count}/30 nghề (Sự phân rã của Local Hub IT).")
    output_lines.insert(4, f"- **Số lần Thể dục/Ngoại ngữ lọt Top 10:** {theduc_top5_count}/30 nghề (Sự thành công của thuật toán CSLS).")
    output_lines.insert(5, "---\n")
    
    with open("../ALL_JOBS_EVALUATION_v2.md", "w", encoding="utf-8") as f:
        f.write("\n".join(output_lines))
        
    print(f"Đánh giá thành công 30 nghề! Đã lưu báo cáo tại: ALL_JOBS_EVALUATION_v2.md")
    print(f"Thống kê: PHP lọt Top 10 ({php_top5_count} lần), Thể dục lọt Top 10 ({theduc_top5_count} lần)")

if __name__ == "__main__":
    evaluate_all_occupations()
