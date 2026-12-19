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
print(f"Tổng số môn trong CTDT 7480104 gốc: {len(courses)}\n")

groups = {}
for c in courses:
    ma_hp = c.get('ma_hoc_phan', '')
    memberships = c.get('memberships', [])
    for m in memberships:
        nhom_id = m.get('nhom_id', 'UNKNOWN')
        ma_phan = m.get('ma_phan', '')
        ten_hp = m.get('ten_hoc_phan', '')
        tc = m.get('so_tin_chi', 0)
        loai = m.get('loai_nhom', '')
        
        if nhom_id not in groups:
            groups[nhom_id] = {'ma_phan': ma_phan, 'loai': loai, 'courses': []}
        groups[nhom_id]['courses'].append((ma_hp, ten_hp, tc))

print(f"{'Nhóm ID':<18} | {'Mã phân':<8} | {'Loại nhóm':<12} | {'Số môn':<6}")
print("=" * 80)
for gid in sorted(groups.keys()):
    g = groups[gid]
    print(f"{gid:<18} | {g['ma_phan']:<8} | {g['loai']:<12} | {len(g['courses']):<6}")
    for ma, ten, tc in g['courses']:
        print(f"     • {ma:<12} : {ten} ({tc} tín chỉ)")
    print("-" * 80)
