import csv
import json
import os
import networkx as nx
from typing import Dict, List, Tuple

class DataParser:
    """
    Phụ trách nạp dữ liệu tĩnh: môn học, nhóm học phần, đồ thị tiên quyết.
    Tách biệt hoàn toàn với logic tính toán.
    """
    def __init__(self, raw_dir: str, kg_dir: str):
        self.raw_dir = raw_dir
        self.kg_dir = kg_dir

    def load_nhom_hoc_phan(self, ma_ctdt_filter: str = None) -> Dict[str, dict]:
        """Load nhóm học phần và số tín chỉ yêu cầu."""
        filepath = os.path.join(self.kg_dir, 'NhomHocPhan.csv')
        groups = {}
        if not os.path.exists(filepath):
            return groups
            
        with open(filepath, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if ma_ctdt_filter and row.get('ma_ctdt') != ma_ctdt_filter:
                    continue
                groups[row['group_id']] = {
                    'group_id': row['group_id'],
                    'ten_nhom': row['ten_nhom_vi'],
                    'loai_nhom': row['loai_nhom'],
                    'tin_chi_yeu_cau': float(row['tin_chi_yeu_cau']) if row['tin_chi_yeu_cau'] else 0.0,
                    'parent_group_id': row['parent_group_id'],
                    'ma_ctdt': row['ma_ctdt']
                }
        return groups

    def load_hoc_phan(self, valid_groups: set = None) -> Dict[str, dict]:
        """Load môn học cơ bản."""
        compgcn_filepath = os.path.join(self.kg_dir, 'HocPhan.csv')
        belongs_to_path = os.path.join(self.kg_dir, 'rel_BELONGS_TO.csv')
        tien_quyet_path = os.path.join(self.kg_dir, 'rel_TIEN_QUYET.csv')

        # Map course to group
        course_to_group = {}
        if os.path.exists(belongs_to_path):
            with open(belongs_to_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    target_id = row['target_id']
                    if valid_groups is None or target_id in valid_groups:
                        src = row['source_id']
                        if src not in course_to_group:
                            course_to_group[src] = []
                        course_to_group[src].append(target_id)

        # Map prerequisites
        tien_quyet_map = {}
        if os.path.exists(tien_quyet_path):
            with open(tien_quyet_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    src = row['source_id']
                    tgt = row['target_id']
                    if src not in tien_quyet_map:
                        tien_quyet_map[src] = []
                    tien_quyet_map[src].append(tgt)

        courses = {}
        if not os.path.exists(compgcn_filepath):
            return courses

        with open(compgcn_filepath, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                ma_hp = row['ma_hoc_phan']
                courses[ma_hp] = {
                    'ma_hoc_phan': ma_hp,
                    'ten_hoc_phan': row.get('ten_vi', ''),
                    'so_tin_chi': float(row.get('so_tin_chi_tong', 0)),
                    'loai_hoc_phan': row.get('loai_hoc_phan', 'bat_buoc').lower(),
                    'ma_nhom': course_to_group.get(ma_hp, []),
                    'tien_quyet': tien_quyet_map.get(ma_hp, [])
                }
        return courses

    def load_prerequisite_graph(self) -> nx.DiGraph:
        """Xây dựng đồ thị NetworkX cho môn tiên quyết."""
        G = nx.DiGraph()
        tien_quyet_path = os.path.join(self.kg_dir, 'rel_TIEN_QUYET.csv')
        if os.path.exists(tien_quyet_path):
            with open(tien_quyet_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    G.add_edge(row['source_id'], row['target_id'], type='TIEN_QUYET')
        return G
