import json
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
hp_dirs = sorted([d.name for d in (ROOT / "contract" / "hoc_phan").iterdir() if d.is_dir()])
p_ctdt = ROOT / "contract" / "ctdt" / "7480104" / "CTDT_7480104.json"

with open(p_ctdt, encoding='utf-8') as f:
    d = json.load(f)

courses = d.get('courses', [])
course_map = {c['ma_hoc_phan']: c for c in courses}

print(f"Tổng số thư mục học phần đang có: {len(hp_dirs)}\n")
print(f"{'STT':<4} | {'Mã HP':<12} | {'Nhóm ID':<25} | {'Tên học phần':<38} | {'TC':<4} | {'Kỳ'}")
print("=" * 95)

group_counts = {}
for i, c_code in enumerate(hp_dirs, 1):
    c_info = course_map.get(c_code, {})
    memberships = c_info.get('memberships', [])
    m = memberships[0] if memberships else {}
    nhom = m.get('nhom_id', 'UNKNOWN')
    ten = m.get('ten_hoc_phan', 'UNKNOWN')
    tc = m.get('so_tin_chi', 0)
    ky = m.get('hoc_ky_goi_y', 0)
    
    group_counts[nhom] = group_counts.get(nhom, 0) + 1
    print(f"{i:<4} | {c_code:<12} | {nhom:<25} | {ten:<38} | {tc:<4} | Kỳ {ky}")

print("-" * 95)
print("\nPhân bổ 36 môn theo nhóm khối kiến thức:")
for g, cnt in sorted(group_counts.items()):
    print(f"  • {g:<25}: {cnt} môn")

