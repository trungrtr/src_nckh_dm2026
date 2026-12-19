import os
import json
import numpy as np
import pandas as pd

def main():
    base_dir = r"d:\NCKH_2026\src\embedding_module\data"
    embeddings_dir = os.path.join(base_dir, "embeddings")
    raw_dir = os.path.join(base_dir, "raw")
    
    # Load mapping
    map_path = os.path.join(embeddings_dir, "node_id_map.json")
    if not os.path.exists(map_path):
        print(f"Không tìm thấy file: {map_path}")
        return
        
    with open(map_path, "r", encoding="utf-8") as f:
        node_id_map = json.load(f)
        
    # Types and corresponding CSV files + ID columns
    # We will infer the ID column based on the CSV structure
    node_types = {
        "HocPhan": ("HocPhan.csv", "ma_hoc_phan"),
        "KyNangESCO": ("KyNangESCO.csv", "skill_uri"),
        "NgheNghiepESCO": ("NgheNghiepESCO.csv", "occupation_uri")
    }
    
    for ntype, (csv_filename, id_col) in node_types.items():
        if ntype not in node_id_map:
            continue
            
        npy_path = os.path.join(embeddings_dir, f"{ntype.lower()}_embeddings.npy")
        csv_path = os.path.join(raw_dir, csv_filename)
        
        if not os.path.exists(npy_path) or not os.path.exists(csv_path):
            print(f"Bỏ qua {ntype} vì thiếu file .npy hoặc .csv")
            continue
            
        print(f"Đang xử lý {ntype}...")
        embeddings = np.load(npy_path)
        mapping = node_id_map[ntype]
        
        # Load CSV
        df = pd.read_csv(csv_path)
        
        # Ensure ID column exists
        if id_col not in df.columns:
            print(f"Lỗi: Cột {id_col} không tồn tại trong {csv_filename}")
            continue
            
        # Create a dictionary to map ID -> JSON string of the embedding
        emb_dict = {}
        for node_id, idx in mapping.items():
            emb_dict[node_id] = json.dumps(embeddings[idx].tolist())
            
        # Map the embeddings to a new column
        df["embedding"] = df[id_col].map(emb_dict)
        
        # Save back to CSV
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"Đã cập nhật {csv_filename} thành công (thêm thuộc tính 'embedding').")

if __name__ == "__main__":
    main()
