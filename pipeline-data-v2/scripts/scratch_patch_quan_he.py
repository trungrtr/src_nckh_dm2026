import json
import os
import glob

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[1]
extracted_files = glob.glob(str(BASE_DIR / 'src' / 'extract' / 'extract-translate-data' / 'data' / '2_extracted_json' / 'ctdt' / '*.json'))
print(f"Found {len(extracted_files)} extracted files")

for exf in extracted_files:
    ext_data = json.load(open(exf, encoding='utf-8'))
    ma_ctdt = ext_data.get('ma_ctdt') or ext_data.get('chuong_trinh_dao_tao', {}).get('ma_ctdt')
    print(f"Processing {ma_ctdt}")
    
    # build mapping: course -> quan_he
    qh_map = {}
    for group in ext_data.get('nhom_hoc_phan', []):
        for course in group.get('hoc_phan', []):
            code = course.get('ma_hoc_phan')
            qh = course.get('quan_he', [])
            if code and qh:
                qh_map[code] = qh
                
    print(f"Found relations: {len(qh_map)}")
                
    # Update contract
    contract_file = str(BASE_DIR / 'contract' / 'ctdt' / str(ma_ctdt) / f'CTDT_{ma_ctdt}.json')
    if os.path.exists(contract_file):
        contract_data = json.load(open(contract_file, encoding='utf-8'))
        updated = 0
        for course in contract_data.get('courses', []):
            for mem in course.get('memberships', []):
                c_code = mem.get('ma_hoc_phan')
                if c_code in qh_map:
                    mem['quan_he'] = qh_map[c_code]
                    updated += 1
        if updated > 0:
            with open(contract_file, 'w', encoding='utf-8') as f:
                json.dump(contract_data, f, ensure_ascii=False, indent=2)
            print(f'Updated {updated} relations in {contract_file}')
