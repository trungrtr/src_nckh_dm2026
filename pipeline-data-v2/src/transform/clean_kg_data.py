import os
import csv
from pathlib import Path


def process_csv(filepath, process_row, fieldnames_modifier=None):
    if not filepath.exists():
        raise FileNotFoundError(f"Required export file not found: {filepath}")

    print(f"Processing {filepath.name}...")
    temp_path = filepath.with_suffix('.tmp.csv')
    
    with open(filepath, mode='r', encoding='utf-8') as infile:
        reader = csv.DictReader(infile)
        fieldnames = list(reader.fieldnames)
        
        if fieldnames_modifier:
            fieldnames = fieldnames_modifier(fieldnames)
            
        rows = []
        for row in reader:
            processed_row = process_row(row)
            if processed_row:
                # Only keep fields that are in the modified fieldnames
                final_row = {k: v for k, v in processed_row.items() if k in fieldnames}
                rows.append(final_row)
                
    with open(temp_path, mode='w', encoding='utf-8', newline='') as outfile:
        writer = csv.DictWriter(outfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        
    os.replace(temp_path, filepath)
    print(f"Updated {filepath.name}.")

def clean_kg_data(export_dir=None):
    if export_dir is None:
        base_dir = Path(__file__).resolve().parent.parent.parent
        export_dir = base_dir / "data" / "export" / "final_kg_export_canonical"
    else:
        export_dir = Path(export_dir)
    
    # 1. Chuẩn hóa Program.csv
    def process_program(row):
        if 'ten_ctdt' in row:
            if row['ten_ctdt'] == 'Hệ thống thông tin':
                row['ten_ctdt'] = 'Information Systems'
            elif row['ten_ctdt'] == 'Công nghệ thông tin':
                row['ten_ctdt'] = 'Information Technology'
        if 'bac_dao_tao_en' in row and not row['bac_dao_tao_en'].strip():
            degree_translations = {
                'Đại học': 'University',
                'Cao đẳng': 'College'
            }
            row['bac_dao_tao_en'] = degree_translations.get(
                row.get('bac_dao_tao', '').strip(),
                ''
            )
        return row
    process_csv(export_dir / "Program.csv", process_program)
    
    # 2. Chuẩn hóa Course.csv
    def process_course(row):
        if 'loai_hoc_phan' in row:
            if row['loai_hoc_phan'] in ['BAT_BUOC', 'BatBuoc', 'Bắt buộc']:
                row['loai_hoc_phan'] = 'COMPULSORY'
            elif row['loai_hoc_phan'] in ['TU_CHON', 'TuChon', 'Tự chọn']:
                row['loai_hoc_phan'] = 'ELECTIVE'
        return row
    process_csv(export_dir / "Course.csv", process_course)
    
    # 3. Chuẩn hóa CourseGroup.csv
    def process_course_group(row):
        if 'loai_nhom' in row:
            if row['loai_nhom'] in ['BAT_BUOC', 'BatBuoc', 'Bắt buộc']:
                row['loai_nhom'] = 'COMPULSORY'
            elif row['loai_nhom'] in ['TU_CHON', 'TuChon', 'Tự chọn']:
                row['loai_nhom'] = 'ELECTIVE'
        return row
    process_csv(export_dir / "CourseGroup.csv", process_course_group)
    
    # 4. Chuẩn hóa CourseObjective.csv
    def process_course_objective(row):
        if 'loai_muc_tieu' in row:
            if row['loai_muc_tieu'] in ['KIEN_THUC', 'KienThuc', 'Kiến thức']:
                row['loai_muc_tieu'] = 'KNOWLEDGE'
            elif row['loai_muc_tieu'] in ['KY_NANG', 'KyNang', 'Kỹ năng']:
                row['loai_muc_tieu'] = 'SKILL'
            elif row['loai_muc_tieu'] in ['TU_CHU_TRACH_NHIEM', 'TuChuTrachNhiem', 'Tự chủ và trách nhiệm']:
                row['loai_muc_tieu'] = 'AUTONOMY_AND_RESPONSIBILITY'
            elif row['loai_muc_tieu'] == 'KY_NANG_THAI_DO':
                row['loai_muc_tieu'] = 'SKILL_AND_ATTITUDE'
        return row
    process_csv(export_dir / "CourseObjective.csv", process_course_objective)

if __name__ == "__main__":
    clean_kg_data()
