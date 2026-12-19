import sys
sys.stdout.reconfigure(encoding='utf-8')
from scoring_interface import CareerScorer

def main():
    print("Khởi tạo API Scoring Interface...")
    scorer = CareerScorer()
    
    # Tìm ID của nghề Data Engineer hoặc AI
    target_keywords = ["data engineer", "artificial intelligence", "data scientist", "ai engineer"]
    
    found_occupations = []
    for nn_id, nn_idx in scorer.nn_id_to_idx.items():
        # Lấy tên nghề nghiệp gốc (tuỳ vào cách lưu trong df_nn, ở đây tạm dùng tìm kiếm ID nếu có chứa text, 
        # hoặc load lại df_nn để tìm)
        pass
        
    # Để an toàn, load df_nn
    import pandas as pd
    df_nn = pd.read_csv("../data/raw/NgheNghiepESCO.csv")
    
    for _, row in df_nn.iterrows():
        name = str(row['preferred_label']).lower()
        if any(kw in name for kw in target_keywords):
            found_occupations.append((row['occupation_uri'], row['preferred_label']))
            
    if not found_occupations:
        print("Không tìm thấy nghề Data Engineer / AI. Thử với 3 nghề đầu tiên.")
        found_occupations = [(list(scorer.nn_id_to_idx.keys())[i], f"Nghề {i}") for i in range(3)]
        
    for nn_id, nn_name in found_occupations:
        print(f"\n=======================================================")
        print(f"📌 ĐÁNH GIÁ ĐẦU RA CHO NGHỀ: {nn_name.upper()}")
        print(f"=======================================================")
        
        try:
            # We need to hack into scorer to get raw csls for printing
            nn_idx = scorer.nn_id_to_idx[nn_id]
            raw_csls = scorer.csls_matrix[nn_idx]
            scores = scorer.get_career_scores(nn_id)
            
            # Print top 10
            sorted_scores = sorted(scores.items(), key=lambda item: item[1], reverse=True)
            
            # Load lại tên môn học để in cho đẹp
            import pandas as pd
            df_hp = pd.read_csv("../data/raw/HocPhan.csv")
            hp_id_to_name = dict(zip(df_hp['ma_hoc_phan'].astype(str), df_hp['ten_vi']))
            
            print(">> Top 10 Môn học (Điểm chuẩn hóa Max 100):")
            for i, (hp_id, score) in enumerate(sorted_scores[:10]):
                hp_name = hp_id_to_name.get(hp_id, "Unknown")
                hp_idx = scorer.hp_id_to_idx[hp_id]
                csls_val = raw_csls[hp_idx]
                print(f"  {i+1:2d}. [Norm: {score:>6.2f}/100 | CSLS: {csls_val:>7.4f}] {hp_name}")
                
        except Exception as e:
            print(f"Lỗi khi lấy điểm cho nghề {nn_name}: {e}")

if __name__ == "__main__":
    main()
