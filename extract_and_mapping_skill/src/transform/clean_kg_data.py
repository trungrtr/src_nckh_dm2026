import os
import csv
import time
from pathlib import Path

try:
    from deep_translator import GoogleTranslator
except ImportError:
    GoogleTranslator = None
    print("Warning: deep_translator is not installed. English translation for lessons will be skipped or partially done.")

def process_csv(filepath, process_row, fieldnames_modifier=None):
    if not filepath.exists():
        print(f"File not found: {filepath}")
        return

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

def clean_kg_data():
    export_dir = Path(r"d:\NCKH_2026\src\pipeline-data\data\export\final_kg_export")
    
    # 1. Chuẩn hóa Program.csv
    def process_program(row):
        if 'ten_ctdt' in row:
            if row['ten_ctdt'] == 'Hệ thống thông tin':
                row['ten_ctdt'] = 'Information Systems'
            elif row['ten_ctdt'] == 'Công nghệ thông tin':
                row['ten_ctdt'] = 'Information Technology'
        return row
    process_csv(export_dir / "Program.csv", process_program)
    
    # 2. Chuẩn hóa Course.csv
    def process_course(row):
        if 'loai_hoc_phan' in row:
            if row['loai_hoc_phan'] == 'BAT_BUOC':
                row['loai_hoc_phan'] = 'COMPULSORY'
            elif row['loai_hoc_phan'] == 'TU_CHON':
                row['loai_hoc_phan'] = 'ELECTIVE'
        return row
    process_csv(export_dir / "Course.csv", process_course)
    
    # 3. Chuẩn hóa CourseGroup.csv
    def process_course_group(row):
        if 'loai_nhom' in row:
            if row['loai_nhom'] == 'BAT_BUOC':
                row['loai_nhom'] = 'COMPULSORY'
            elif row['loai_nhom'] == 'TU_CHON':
                row['loai_nhom'] = 'ELECTIVE'
        return row
    process_csv(export_dir / "CourseGroup.csv", process_course_group)
    
    # 4. Chuẩn hóa CourseObjective.csv
    def process_course_objective(row):
        if 'loai_muc_tieu' in row:
            if row['loai_muc_tieu'] == 'KIEN_THUC':
                row['loai_muc_tieu'] = 'KNOWLEDGE'
            elif row['loai_muc_tieu'] == 'KY_NANG':
                row['loai_muc_tieu'] = 'SKILL'
            elif row['loai_muc_tieu'] == 'TU_CHU_TRACH_NHIEM':
                row['loai_muc_tieu'] = 'AUTONOMY_AND_RESPONSIBILITY'
        return row
    process_csv(export_dir / "CourseObjective.csv", process_course_objective)
    
    # 5. Dịch nội dung tóm tắt Lesson.csv
    translator = GoogleTranslator(source='vi', target='en') if GoogleTranslator else None
    
    def process_lesson(row):
        if 'noi_dung_tom_tat_en' in row and 'noi_dung_tom_tat_vi' in row:
            # Nếu trống hoặc quá ngắn (có thể chỉ có dấu phẩy)
            if not row['noi_dung_tom_tat_en'].strip() or len(row['noi_dung_tom_tat_en'].strip()) < 5:
                vi_text = row['noi_dung_tom_tat_vi'].strip()
                if vi_text and translator:
                    try:
                        row['noi_dung_tom_tat_en'] = translator.translate(vi_text)
                        time.sleep(0.25)
                    except Exception as e:
                        print(f"Translation failed for Lesson {row.get('lesson_id')}: {e}")
        return row
    
    print("Translating Lesson summaries... This might take a while.")
    process_csv(export_dir / "Lesson.csv", process_lesson)
    
    # 6. Xóa số liệu tính toán AI (retrieval_score, validation_confidence)
    def remove_ai_scores_fields(fieldnames):
        return [f for f in fieldnames if f not in ('retrieval_score', 'validation_confidence')]
    
    def process_relation(row):
        return row # Fields removal is handled by fieldnames_modifier
        
    ai_relation_files = [
        "rel_TEACHES_KNOWLEDGE.csv",
        "rel_TEACHES_SKILL.csv",
        "rel_SUPPORTS_KNOWLEDGE.csv",
        "rel_SUPPORTS_SKILL.csv",
        "rel_HAS_CONCEPT.csv",
        "rel_REQUIRES_SKILL.csv",       # CSV source (kept; contains relationType column)
        "rel_REQUIRES_ESSENTIAL.csv",   # Split output
        "rel_REQUIRES_OPTIONAL.csv",    # Split output
        "rel_EVIDENCE_FOR.csv"
    ]
    
    for filename in os.listdir(export_dir):
        if filename.startswith("rel_") and filename.endswith(".csv"):
            process_csv(export_dir / filename, process_relation, remove_ai_scores_fields)

if __name__ == "__main__":
    clean_kg_data()
