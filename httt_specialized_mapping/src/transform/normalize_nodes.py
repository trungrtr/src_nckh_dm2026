import os
from pathlib import Path

def normalize_nodes():
    """
    Đổi tên các file chứa dữ liệu Node từ Tiếng Việt sang Tiếng Anh chuẩn.
    """
    export_dir = Path(r"d:\NCKH_2026\src\pipeline-data\data\export\final_kg_export")
    
    mapping = {
        'ChuongTrinhDaoTao.csv': 'Program.csv',
        'NhomHocPhan.csv': 'CourseGroup.csv',
        'HocPhan.csv': 'Course.csv',
        'MucTieuHocPhan.csv': 'CourseObjective.csv',
        'Bai.csv': 'Lesson.csv',
        'NgheNghiepESCO.csv': 'Occupation.csv',
        'KyNangESCO.csv': 'Skill.csv'
    }
    
    for old_name, new_name in mapping.items():
        old_path = export_dir / old_name
        new_path = export_dir / new_name
        
        if old_path.exists():
            os.replace(old_path, new_path)
            print(f"Đã đổi tên: {old_name} -> {new_name}".encode('utf-8').decode('cp1252', 'ignore'))
        else:
            print(f"Không tìm thấy file: {old_name}".encode('utf-8').decode('cp1252', 'ignore'))

if __name__ == "__main__":
    normalize_nodes()
