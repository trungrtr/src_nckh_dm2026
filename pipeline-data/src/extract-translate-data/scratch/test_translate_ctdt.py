import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from pathlib import Path
from pipeline.m3.translate_ctdt import collect_unique_strings, _extract_ten_nhom_base, ENUM_LOAI_NHOM, ENUM_LOAI_QUAN_HE, apply_translations
from shared.file_io import read_json

print('=== static enums ===')
print(ENUM_LOAI_NHOM)
print(ENUM_LOAI_QUAN_HE)

files = sorted(Path('data/normalized_entities/ctdt').glob('*.json'))
print(f'=== collect_unique_strings ({len(files)} files) ===')
strings = collect_unique_strings(files)
for s in sorted(strings)[:30]:
    print(' ', repr(s))
print(f'... total: {len(strings)} unique strings')

record = read_json(files[0])
table = {s: '[PENDING] ' + s for s in strings}
result = apply_translations(record, table)

ctdt = result['data']['chuong_trinh_dao_tao']
print('\n=== chuong_trinh_dao_tao ===')
for k, v in ctdt.items():
    print(f'  {k}: {repr(v)}')

nhom0 = result['data']['nhom_hoc_phan'][0]
print('\n=== nhom[0] _en fields ===')
for k, v in nhom0.items():
    if '_en' in k or k in ('ten_nhom', 'loai_nhom'):
        print(f'  {k}: {repr(v)}')

hp0 = nhom0['hoc_phan'][0]
print('\n=== hoc_phan[0] _en fields ===')
for k, v in hp0.items():
    if '_en' in k or k in ('ten_hoc_phan', 'ma_hoc_phan'):
        print(f'  {k}: {repr(v)}')

print('\ntranslation_status:', repr(result['translation_status']))
print('PASSED')
