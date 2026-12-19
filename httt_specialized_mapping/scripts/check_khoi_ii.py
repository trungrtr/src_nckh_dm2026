import json
from pathlib import Path
import sys
sys.stdout.reconfigure(encoding='utf-8')

p = Path(r"d:\NCKH_2026\src\pipeline-data-v2\contract\ctdt\7480104\CTDT_7480104.json")
if not p.exists():
    p = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\contract\ctdt\7480104\CTDT_7480104.json")

with open(p, encoding='utf-8') as f:
    d = json.load(f)

courses = d.get('courses', [])
ii_groups = {}
for c in courses:
    ma_hp = c.get('ma_hoc_phan', '')
    for m in c.get('memberships', []):
        gid = m.get('nhom_id', '')
        if gid.startswith('II_'):
            if gid not in ii_groups:
                ii_groups[gid] = {'ma_phan': m.get('ma_phan'), 'loai': m.get('loai_nhom'), 'courses': []}
            ii_groups[gid]['courses'].append((ma_hp, m.get('ten_hoc_phan'), m.get('so_tin_chi')))

total_ii_courses = 0
unique_courses_all_ii = set()
for gid in sorted(ii_groups.keys()):
    g = ii_groups[gid]
    total_ii_courses += len(g['courses'])
    for ma, ten, tc in g['courses']:
        unique_courses_all_ii.add(ma)
    print(f"{gid:<18} | Mã phân: {g['ma_phan']} | Loại: {g['loai']} | Số môn: {len(g['courses'])}")
    for ma, ten, tc in g['courses']:
        print(f"   • {ma:<12} : {ten} ({tc} tín chỉ)")

print('=' * 80)
print(f"Tổng số nhóm trong Khối II: {len(ii_groups)}")
print(f"Tổng số môn duy nhất trong Khối II: {len(unique_courses_all_ii)}")

