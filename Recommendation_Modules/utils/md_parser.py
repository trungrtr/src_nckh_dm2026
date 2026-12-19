import os
import re
from recommender_module_v2.core.models import StudentProfile

def parse_student_markdown(file_path: str) -> StudentProfile:
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Get student ID from filename
    ma_sv = os.path.basename(file_path).replace('.md', '')
    
    # Get current semester
    hk_match = re.search(r'Học kỳ hiện tại suy ra:\s*(\d+)', content)
    hoc_ky_hien_tai = int(hk_match.group(1)) if hk_match else 1
    
    # Get completed/currently learning courses
    hoc_phan_da_hoc = []
    
    # Format: | Mã HP | Tên học phần | Loại | Tín chỉ | Trạng thái | Điểm |
    table_pattern = re.compile(r'\|\s*([A-Za-z0-9]+)\s*\|\s*([^|]+)\s*\|\s*[^|]+\s*\|\s*[\d.]+\s*\|\s*(Đã đạt|Đang học)')
    
    for match in table_pattern.finditer(content):
        ma_hp = match.group(1).strip()
        hoc_phan_da_hoc.append(ma_hp)
            
    return StudentProfile(
        ma_sv=ma_sv,
        nghe_nghiep_muc_tieu="",  # Will be set later per occupation
        hoc_phan_da_hoc=hoc_phan_da_hoc,
        tin_chi_da_tich_luy=0, # Calculated dynamically by filters
        hoc_ky_hien_tai=hoc_ky_hien_tai,
        tc_toi_da_moi_hk=22
    )
