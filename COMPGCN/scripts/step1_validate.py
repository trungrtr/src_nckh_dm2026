import os
import sys
import pandas as pd
import glob
from collections import defaultdict

def main():
    # Nhận thư mục dataset từ tham số dòng lệnh, mặc định là "../dataset"
    dataset_dir = sys.argv[1] if len(sys.argv) > 1 else "../dataset"
    output_dir = "../data_processed/01_validated"
    
    # Ensure output dir exists
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. Load nodes and build a global set of valid node IDs
    # Map from English (or Vietnamese) input filename to Vietnamese output filename
    node_files_mapping = {
        # Hỗ trợ cả file tiếng Anh (mới) và tiếng Việt (cũ) để tương thích ngược
        "Course.csv": {"out": "HocPhan.csv", "id_col": "ma_hoc_phan"},
        "HocPhan.csv": {"out": "HocPhan.csv", "id_col": "ma_hoc_phan"},
        
        "Skill.csv": {"out": "KyNangESCO.csv", "id_col": "skill_uri"},
        "KyNangESCO.csv": {"out": "KyNangESCO.csv", "id_col": "skill_uri"},
        
        "Lesson.csv": {"out": "Bai.csv", "id_col": "lesson_id"},
        "Bai.csv": {"out": "Bai.csv", "id_col": "lesson_id"},
        
        "CourseObjective.csv": {"out": "MucTieuHocPhan.csv", "id_col": "mucTieu_id"},
        "MucTieuHocPhan.csv": {"out": "MucTieuHocPhan.csv", "id_col": "mucTieu_id"},
        
        "CLO.csv": {"out": "CLO.csv", "id_col": "clo_id"},
        "ConceptTag.csv": {"out": "ConceptTag.csv", "id_col": "normalized"}
    }
    
    valid_node_ids = set()
    node_counts = {}
    nodes_data = {}
    
    print(f"--- Loading Node Data from {dataset_dir} ---")
    
    # Chỉ đọc 1 trong 2 loại (ưu tiên tiếng Anh nếu có)
    processed_out_files = set()
    
    for in_name, config in node_files_mapping.items():
        out_name = config["out"]
        id_col = config["id_col"]
        
        if out_name in processed_out_files:
            continue
            
        file_path = os.path.join(dataset_dir, in_name)
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            nodes_data[out_name] = df  # LƯU THEO TÊN TIẾNG VIỆT
            count = len(df)
            node_counts[out_name] = count
            print(f"Loaded {in_name} -> mapped to {out_name}: {count} nodes")
            
            if id_col in df.columns:
                valid_node_ids.update(df[id_col].astype(str).tolist())
            else:
                print(f"WARNING: ID column '{id_col}' not found in {in_name}")
                
            processed_out_files.add(out_name)
            
    # Kiểm tra xem có thiếu node nào không
    expected_outs = {"HocPhan.csv", "KyNangESCO.csv", "Bai.csv", "MucTieuHocPhan.csv", "CLO.csv", "ConceptTag.csv"}
    missing = expected_outs - processed_out_files
    if missing:
        print(f"WARNING: Missing data for {missing}")

    # 2. Load edges, check referential integrity, and deduplicate
    edge_files = glob.glob(os.path.join(dataset_dir, "rel_*.csv"))
    
    edge_counts_initial = {}
    edge_counts_orphan_removed = {}
    edge_counts_final = {}
    edges_data = {}
    
    # Track node degrees (only for HocPhan and KyNangESCO edges as per requirement, or generally)
    # Since we don't strictly know which ID is HocPhan vs KyNang, we'll just track degree for all valid IDs
    node_degree = defaultdict(int)
    
    target_edge_types = ["TEACHES_SKILL", "TEACHES_KNOWLEDGE", "SUPPORTS_SKILL", "SUPPORTS_KNOWLEDGE"]
    target_edge_counts = defaultdict(int)
    
    print("\n--- Processing Edge Data ---")
    for file_path in edge_files:
        file_name = os.path.basename(file_path)
        df = pd.read_csv(file_path)
        initial_count = len(df)
        edge_counts_initial[file_name] = initial_count
        
        if 'source_id' not in df.columns or 'target_id' not in df.columns:
            print(f"WARNING: Skipping {file_name} as it lacks source_id or target_id")
            continue
            
        # Check referential integrity
        df['source_id_str'] = df['source_id'].astype(str)
        df['target_id_str'] = df['target_id'].astype(str)
        
        valid_mask = df['source_id_str'].isin(valid_node_ids) & df['target_id_str'].isin(valid_node_ids)
        df_valid = df[valid_mask].copy()
        
        orphan_count = initial_count - len(df_valid)
        edge_counts_orphan_removed[file_name] = orphan_count
        
        if orphan_count > 0:
            print(f"{file_name}: Removed {orphan_count} orphan edges.")
            
        # Deduplicate
        if 'type' not in df_valid.columns:
            df_valid['type'] = file_name.replace('.csv', '').replace('rel_', '')
            
        # If retrieval_score exists, sort by it to keep max score
        sort_cols = ['source_id_str', 'target_id_str', 'type']
        if 'retrieval_score' in df_valid.columns:
            df_valid = df_valid.sort_values(by=sort_cols + ['retrieval_score'], ascending=[True, True, True, False])
        
        df_dedup = df_valid.drop_duplicates(subset=['source_id', 'target_id', 'type'], keep='first')
        
        dedup_count = len(df_valid) - len(df_dedup)
        if dedup_count > 0:
            print(f"{file_name}: Removed {dedup_count} duplicated edges.")
            
        final_count = len(df_dedup)
        edge_counts_final[file_name] = final_count
        
        # Cleanup temp columns
        df_dedup = df_dedup.drop(columns=['source_id_str', 'target_id_str'])
        edges_data[file_name] = df_dedup
        
        # Count target edge types and node degrees
        for _, row in df_dedup.iterrows():
            etype = row['type']
            if etype in target_edge_types:
                target_edge_counts[etype] += 1
                
            node_degree[str(row['source_id'])] += 1
            node_degree[str(row['target_id'])] += 1

    # 3. Compute Degree Distribution & Isolated Nodes
    print("\n--- Computing Statistics ---")
    isolated_nodes = []
    degree_dist = defaultdict(int)
    for nid in valid_node_ids:
        deg = node_degree[nid]
        degree_dist[deg] += 1
        if deg == 0:
            isolated_nodes.append(nid)
            
    print(f"Total isolated nodes: {len(isolated_nodes)}")

    # 4. Export all to data_processed/01_validated
    print("\n--- Exporting Validated Data ---")
    for fname, df in nodes_data.items():
        out_path = os.path.join(output_dir, fname)
        df.to_csv(out_path, index=False)
        
    for fname, df in edges_data.items():
        out_path = os.path.join(output_dir, fname)
        df.to_csv(out_path, index=False)
        
    # Write statistics report
    report_path = os.path.join(output_dir, "statistics_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("=== THỐNG KÊ MÔ TẢ DỮ LIỆU (GIAI ĐOẠN 1) ===\n\n")
        
        f.write("1. SỐ LƯỢNG NODE THEO TỪNG LOẠI:\n")
        for k, v in node_counts.items():
            f.write(f" - {k}: {v} nodes\n")
            
        f.write("\n2. SỐ LƯỢNG CẠNH THEO TỪNG FILE QUAN HỆ (SAU KHI LÀM SẠCH):\n")
        for k, v in edge_counts_final.items():
            orphan = edge_counts_orphan_removed.get(k, 0)
            initial = edge_counts_initial.get(k, 0)
            f.write(f" - {k}: {v} cạnh (ban đầu: {initial}, xóa mồ côi: {orphan}, trùng lặp: {initial - v - orphan})\n")
            
        f.write("\n3. CHI TIẾT 4 LOẠI CẠNH TARGET:\n")
        for t in target_edge_types:
            f.write(f" - {t}: {target_edge_counts.get(t, 0)} cạnh\n")
            
        f.write(f"\n4. NODE CÔ LẬP (Không có cạnh nào kết nối):\n")
        f.write(f" - Tổng cộng: {len(isolated_nodes)} nodes\n")
        
        f.write("\n5. PHÂN PHỐI BẬC (DEGREE DISTRIBUTION - Gộp chung toàn đồ thị):\n")
        for deg in sorted(degree_dist.keys()):
            if degree_dist[deg] > 0:
                f.write(f" - Degree {deg}: {degree_dist[deg]} nodes\n")

    print(f"\nDone! Statistics report saved to {report_path}")

if __name__ == "__main__":
    main()
