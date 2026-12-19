import csv
import json
import os
from typing import Dict, List, Tuple, Set
from core.models import HocPhan, NhomHocPhan, StudentProfile

def load_nhom_hoc_phan_csv(filepath: str, ma_ctdt_filter: str = None) -> Dict[str, NhomHocPhan]:
    """
    Load nhóm học phần từ COMPGCN/raw_data/NhomHocPhan.csv.
    Cột: group_id,ten_nhom_vi,ten_nhom_en,loai_nhom,tin_chi_yeu_cau,parent_group_id,ma_ctdt
    """
    groups = {}
    with open(filepath, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if ma_ctdt_filter and row.get('ma_ctdt') != ma_ctdt_filter:
                continue
            group = NhomHocPhan(
                group_id=row['group_id'],
                ten_nhom_vi=row['ten_nhom_vi'],
                loai_nhom=row['loai_nhom'],
                tin_chi_yeu_cau=float(row['tin_chi_yeu_cau']) if row['tin_chi_yeu_cau'] else 0.0,
                parent_group_id=row['parent_group_id'],
                ma_ctdt=row['ma_ctdt']
            )
            groups[group.group_id] = group
    return groups

def load_hoc_phan_csv(compgcn_filepath: str, embedding_filepath: str = None, belongs_to_path: str = None, tien_quyet_path: str = None, valid_groups: set = None) -> Dict[str, HocPhan]:
    """
    Load danh sách môn học gốc từ COMPGCN/raw_data/HocPhan.csv để lấy số tín chỉ đúng.
    Sau đó load embedding_module/data/raw/HocPhan.csv để lấy thuộc tính embedding.
    """
    course_to_group = {}
    if belongs_to_path and os.path.exists(belongs_to_path):
        with open(belongs_to_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                target_id = row['target_id']
                if valid_groups is None or target_id in valid_groups:
                    course_to_group[row['source_id']] = target_id

    embeddings_map = {}
    if embedding_filepath and os.path.exists(embedding_filepath):
        with open(embedding_filepath, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if 'embedding' in row and row['embedding']:
                    try:
                        embeddings_map[row['ma_hoc_phan']] = json.loads(row['embedding'])
                    except json.JSONDecodeError:
                        pass

    tien_quyet_map = {}
    if tien_quyet_path and os.path.exists(tien_quyet_path):
        with open(tien_quyet_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                src = row['source_id']
                tgt = row['target_id']
                if src not in tien_quyet_map:
                    tien_quyet_map[src] = []
                tien_quyet_map[src].append(tgt)

    courses = {}
    with open(compgcn_filepath, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ma_hoc_phan = row['ma_hoc_phan']
            embedding = embeddings_map.get(ma_hoc_phan)
            
            tien_quyet = tien_quyet_map.get(ma_hoc_phan, [])
            song_hanh = []
            
            # The compgcn HocPhan.csv might not have loai_hoc_phan or it might. Let's try to get it.
            # wait, embedding_module/data/raw/HocPhan.csv has loai_hoc_phan.
            # COMPGCN HocPhan.csv might not have loai_hoc_phan.
            # Let me just get the values carefully.
            course = HocPhan(
                ma_hoc_phan=ma_hoc_phan,
                ten_hoc_phan=row.get('ten_vi', ''),
                so_tin_chi=float(row.get('so_tin_chi_tong', 0)),
                hoc_ky_goi_y=int(float(row.get('hoc_ky_goi_y', 0))),
                loai_hoc_phan=row.get('loai_hoc_phan', 'bat_buoc').lower(), # Default to bat_buoc if missing
                ma_nhom=course_to_group.get(ma_hoc_phan, ""),
                tien_quyet=tien_quyet,
                song_hanh=song_hanh,
                embedding=embedding
            )
            courses[course.ma_hoc_phan] = course
    return courses

def load_score_matrix_csv(filepath: str) -> Dict[str, float]:
    """
    Load ma trận điểm số đã tính sẵn cho 1 Career cụ thể.
    """
    score_matrix = {}
    if not os.path.exists(filepath):
        return score_matrix
    with open(filepath, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            score_matrix[row['ma_hoc_phan']] = float(row['score'])
    return score_matrix

def load_kg_relations_csv(filepath: str) -> Dict[Tuple[str, str], str]:
    """
    Load các quan hệ từ Knowledge Graph (HOC_TRUOC, BO_TRO).
    """
    relations = {}
    if not os.path.exists(filepath):
        return relations
    with open(filepath, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            src = row.get('source_id') or row.get('source')
            tgt = row.get('target_id') or row.get('target')
            rel = row.get('type') or row.get('relation_type')
            if src and tgt and rel:
                relations[(src, tgt)] = rel
    return relations

def load_student_profile_json(filepath: str) -> StudentProfile:
    """Load thông tin sinh viên từ file JSON."""
    with open(filepath, mode='r', encoding='utf-8') as f:
        data = json.load(f)
        return StudentProfile(**data)
